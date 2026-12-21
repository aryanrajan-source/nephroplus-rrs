// centers.js — center performance leaderboard
const GREEN = "#2fab8e", CORAL = "#ef5a52", AMBER = "#eaa52e", NAVY = "#0b5e86", GREY = "#8a97a5";

const user = Auth.require();
if (user) {
  document.getElementById("nav-user").textContent = user.u;
  document.getElementById("avatar").textContent = user.u.charAt(0).toUpperCase();
  document.getElementById("logout-btn").addEventListener("click", () => Auth.logout());
}
Auth.initSidebar();

function rateColor(r) { return r >= 70 ? GREEN : r >= 40 ? AMBER : CORAL; }

function renderPodium(rows) {
  const top = rows.slice(0, 3);
  const medals = ["🥇", "🥈", "🥉"];
  const order = [1, 0, 2]; // visual: 2nd, 1st, 3rd
  document.getElementById("podium").innerHTML = order.filter(i => top[i]).map(i => {
    const c = top[i];
    return `<div class="podium-card ${i === 0 ? "first" : ""}">
      <div class="pod-medal">${medals[i]}</div>
      <div class="pod-name">${c.center}</div>
      <div class="pod-score">${c.score}<small>score</small></div>
      <div class="pod-meta"><span>${c.rate}% resolved</span><span>${c.breached} breached</span></div>
    </div>`;
  }).join("");
}

function renderTable(rows) {
  const tb = document.getElementById("lb-tbody");
  if (!rows.length) { tb.innerHTML = `<tr><td colspan="9" class="empty-row">No data yet.</td></tr>`; return; }
  tb.innerHTML = rows.map((c, i) => {
    const rc = rateColor(c.rate);
    return `<tr>
      <td class="mono">${i + 1}</td>
      <td><b>${c.center}</b></td>
      <td>${c.total}</td>
      <td>${c.pending}</td>
      <td>${c.resolved}</td>
      <td>${c.breached ? `<span class="tag" style="background:${CORAL}1a;color:${CORAL};border:1px solid ${CORAL}44">${c.breached}</span>` : "0"}</td>
      <td>${c.avg_resolution || "—"}</td>
      <td><div class="lb-bar"><div class="lb-fill" style="width:${c.rate}%;background:${rc}"></div><span>${c.rate}%</span></div></td>
      <td><b style="color:${rateColor(c.score)}">${c.score}</b></td>
    </tr>`;
  }).join("");
}

async function load() {
  const r = await (await fetch("/api/centers/performance")).json();
  const rows = r.centers || [];
  renderPodium(rows);
  renderTable(rows);
}
document.getElementById("refresh-btn").addEventListener("click", load);
load();
