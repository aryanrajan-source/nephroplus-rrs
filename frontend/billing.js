// billing.js — Bills List + Create Bill
const GREEN = "#2fab8e", CORAL = "#ef5a52", AMBER = "#eaa52e", NAVY = "#0b5e86", GREY = "#8a97a5";
let allBills = [];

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
  const fc = g("f-center"), fg = g("f-guest"), fb = g("f-bill"), fr = g("f-receipt");
  const fp = g("f-pay"), fs = g("f-status"), fd = g("f-draft");
  const ff = document.getElementById("f-from").value, ft = document.getElementById("f-to").value;
  return rows.filter(b => {
    const day = (b.date || "").slice(0, 10);
    return (!fc || (b.center || "").toLowerCase().includes(fc)) &&
      (!fg || (b.guest || "").toLowerCase().includes(fg)) &&
      (!fb || String(b.bill_number || "").toLowerCase().includes(fb)) &&
      (!fr || String(b.receipt_number || "").toLowerCase().includes(fr)) &&
      (!fp || (b.payment_mode || "").toLowerCase() === fp) &&
      (!fs || (b.bill_status || "").toLowerCase() === fs) &&
      (!fd || (b.is_draft || "no").toLowerCase() === fd) &&
      (!ff || day >= ff) && (!ft || day <= ft);
  });
}

function render() {
  const rows = applyFilters(allBills);
  document.getElementById("tbl-count").textContent = rows.length;
  const tb = document.getElementById("bill-tbody");
  if (!rows.length) { tb.innerHTML = `<tr><td colspan="10" class="empty-row">No bills found. Click “Create Bill”.</td></tr>`; return; }
  tb.innerHTML = rows.map(b => {
    const st = (b.bill_status || "unpaid").toLowerCase();
    const sc = st === "paid" ? GREEN : st === "cancelled" ? CORAL : st === "partial" ? AMBER : CORAL;
    return `<tr>
      <td class="mono">${b.bill_number || "—"}</td>
      <td class="mono">${b.receipt_number || "—"}</td>
      <td class="muted">${b.date || "—"}</td>
      <td>${b.center || "—"}</td>
      <td>${b.guest || "—"}</td>
      <td>${b.patient || "—"}</td>
      <td class="mono">₹${b.amount || "0"}</td>
      <td>${b.payment_mode || "—"}</td>
      <td>${badge(st, sc)}</td>
      <td>${(b.is_draft || "no").toLowerCase() === "yes" ? badge("draft", GREY) : "—"}</td>
    </tr>`;
  }).join("");
}

async function load() {
  const r = await (await fetch("/api/bills")).json();
  allBills = r.bills || [];
  render();
}

// modal
const modal = document.getElementById("modal");
document.getElementById("create-bill").addEventListener("click", () => modal.classList.remove("hidden"));
document.getElementById("m-close").addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", e => { if (e.target.id === "modal") modal.classList.add("hidden"); });

document.getElementById("b-save").addEventListener("click", async () => {
  const v = id => document.getElementById(id).value.trim();
  const payload = {
    center: v("b-center"), guest: v("b-guest"), patient: v("b-patient"),
    amount: v("b-amount"), payment_mode: document.getElementById("b-pay").value,
    bill_status: document.getElementById("b-status").value,
    casesheet_status: v("b-case"), is_draft: document.getElementById("b-draft").value,
  };
  if (!payload.center) { document.getElementById("b-msg").textContent = "Center is required"; return; }
  await fetch("/api/bills", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  document.getElementById("b-msg").textContent = "Saved!";
  ["b-center", "b-guest", "b-patient", "b-amount", "b-case"].forEach(id => document.getElementById(id).value = "");
  await load();
  setTimeout(() => { modal.classList.add("hidden"); document.getElementById("b-msg").textContent = ""; }, 700);
});

document.getElementById("apply-btn").addEventListener("click", render);
document.getElementById("clear-btn").addEventListener("click", () => {
  ["f-center", "f-guest", "f-bill", "f-receipt", "f-from", "f-to"].forEach(id => document.getElementById(id).value = "");
  ["f-pay", "f-status", "f-draft"].forEach(id => document.getElementById(id).value = "");
  render();
});

load();
