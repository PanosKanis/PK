const convListEl = document.getElementById("userList");
const transcript = document.getElementById("transcript");
const currentUser = document.getElementById("currentUser");

async function loadConversations() {
  const res = await fetch("/api/admin/conversations");
  const data = await res.json();

  convListEl.innerHTML = "";
  (data.conversations || []).forEach(c => {
    const div = document.createElement("div");
    div.className = "user-item";
    div.innerHTML = `
      <div class="name">${escapeHtml(c.user)}</div>
      <div class="meta">${escapeHtml(c.title)} · ${c.count} μηνύματα</div>
    `;
    div.addEventListener("click", () => selectConversation(c, div));
    convListEl.appendChild(div);
  });
}

async function selectConversation(c, el) {
  document.querySelectorAll(".user-item").forEach(x => x.classList.remove("active"));
  el.classList.add("active");
  currentUser.textContent = c.user + " — " + c.title;

  const res = await fetch("/api/admin/history?conversation_id=" + c.id);
  const data = await res.json();

  transcript.innerHTML = "";
  (data.messages || []).forEach(m => {
    const div = document.createElement("div");
    div.className = "msg " + (m.role === "user" ? "user" : "ai");
    div.innerHTML = `${escapeHtml(m.content)}<span class="ts">${m.timestamp}</span>`;
    transcript.appendChild(div);
  });
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

loadConversations();
