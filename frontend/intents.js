// intents.js — Intents & Routing catalog (menu page)
const CORAL = "#ef5a52", AMBER = "#eaa52e", GREY = "#8a97a5";

const user = Auth.require();
if (user) {
  document.getElementById("nav-user").textContent = user.u;
  document.getElementById("avatar").textContent = user.u.charAt(0).toUpperCase();
  document.getElementById("logout-btn").addEventListener("click", () => Auth.logout());
}
Auth.initSidebar();

const TEAM_ICON = {
  "Billing Team": "₹", "IT Team": "💻", "SCM Team": "📦", "HR Team": "👥",
  "Operations Team": "⚙️", "Clinical Team": "🩺", "Quality Team": "✅", "Support Desk": "🎫",
};

let groups = [];

function prC(p) { return p === "high" ? CORAL : p === "low" ? GREY : AMBER; }

function render() {
  const q = (document.getElementById("search").value || "").toLowerCase();
  const wrap = document.getElementById("dept-wrap");
  wrap.innerHTML = groups.map(g => {
    const items = g.intents.filter(i =>
      !q || i.label.toLowerCase().includes(q) || i.id.includes(q) ||
      i.subtypes.some(s => s.toLowerCase().includes(q)));
    if (!items.length) return "";
    return `
      <div class="dept-card">
        <div class="dept-head">
          <div class="dept-title"><span class="dept-ic">${TEAM_ICON[g.team] || "•"}</span> ${g.team}</div>
          <span class="dept-count">${items.length} intents · ${g.total} tickets</span>
        </div>
        <div class="intent-grid">
          ${items.map(i => `
            <div class="intent-tile" style="--ic:${i.color}">
              <div class="it-top">
                <span class="it-dot"></span>
                <span class="it-label">${i.label}</span>
                <span class="it-count">${i.count}</span>
              </div>
              <div class="it-desc">${i.desc}</div>
              <div class="it-subs">${i.subtypes.map(s => `<span class="it-sub">${s}</span>`).join("")}</div>
              <div class="it-foot">
                <span class="it-pri" style="color:${prC(i.priority)};background:${prC(i.priority)}1a;border:1px solid ${prC(i.priority)}44">${i.priority}</span>
                <span class="it-sla">⏱ SLA ${i.sla_hours}h</span>
                <span class="it-id">${i.id}</span>
              </div>
            </div>`).join("")}
        </div>
      </div>`;
  }).join("");
}

async function load() {
  const r = await (await fetch("/api/intents/catalog")).json();
  groups = r.groups || [];
  document.getElementById("total-badge").textContent = (r.total_intents || 0) + " intents";
  render();
}
document.getElementById("search").addEventListener("input", render);
load();
