const chatEl = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("input");
const clearBtn = document.getElementById("clearBtn");

let history = [];

function addMessage(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + (role === "user" ? "user" : "ai");
  div.textContent = text;
  chatEl.appendChild(div);
  chatEl.scrollTop = chatEl.scrollHeight;
  return div;
}

async function loadHistory() {
  try {
    const res = await fetch("/api/history");
    const data = await res.json();
    history = data.messages || [];
    chatEl.innerHTML = "";
    history.forEach(m => addMessage(m.role === "user" ? "user" : "ai", m.content));
  } catch (err) {
    console.error("Could not load history", err);
  }
}

clearBtn.addEventListener("click", async () => {
  if (!confirm("Clear all chat history?")) return;
  await fetch("/api/clear", { method: "POST" });
  history = [];
  chatEl.innerHTML = "";
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;

  addMessage("user", text);
  history.push({ role: "user", content: text });
  input.value = "";

  const typingEl = addMessage("ai", "...");
  typingEl.classList.add("typing");

  const provider = document.getElementById("provider").value;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: history, provider: provider })
    });
    const data = await res.json();

    typingEl.classList.remove("typing");

    if (data.error) {
      typingEl.textContent = "Σφάλμα: " + data.error;
    } else {
      typingEl.textContent = data.reply;
      history.push({ role: "assistant", content: data.reply });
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

loadHistory();
