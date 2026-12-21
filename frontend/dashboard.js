// dashboard.js — premium analytics (Aylin-style). Read-only + status update.

const NAVY = "#0b5e86", BLUE = "#4a9ed6", GREEN = "#2fab8e", CORAL = "#ef5a52", AMBER = "#eaa52e";
const GRID = "#eef1f5";
let allTickets = [];
let intentColors = {};
const charts = {};
Chart.defaults.animation = false;
Chart.defaults.font.family = "-apple-system,Segoe UI,Roboto,Arial,sans-serif";
Chart.defaults.color = "#8a97a5";

// ---- auth guard ----
const user = Auth.require();
if (user) {
  document.getElementById("nav-user").textContent = user.u;
  document.getElementById("user-name").textContent = user.u.charAt(0).toUpperCase() + user.u.slice(1);
  document.getElementById("avatar").textContent = user.u.charAt(0).toUpperCase();
  document.getElementById("logout-btn").addEventListener("click", () => Auth.logout());
}
Auth.initSidebar();

// ---- storage badge ----
(async () => {
  try {
    const h = await (await fetch("/api/health")).json();
    const s = document.getElementById("storage-status");
    const gs = h.storage === "google_sheets";
    const brain = (h.brain||"").startsWith("gemini") ? "✦ Gemini" : "Local LLM";
    s.textContent = (gs ? "● Sheets" : "● Local") + " · " + brain;
    s.style.color = gs ? GREEN : "#0b5e86";
  } catch (e) {}
})();

// ---- intents for filter ----
async function loadIntents() {
  try {
    const { intents } = await (await fetch("/api/intents")).json();
    const sel = document.getElementById("f-intent");
    intents.forEach(i => {
      intentColors[i.id] = i.color;
      const o = document.createElement("option");
      o.value = i.id; o.textContent = i.label;
      sel.appendChild(o);
    });
  } catch (e) {}
}

// ================= Chart helpers (minimal) =================
function drawBar(id, labels, data, color) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type: "bar",
    data: { labels, datasets: [{ data, backgroundColor: color, borderRadius: 6, maxBarThickness: 34 }] },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false }, ticks: { font: { size: 11 } } },
        y: { beginAtZero: true, ticks: { precision: 0, font: { size: 11 } }, grid: { color: GRID, drawBorder: false } },
      },
    },
  });
}
function drawDonut(id, labels, data, colors) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type: "doughnut",
    data: { labels, datasets: [{ data, backgroundColor: colors, borderWidth: 0, cutout: "68%" }] },
    options: { maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { font: { size: 12 }, usePointStyle: true, pointStyle: "circle", padding: 16 } } } },
  });
}
function drawLine(id, labels, data, color) {
  if (charts[id]) charts[id].destroy();
  const ctx = document.getElementById(id).getContext("2d");
  const grad = ctx.createLinearGradient(0, 0, 0, 230);
  grad.addColorStop(0, color + "33"); grad.addColorStop(1, color + "00");
  charts[id] = new Chart(document.getElementById(id), {
    type: "line",
    data: { labels, datasets: [{ data, borderColor: color, backgroundColor: grad, fill: true, tension: .4, borderWidth: 2.5, pointRadius: 3, pointBackgroundColor: color }] },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false }, ticks: { font: { size: 11 } } },
        y: { beginAtZero: true, ticks: { precision: 0, font: { size: 11 } }, grid: { color: GRID, drawBorder: false } },
      },
    },
  });
}
// tiny sparkline (no axes)
function drawSpark(id, data, color) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type: "line",
    data: { labels: data.map((_, i) => i), datasets: [{ data, borderColor: color, borderWidth: 2, pointRadius: 0, tension: .4, fill: false }] },
    options: { maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { enabled: false } }, scales: { x: { display: false }, y: { display: false } }, elements: { line: { capBezierPoints: true } } },
  });
}

