const chatEl = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("input");
const newChatBtn = document.getElementById("newChatBtn");
const convListEl = document.getElementById("convList");

let messages = [];
let currentConversationId = null;

// --- Who is using this browser? Each person gets their own separate conversations. ---
function getUserName() {
  let name = localStorage.getItem("ai_user_name");
  while (!name) {
    name = prompt("Ποιος είσαι; (π.χ. Πάνος, Μαρία) — έτσι ο καθένας έχει δικές του συνομιλίες");
    if (name) {
      name = name.trim();
      localStorage.setItem("ai_user_name", name);
    }
  }
  return name;
}

const userName = getUserName();
document.getElementById("whoami").textContent = userName;

function addMessage(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + (role === "user" ? "user" : "ai");
  div.textContent = text;
  chatEl.appendChild(div);
  chatEl.scrollTop = chatEl.scrollHeight;
  return div;
}

async function loadConversations() {
  const res = await fetch("/api/conversations?user=" + encodeURIComponent(userName));
  const data = await res.json();
  const conversations = data.conversations || [];

  convListEl.innerHTML = "";
  conversations.forEach(c => {
    const item = document.createElement("div");
    item.className = "conv-item" + (c.id === currentConversationId ? " active" : "");
    item.innerHTML = `
      <span class="conv-title">${escapeHtml(c.title)}</span>
      <button class="conv-delete" title="Διαγραφή">✕</button>
    `;
    item.querySelector(".conv-title").addEventListener("click", () => openConversation(c.id));
    item.querySelector(".conv-delete").addEventListener("click", async (e) => {
      e.stopPropagation();
      if (!confirm("Διαγραφή αυτής της συνομιλίας;")) return;
      await fetch("/api/conversations/" + c.id, { method: "DELETE" });
      if (c.id === currentConversationId) {
        currentConversationId = null;
        messages = [];
        chatEl.innerHTML = "";
      }
      await loadConversations();
      if (!currentConversationId) await ensureConversation();
    });
    convListEl.appendChild(item);
  });

  return conversations;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

async function openConversation(id) {
  currentConversationId = id;
  const res = await fetch("/api/history?conversation_id=" + id);
  const data = await res.json();
  messages = data.messages || [];
  chatEl.innerHTML = "";
  messages.forEach(m => addMessage(m.role === "user" ? "user" : "ai", m.content));
  await loadConversations();
}

async function createNewConversation() {
  const res = await fetch("/api/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user: userName })
  });
  const data = await res.json();
  currentConversationId = data.id;
  messages = [];
  chatEl.innerHTML = "";
  await loadConversations();
}

async function ensureConversation() {
  const conversations = await loadConversations();
  if (conversations.length > 0) {
    await openConversation(conversations[0].id);
  } else {
    await createNewConversation();
  }
}

newChatBtn.addEventListener("click", createNewConversation);

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text || !currentConversationId) return;

  addMessage("user", text);
  messages.push({ role: "user", content: text });
  input.value = "";

  const typingEl = addMessage("ai", "...");
  typingEl.classList.add("typing");

  const provider = document.getElementById("provider").value;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messages: messages,
        provider: provider,
        conversation_id: currentConversationId
      })
    });
    const data = await res.json();

    typingEl.classList.remove("typing");

    if (data.error) {
      typingEl.textContent = "Σφάλμα: " + data.error;
    } else {
      typingEl.textContent = data.reply;
      messages.push({ role: "assistant", content: data.reply });
      await loadConversations(); // refresh sidebar (title / order may have changed)
    }
  } catch (err) {
    typingEl.classList.remove("typing");
    typingEl.textContent = "Σφάλμα σύνδεσης: " + err.message;
  }
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

ensureConversation();
