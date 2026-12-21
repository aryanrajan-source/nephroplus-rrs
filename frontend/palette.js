// palette.js — global command palette (Cmd/Ctrl+K) for quick search + nav
(function () {
  const NAV = [
    { icon: "▦", label: "Overview / Dashboard", href: "/dashboard.html" },
    { icon: "☎", label: "Call Console", href: "/call.html" },
    { icon: "▤", label: "Resolution Board", href: "/kanban.html" },
    { icon: "◎", label: "Center Performance", href: "/centers.html" },
    { icon: "₹", label: "Billing", href: "/billing.html" },
    { icon: "☺", label: "HR / Users", href: "/hr.html" },
    { icon: "⤓", label: "Export CSV", href: "/api/rr/export" },
    { icon: "☾", label: "Toggle dark mode", action: "theme" },
  ];
  let tickets = [];
  let loaded = false;

  const el = document.createElement("div");
  el.id = "cmdk";
  el.className = "cmdk hidden";
  el.innerHTML = `
    <div class="cmdk-box">
      <input id="cmdk-input" placeholder="Search RRs, centers, bills, or jump to a page…" autocomplete="off" />
      <div id="cmdk-list" class="cmdk-list"></div>
      <div class="cmdk-foot"><span>↑↓ navigate</span><span>↵ open</span><span>esc close</span></div>
    </div>`;
  document.body.appendChild(el);
  const input = el.querySelector("#cmdk-input");
  const list = el.querySelector("#cmdk-list");
  let items = [], sel = 0;

  async function ensureTickets() {
    if (loaded) return;
    try { const d = await (await fetch("/api/rr")).json(); tickets = d.tickets || []; loaded = true; } catch (e) {}
  }

  function build(q) {
    q = q.trim().toLowerCase();
    const res = [];
    NAV.forEach(n => { if (!q || n.label.toLowerCase().includes(q)) res.push({ type: "nav", ...n }); });
    if (q) {
      tickets.filter(t => (`${t.rr_id} ${t.center} ${t.bill_id} ${t.intent} ${t.title || ""} ${t.action || ""}`).toLowerCase().includes(q))
        .slice(0, 8).forEach(t => res.push({
          type: "rr", icon: "☰",
          label: `${t.rr_id} · ${t.center || "—"}`,
          sub: `${t.intent || ""} · ${(t.status || "pending")}`,
          href: `/dashboard.html?rr=${encodeURIComponent(t.rr_id)}`,
        }));
    }
    return res.slice(0, 14);
  }

  function render() {
    list.innerHTML = items.map((it, i) => `
      <div class="cmdk-item ${i === sel ? "active" : ""}" data-i="${i}">
        <span class="cmdk-ic">${it.icon || "→"}</span>
        <span class="cmdk-txt">${it.label}${it.sub ? `<small>${it.sub}</small>` : ""}</span>
        <span class="cmdk-tag">${it.type === "rr" ? "RR" : "Go"}</span>
      </div>`).join("") || `<div class="cmdk-empty">No matches</div>`;
    list.querySelectorAll(".cmdk-item").forEach(d =>
      d.addEventListener("click", () => run(items[+d.dataset.i])));
  }

  function run(it) {
    if (!it) return;
    if (it.action === "theme") { document.getElementById("theme-toggle")?.click(); close(); return; }
    if (it.href) location.href = it.href;
  }

  function refresh() { items = build(input.value); sel = 0; render(); }
  async function open() { await ensureTickets(); el.classList.remove("hidden"); input.value = ""; refresh(); setTimeout(() => input.focus(), 30); }
  function close() { el.classList.add("hidden"); }

  if (location.hash === "#cmdk") open();
  input.addEventListener("input", refresh);
  el.addEventListener("click", e => { if (e.target.id === "cmdk") close(); });
  document.addEventListener("keydown", e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); el.classList.contains("hidden") ? open() : close(); return; }
    if (el.classList.contains("hidden")) return;
    if (e.key === "Escape") close();
    else if (e.key === "ArrowDown") { e.preventDefault(); sel = Math.min(sel + 1, items.length - 1); render(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); sel = Math.max(sel - 1, 0); render(); }
    else if (e.key === "Enter") { e.preventDefault(); run(items[sel]); }
  });
})();