// ================= Daily series from tickets =================
function lastNDays(n) {
  const out = [];
  const d = new Date();
  for (let i = n - 1; i >= 0; i--) {
    const x = new Date(d); x.setDate(d.getDate() - i);
    out.push(x.toISOString().slice(0, 10));
  }
  return out;
}
function seriesBy(days, dateOf, filt) {
  const map = Object.fromEntries(days.map(d => [d, 0]));
  allTickets.forEach(t => {
    if (filt && !filt(t)) return;
    const day = (dateOf(t) || "").slice(0, 10);
    if (day in map) map[day]++;
  });
  return days.map(d => map[d]);
}
function trendInfo(series) {
  const h = Math.floor(series.length / 2);
  const a = series.slice(0, h).reduce((x, y) => x + y, 0);
  const b = series.slice(h).reduce((x, y) => x + y, 0);
  if (a === 0 && b === 0) return { text: "—", up: true };
  if (a === 0) return { text: "▲ New", up: true };
  const pct = Math.round(((b - a) / a) * 1000) / 10;
  return { text: (pct >= 0 ? "▲ " : "▼ ") + Math.abs(pct) + "%", up: pct >= 0 };
}
function setTrend(id, series) {
  const el = document.getElementById(id);
  if (!el) return;
  const info = trendInfo(series);
  el.className = "mc-trend" + (info.up ? "" : " down");
  el.textContent = info.text;
}

// ================= Render =================
function isBreached(t) {
  const st = (t.status || "pending").toLowerCase();
  if (st === "resolved" || st === "done") return false;
  const created = new Date((t.timestamp || "").replace(" ", "T"));
  const sla = parseFloat(t.sla_hours || 0);
  if (!sla || isNaN(created)) return false;
  return (Date.now() - created.getTime()) > sla * 3600 * 1000;
}

function renderMetrics(s) {
  document.getElementById("kpi-total").textContent = s.total;
  document.getElementById("kpi-pending").textContent = s.pending;
  document.getElementById("kpi-resolved").textContent = s.resolved;
  document.getElementById("kpi-breached").textContent = s.breached || 0;
  document.getElementById("kpi-today").textContent = s.today;
  document.getElementById("kpi-avg").textContent = s.avg_resolution || 0;
  document.getElementById("kpi-centers").textContent = Object.keys(s.by_center || {}).length;
  const rate = s.total ? Math.round((s.resolved / s.total) * 100) : 0;
  document.getElementById("kpi-rate").textContent = rate + "%";

  // sparklines + trends
  const days = lastNDays(14);
  const open = t => !["resolved", "done"].includes((t.status || "").toLowerCase());
  const resolvedF = t => ["resolved", "done"].includes((t.status || "").toLowerCase());
  const sTotal = seriesBy(days, t => t.timestamp);
  const sPending = seriesBy(days, t => t.timestamp, open);
  const sResolved = seriesBy(days, t => t.resolved_at || t.timestamp, resolvedF);
  const sBreached = seriesBy(days, t => t.timestamp, isBreached);
  drawSpark("sp-total", sTotal, NAVY);
  drawSpark("sp-pending", sPending, BLUE);
  drawSpark("sp-resolved", sResolved, GREEN);
  drawSpark("sp-breached", sBreached, CORAL);
  setTrend("tr-total", sTotal);
  setTrend("tr-pending", sPending);
  setTrend("tr-resolved", sResolved);
  setTrend("tr-breached", sBreached);
}

function renderCharts(s) {
  const days = lastNDays(14);
  drawLine("ch-trend", days.map(d => d.slice(5)), seriesBy(days, t => t.timestamp), NAVY);
  drawBar("ch-intent", Object.keys(s.by_intent), Object.values(s.by_intent), BLUE);
  const stL = Object.keys(s.by_status);
  const stC = stL.map(k => (k === "resolved" || k === "done") ? GREEN : k === "pending" ? CORAL : AMBER);
  drawDonut("ch-status", stL, Object.values(s.by_status), stC);
  drawBar("ch-center", Object.keys(s.by_center), Object.values(s.by_center), NAVY);
  drawBar("ch-team", Object.keys(s.by_team || {}), Object.values(s.by_team || {}), BLUE);
}

