// kanban.js — drag-and-drop resolution board
const GREEN = "#2fab8e", CORAL = "#ef5a52", AMBER = "#eaa52e", NAVY = "#0b5e86", GREY = "#8a97a5";
let tickets = [];

const user = Auth.require();
if (user) {
  document.getElementById("nav-user").textContent = user.u;
  document.getElementById("avatar").textContent = user.u.charAt(0).toUpperCase();
  document.getElementById("logout-btn").addEventListener("click", () => Auth.logout());
}
Auth.initSidebar();

function toast(msg, color) {
  let t = document.getElementById("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.className = "toast"; document.body.appendChild(t); }
  t.textContent = msg; t.style.background = color || NAVY; t.classList.add("show");
  clearTimeout(t._tm); t._tm = setTimeout(() => t.classList.remove("show"), 2600);
}

function norm(s) {
  s = (s || "pending").toLowerCase();
  if (s === "done") return "resolved";
  if (s === "assigned") return "pending";
  return ["pending", "in_progress", "resolved"].includes(s) ? s : "pending";
}
function slaInfo(t) {
  const st = norm(t.status);
  if (st === "resolved") return { txt: "Resolved", cls: "ok" };
  const created = new Date((t.timestamp || "").replace(" ", "T"));
  const sla = parseFloat(t.sla_hours || 0);
  if (!sla || isNaN(created)) return { txt: "", cls: "" };
  const left = sla - (Date.now() - created.getTime()) / 3600000;
  if (left < 0) return { txt: `SLA breached ${Math.abs(Math.round(left))}h`, cls: "breach" };
  if (left < 6) return { txt: `${Math.round(left)}h left`, cls: "warn" };
  return { txt: `${Math.round(left)}h left`, cls: "ok" };
}

function card(t) {
  const pc = t.priority === "high" ? CORAL : t.priority === "low" ? GREY : AMBER;
  const sla = slaInfo(t);
  return `<article class="kcard" draggable="true" data-id="${t.rr_id}">
    <div class="kc-top"><span class="mono kc-id">${t.rr_id}</span>
      <span class="tag" style="background:${pc}1a;color:${pc};border:1px solid ${pc}44">${t.priority || "normal"}</span></div>
    <div class="kc-intent">${t.intent || "general_query"}</div>
    <div class="kc-act">${t.title || t.action || (t.complaint || "").slice(0, 70) || "—"}</div>
    <div class="kc-meta"><span>🏥 ${t.center || "—"}</span>${t.bill_id ? `<span class="mono">🧾 ${t.bill_id}</span>` : ""}</div>
    <div class="kc-foot"><span class="kc-team">${t.assigned_team || "—"}</span>
      ${sla.txt ? `<span class="kc-sla ${sla.cls}">${sla.txt}</span>` : ""}</div>
  </article>`;
}

function render() {
  const q = (document.getElementById("k-search").value || "").toLowerCase();
  const cols = { pending: [], in_progress: [], resolved: [] };
  tickets.forEach(t => {
    if (q && !(`${t.rr_id} ${t.center} ${t.bill_id} ${t.intent} ${t.title || ""}`).toLowerCase().includes(q)) return;
    cols[norm(t.status)].push(t);
  });
  for (const k of Object.keys(cols)) {
    document.getElementById("col-" + k).innerHTML = cols[k].map(card).join("") ||
      `<div class="kempty">Drop cards here</div>`;
    document.getElementById("c-" + k).textContent = cols[k].length;
  }
  bindDrag();
}

let dragId = null;
function bindDrag() {
  document.querySelectorAll(".kcard").forEach(c => {
    c.addEventListener("dragstart", () => { dragId = c.dataset.id; c.classList.add("dragging"); });
    c.addEventListener("dragend", () => c.classList.remove("dragging"));
  });
}
document.querySelectorAll(".kcol").forEach(col => {
  const body = col.querySelector(".kcol-body");
  col.addEventListener("dragover", e => { e.preventDefault(); col.classList.add("drop"); });
  col.addEventListener("dragleave", () => col.classList.remove("drop"));
  col.addEventListener("drop", async e => {
    e.preventDefault(); col.classList.remove("drop");
    if (!dragId) return;
    const newStatus = col.dataset.status;
    const t = tickets.find(x => x.rr_id === dragId);
    if (!t || norm(t.status) === newStatus) { dragId = null; return; }
    t.status = newStatus; render();  // optimistic
    try {
      await fetch("/api/rr/status", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rr_id: dragId, status: newStatus }) });
      toast(`${dragId} → ${newStatus.replace("_", " ")}`, newStatus === "resolved" ? GREEN : NAVY);
    } catch (e2) { toast("Update failed", CORAL); }
    dragId = null;
  });
});

async function load() {
  const d = await (await fetch("/api/rr")).json();
  tickets = d.tickets || [];
  render();
}
document.getElementById("k-refresh").addEventListener("click", load);
document.getElementById("k-search").addEventListener("input", render);
load();
setInterval(load, 30000);
