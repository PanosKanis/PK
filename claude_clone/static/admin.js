const userList = document.getElementById("userList");
const transcript = document.getElementById("transcript");
const currentUser = document.getElementById("currentUser");

async function loadUsers() {
  const res = await fetch("/api/admin/users");
  const data = await res.json();

  userList.innerHTML = "";
  (data.users || []).forEach(u => {
    const div = document.createElement("div");
    div.className = "user-item";
    div.innerHTML = `
      <div class="name">${u.user}</div>
      <div class="meta">${u.count} μηνύματα</div>
    `;
    div.addEventListener("click", () => selectUser(u.user, div));
    userList.appendChild(div);
  });
}

async function selectUser(user, el) {
  document.querySelectorAll(".user-item").forEach(x => x.classList.remove("active"));
  el.classList.add("active");
  currentUser.textContent = user;

  const res = await fetch("/api/admin/history?user=" + encodeURIComponent(user));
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

loadUsers();