function renderInsight(s) {
  const top = Object.entries(s.by_intent || {}).sort((a, b) => b[1] - a[1])[0];
  const topCenter = Object.entries(s.by_center || {}).sort((a, b) => b[1] - a[1])[0];
  let msg = `<b>${s.total}</b> total requests · `;
  if (top) msg += `<b>${top[0]}</b> is the top intent · `;
  msg += `<b>${s.pending}</b> pending`;
  if (s.breached) msg += ` · <b>${s.breached}</b> past SLA`;
  if (topCenter) msg += ` · busiest center <b>${topCenter[0]}</b>`;
  document.getElementById("insight").innerHTML = msg;
  document.getElementById("refreshed").textContent = "Last refreshed just now";
}

// ================= Table + filters =================
function applyFilters(rows) {
  const g = id => document.getElementById(id).value;
  const fi = g("f-intent"), fs = g("f-status").toLowerCase(), ft = g("f-team");
  const fc = g("f-center").toLowerCase(), fb = g("f-bill").toLowerCase();
  const ff = g("f-from"), fto = g("f-to");
  return rows.filter(t => {
    const day = (t.timestamp || "").slice(0, 10);
    return (!fi || t.intent === fi) && (!fs || (t.status || "").toLowerCase() === fs) &&
      (!ft || (t.assigned_team || "") === ft) && (!fc || (t.center || "").toLowerCase().includes(fc)) &&
      (!fb || String(t.bill_id || "").toLowerCase().includes(fb)) && (!ff || day >= ff) && (!fto || day <= fto);
  });
}
function populateTeamFilter() {
  const sel = document.getElementById("f-team");
  const teams = [...new Set(allTickets.map(t => t.assigned_team).filter(Boolean))].sort();
  const cur = sel.value;
  sel.innerHTML = '<option value="">All Teams</option>' +
    teams.map(t => `<option${t === cur ? " selected" : ""}>${t}</option>`).join("");
}
function badge(text, color) {
  return `<span class="tag" style="background:${color}1a;color:${color};border:1px solid ${color}44">${text}</span>`;
}
function renderTable() {
  const rows = applyFilters(allTickets);
  document.getElementById("tbl-count").textContent = rows.length;
  const tb = document.getElementById("rr-tbody");
  if (!rows.length) { tb.innerHTML = `<tr><td colspan="10" class="empty-row">No requests found.</td></tr>`; return; }
  tb.innerHTML = rows.map(t => {
    const st = (t.status || "pending").toLowerCase();
    const sc = (st === "resolved" || st === "done") ? GREEN : st === "pending" ? CORAL : AMBER;
    const pc = t.priority === "high" ? CORAL : t.priority === "low" ? "#8a97a5" : AMBER;
    const done = st === "resolved" || st === "done";
    const breached = isBreached(t);
    return `<tr class="rr-tr${breached ? " breach" : ""}" data-id="${t.rr_id}">
      <td class="mono">${breached ? '<span class="sla-dot" title="SLA breached">⚠</span> ' : ""}${t.rr_id}</td>
      <td class="muted">${(t.timestamp || "").slice(5, 16)}</td>
      <td>${t.center || "—"}</td>
      <td class="mono">${t.bill_id || "—"}</td>
      <td>${badge(t.intent, NAVY)}</td>
      <td class="act">${t.action || "—"}</td>
      <td>${t.assigned_team || "—"}</td>
      <td>${badge(t.priority || "normal", pc)}</td>
      <td>${badge(st, sc)}</td>
      <td>${done ? "" : `<button class="btn-xs" data-id="${t.rr_id}">✓ Resolve</button>`}</td>
    </tr>`;
  }).join("");
  tb.querySelectorAll(".btn-xs").forEach(b => b.addEventListener("click", e => { e.stopPropagation(); setStatus(b.dataset.id, "resolved"); }));
  tb.querySelectorAll(".rr-tr").forEach(r => r.addEventListener("click", () => openModal(r.dataset.id)));
}

async function setStatus(rr_id, status) {
  await fetch("/api/rr/status", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rr_id, status }) });
  await refresh();
}

