// hr.js — Users List + Create User (center managers for WhatsApp alerts)
const GREEN = "#2fab8e", CORAL = "#ef5a52", NAVY = "#0b5e86", GREY = "#8a97a5";
let allUsers = [];

const user = Auth.require();
if (user) {
  document.getElementById("nav-user").textContent = user.u;
  document.getElementById("avatar").textContent = user.u.charAt(0).toUpperCase();
  document.getElementById("logout-btn").addEventListener("click", () => Auth.logout());
}
Auth.initSidebar();

function badge(text, color) {
  return `<span class="tag" style="background:${color}1a;color:${color};border:1px solid ${color}44">${text}</span>`;
}

function applyFilters(rows) {
  const g = id => (document.getElementById(id).value || "").toLowerCase();
  const fn = g("f-name"), fu = g("f-username"), fe = g("f-email"), fs = g("f-status"), fr = g("f-role"), fc = g("f-center");
  return rows.filter(u =>
    (!fn || (u.name || "").toLowerCase().includes(fn)) &&
    (!fu || (u.username || "").toLowerCase().includes(fu)) &&
    (!fe || (u.email || "").toLowerCase().includes(fe)) &&
    (!fs || (u.status || "active").toLowerCase() === fs) &&
    (!fr || (u.role || "").toLowerCase() === fr) &&
    (!fc || (u.center || "").toLowerCase().includes(fc)));
}

function render() {
  const rows = applyFilters(allUsers);
  document.getElementById("tbl-count").textContent = rows.length;
  const tb = document.getElementById("user-tbody");
  if (!rows.length) { tb.innerHTML = `<tr><td colspan="8" class="empty-row">No users found. Click “Create User”.</td></tr>`; return; }
  tb.innerHTML = rows.map(u => {
    const active = (u.status || "active").toLowerCase() === "active";
    const roleMgr = (u.role || "").toLowerCase() === "manager";
    return `<tr>
      <td><b>${u.name || "—"}</b></td>
      <td>${u.username || "—"}</td>
      <td class="muted">${u.email || "—"}</td>
      <td class="mono">${u.phone || "—"}</td>
      <td>${badge(u.role || "Staff", roleMgr ? NAVY : GREY)}</td>
      <td>${u.center || "—"}</td>
      <td>${badge(active ? "active" : "inactive", active ? GREEN : CORAL)}</td>
      <td><button class="btn-xs" data-id="${u.user_id}" data-next="${active ? "inactive" : "active"}">${active ? "Disable" : "Enable"}</button></td>
    </tr>`;
  }).join("");
  tb.querySelectorAll(".btn-xs").forEach(b => b.addEventListener("click", async () => {
    await fetch("/api/users/status", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: b.dataset.id, status: b.dataset.next }) });
    await load();
  }));
}

async function load() {
  const r = await (await fetch("/api/users")).json();
  allUsers = r.users || [];
  render();
}

const modal = document.getElementById("modal");
document.getElementById("create-user").addEventListener("click", () => modal.classList.remove("hidden"));
document.getElementById("m-close").addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", e => { if (e.target.id === "modal") modal.classList.add("hidden"); });

document.getElementById("u-save").addEventListener("click", async () => {
  const v = id => document.getElementById(id).value.trim();
  const payload = {
    name: v("u-name"), username: v("u-username"), email: v("u-email"),
    phone: v("u-phone"), role: document.getElementById("u-role").value,
    center: v("u-center"), status: document.getElementById("u-status").value,
  };
  if (!payload.name || !payload.center) { document.getElementById("u-msg").textContent = "Name and Center are required"; return; }
  await fetch("/api/users", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  document.getElementById("u-msg").textContent = "Saved!";
  ["u-name", "u-username", "u-email", "u-phone", "u-center"].forEach(id => document.getElementById(id).value = "");
  await load();
  setTimeout(() => { modal.classList.add("hidden"); document.getElementById("u-msg").textContent = "Phone is needed to receive WhatsApp alerts."; }, 700);
});

document.getElementById("apply-btn").addEventListener("click", render);
document.getElementById("clear-btn").addEventListener("click", () => {
  ["f-name", "f-username", "f-email", "f-center"].forEach(id => document.getElementById(id).value = "");
  ["f-status", "f-role"].forEach(id => document.getElementById(id).value = "");
  render();
});

load();