// ---- modal ----
let modalId = null;
function openModal(rr_id) {
  const t = allTickets.find(x => x.rr_id === rr_id);
  if (!t) return;
  modalId = rr_id;
  document.getElementById("m-title").textContent = t.rr_id;
  const fields = [
    ["Timestamp", t.timestamp], ["Center", t.center], ["Bill Number", t.bill_id],
    ["Intent", t.intent], ["Action", t.action], ["Assigned Team", t.assigned_team],
    ["Priority", t.priority], ["SLA (hrs)", t.sla_hours], ["Status", t.status],
    ["Resolved At", t.resolved_at], ["Source", t.source], ["SLA Breached", isBreached(t) ? "YES ⚠" : "No"],
  ];
  let convoHtml = "";
  try {
    const conv = JSON.parse(t.conversation || "[]");
    if (conv.length) {
      convoHtml = `<div class="m-tlabel">Call conversation</div><div class="m-chat">` +
        conv.map(m => `<div class="m-bubble ${m.role === "user" ? "caller" : "bot"}"><small>${m.role === "user" ? "📞 Caller" : "🤖 Bot"}</small>${m.content}</div>`).join("") + `</div>`;
    }
  } catch (e) {}
  document.getElementById("m-body").innerHTML =
    fields.map(([k, v]) => `<div class="m-row"><span>${k}</span><b>${v || "—"}</b></div>`).join("") +
    (convoHtml || `<div class="m-transcript"><div class="m-tlabel">Call transcript</div>${t.complaint || "—"}</div>`);
  document.getElementById("modal").classList.remove("hidden");
}
function closeModal() { document.getElementById("modal").classList.add("hidden"); modalId = null; const b = document.getElementById("ai-suggest-box"); b.classList.add("hidden"); b.innerHTML = ""; }

async function aiSuggest() {
  if (!modalId) return;
  const box = document.getElementById("ai-suggest-box");
  box.classList.remove("hidden");
  box.innerHTML = `<div class="ai-sg-load">✨ Gemini is drafting a resolution…</div>`;
  try {
    const r = await (await fetch("/api/ai/suggest", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rr_id: modalId }) })).json();
    const steps = (r.steps || []).map(s => `<li>${s}</li>`).join("");
    box.innerHTML = `
      <div class="ai-sg-h">✨ AI Suggested Resolution <span class="ai-badge">${r.source === "gemini" ? "Gemini" : "Rules"}</span></div>
      ${steps ? `<div class="ai-sg-lbl">Action plan</div><ul class="ai-sg-steps">${steps}</ul>` : ""}
      ${r.reply ? `<div class="ai-sg-lbl">Draft reply to patient</div><div class="ai-sg-reply">${r.reply}<button class="ai-copy" data-t="${encodeURIComponent(r.reply)}">Copy</button></div>` : ""}`;
    const cb = box.querySelector(".ai-copy");
    if (cb) cb.addEventListener("click", () => { navigator.clipboard.writeText(decodeURIComponent(cb.dataset.t)); cb.textContent = "Copied!"; });
  } catch (e) { box.innerHTML = `<div class="ai-sg-load">AI suggestion unavailable.</div>`; }
}

// ================= WhatsApp alerts (notifications) =================
async function renderNotifications() {
  try {
    const r = await (await fetch("/api/notifications")).json();
    const list = r.notifications || [];
    const mode = document.getElementById("wa-mode");
    if (mode) {
      mode.textContent = r.whatsapp_live ? "● WhatsApp LIVE" : "● Demo log mode (no WhatsApp creds)";
      mode.style.color = r.whatsapp_live ? GREEN : AMBER;
    }
    document.getElementById("notif-count").textContent = list.length;
    const tb = document.getElementById("notif-tbody");
    if (!list.length) { tb.innerHTML = `<tr><td colspan="8" class="empty-row">No alerts yet. Managers get a WhatsApp as soon as a complaint is logged for their center.</td></tr>`; return; }
    tb.innerHTML = list.map(n => {
      const kc = n.kind === "reminder" ? AMBER : NAVY;
      const ok = (n.status === "sent");
      const sc = ok ? GREEN : n.status === "no_manager" ? AMBER : CORAL;
      return `<tr>
        <td class="muted">${(n.timestamp||"").slice(5,16)}</td>
        <td>${badge(n.kind||"new", kc)}</td>
        <td>${n.center||"—"}</td>
        <td>${n.to_name||"—"}</td>
        <td class="mono">${n.to_phone||"—"}</td>
        <td>${n.channel||"—"}</td>
        <td>${badge(n.status||"", sc)}</td>
        <td class="mono">${n.rr_id||"—"}</td>
      </tr>`;
    }).join("");
  } catch (e) {}
}

// ================= AI insights (Gemini) =================
async function loadAI(force) {
  const sum = document.getElementById("ai-summary");
  const al = document.getElementById("ai-alerts"), rc = document.getElementById("ai-recs");
  const src = document.getElementById("ai-src");
  if (force) sum.textContent = "Regenerating with Gemini…";
  try {
    const r = await (await fetch("/api/ai/insights" + (force ? "?refresh=1" : ""))).json();
    sum.textContent = r.summary || "—";
    src.textContent = r.source === "gemini" ? "Gemini" : "Rules";
    src.style.background = r.source === "gemini" ? "linear-gradient(90deg,#7c5cff,#4a9ed6)" : "#8a97a5";
    al.innerHTML = (r.alerts || []).map(a => `<li>${a}</li>`).join("") || "<li class='muted'>No alerts.</li>";
    rc.innerHTML = (r.recommendations || []).map(x => `<li>${x}</li>`).join("") || "<li class='muted'>—</li>";
  } catch (e) { sum.textContent = "AI brief unavailable."; }
}

// ================= Load / refresh =================
async function refresh() {
  const [s, d] = await Promise.all([
    (await fetch("/api/stats")).json(),
    (await fetch("/api/rr")).json(),
  ]);
  allTickets = d.tickets || [];
  populateTeamFilter();
  renderMetrics(s);
  renderCharts(s);
  renderInsight(s);
  renderTable();
  renderNotifications();
  loadAI(false);
}

// ---- events ----
document.getElementById("m-close").addEventListener("click", closeModal);
document.getElementById("modal").addEventListener("click", e => { if (e.target.id === "modal") closeModal(); });
document.querySelectorAll(".st-btn").forEach(b => b.addEventListener("click", async () => { if (modalId) { await setStatus(modalId, b.dataset.s); closeModal(); } }));
document.getElementById("apply-btn").addEventListener("click", renderTable);
document.getElementById("refresh-btn").addEventListener("click", refresh);
document.getElementById("ai-refresh").addEventListener("click", () => loadAI(true));
document.getElementById("ai-suggest-btn").addEventListener("click", aiSuggest);
document.getElementById("clear-btn").addEventListener("click", () => {
  ["f-intent", "f-status", "f-team", "f-center", "f-bill", "f-from", "f-to"].forEach(id => document.getElementById(id).value = "");
  renderTable();
});
document.getElementById("go-requests").addEventListener("click", () =>
  document.getElementById("requests-anchor").scrollIntoView({ behavior: "smooth" }));
document.getElementById("go-alerts").addEventListener("click", () =>
  document.getElementById("alerts-anchor").scrollIntoView({ behavior: "smooth" }));
document.getElementById("scan-btn").addEventListener("click", async (e) => {
  const b = e.currentTarget; const old = b.textContent; b.textContent = "Scanning…"; b.disabled = true;
  try { const r = await (await fetch("/api/notifications/scan", { method: "POST" })).json();
    b.textContent = `Sent ${r.sent||0} reminder(s)`; await renderNotifications(); }
  catch (e2) { b.textContent = "Scan failed"; }
  setTimeout(() => { b.textContent = old; b.disabled = false; }, 2500);
});
["f-center", "f-bill"].forEach(id => document.getElementById(id).addEventListener("keydown", e => { if (e.key === "Enter") renderTable(); }));

// ---- init ----
(async () => {
  await loadIntents();
  await refresh();
  // open a specific RR if arrived from the command palette
  const rrParam = new URLSearchParams(location.search).get("rr");
  if (rrParam && allTickets.some(t => t.rr_id === rrParam)) {
    document.getElementById("requests-anchor").scrollIntoView({ behavior: "smooth" });
    openModal(rrParam);
  }
  setInterval(refresh, 20000);
})();
