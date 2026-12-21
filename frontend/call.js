// call.js — Call Console: browser STT + TTS, talks to /api/call/turn.

const callBtn = document.getElementById("call-btn");
const recInd = document.getElementById("rec-indicator");
const convoEl = document.getElementById("convo");
const resultEl = document.getElementById("result");
const typeInput = document.getElementById("type-input");
const sendBtn = document.getElementById("send-btn");
const centerEl = document.getElementById("center");

let onCall = false;
let sessionId = null;

// ---- auth guard ----
const user = Auth.require();
if (user) {
  document.getElementById("nav-user").textContent = user.u;
  const av = document.getElementById("avatar");
  if (av) av.textContent = user.u.charAt(0).toUpperCase();
  document.getElementById("logout-btn").addEventListener("click", () => Auth.logout());
}
Auth.initSidebar();

// ---- storage status badge ----
(async () => {
  try {
    const h = await (await fetch("/api/health")).json();
    const s = document.getElementById("storage-status");
    const gs = h.storage === "google_sheets";
    const brain = (h.brain || "").startsWith("gemini") ? "✦ Gemini" : "Local LLM";
    s.textContent = (gs ? "● Sheets" : "● Local") + " · " + brain;
    s.style.color = gs ? "#2fab8e" : "#0b5e86";
  } catch (e) {}
})();

// ---- Speech recognition (STT) ----
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
if (SR) {
  rec = new SR();
  rec.lang = "hi-IN";
  rec.continuous = false;
  rec.interimResults = false;
}

function addBubble(who, text) {
  const b = document.createElement("div");
  b.className = `cbubble ${who}`;
  b.innerHTML = `<small>${who === "bot" ? "🤖 Bot" : "📞 Caller"}</small>${text}`;
  convoEl.appendChild(b);
  convoEl.scrollTop = convoEl.scrollHeight;
}

// ---- Text to speech (TTS) ----
// `text` is shown in the bubble; `speakText` (optional) is what's spoken aloud.
function botSpeak(text, thenListen, speakText) {
  addBubble("bot", text);
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(speakText || text);
    u.lang = "hi-IN";
    u.rate = 1.0;
    u.onend = () => { if (thenListen && onCall) startListening(); };
    window.speechSynthesis.speak(u);
  } else if (thenListen && onCall) {
    startListening();
  }
}

function startListening() {
  if (!SR || !onCall) return;
  recInd.classList.remove("hidden");
  try { rec.start(); } catch (e) {}
}

if (rec) {
  rec.onresult = async (e) => {
    const text = e.results[0][0].transcript;
    recInd.classList.add("hidden");
    addBubble("caller", text);
    await sendTurn(text);
  };
  rec.onerror = () => recInd.classList.add("hidden");
  rec.onend = () => recInd.classList.add("hidden");
}

// ---- Call lifecycle ----
async function startCall() {
  if (onCall) return endCall();
  onCall = true;
  sessionId = "sess-" + Date.now();
  convoEl.innerHTML = "";
  resultEl.className = "result empty";
  resultEl.textContent = "Call chal rahi hai… caller se baat karo.";
  callBtn.textContent = "⛔ End Call";
  callBtn.classList.add("ending");
  await sendTurn(""); // trigger greeting
}

function endCall() {
  onCall = false;
  callBtn.textContent = "📞 Start Call";
  callBtn.classList.remove("ending");
  recInd.classList.add("hidden");
  if (window.speechSynthesis) window.speechSynthesis.cancel();
  if (rec) try { rec.stop(); } catch (e) {}
}

async function sendTurn(text) {
  try {
    const res = await fetch("/api/call/turn", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, text, center: centerEl.value.trim() }),
    });
    const data = await res.json();

    if (data.done) {
      botSpeak(data.reply, false, data.speak);
      renderRR(data.rr);
      endCall();
    } else {
      botSpeak(data.reply, true); // speak then listen for next turn
    }
  } catch (e) {
    addBubble("bot", "Server error — dobara try karo.");
  }
}

// ---- RR card ----
function renderRR(rr) {
  if (!rr) return;
  resultEl.className = "result";
  const rows = [
    ["RR ID", rr.rr_id],
    ["Intent", rr.intent],
    ["Bill No", rr.bill_id || "—"],
    ["Center", rr.center || "—"],
    ["Action", rr.action || "—"],
    ["Assigned", rr.assigned_team],
    ["Priority", rr.priority],
    ["SLA (hrs)", rr.sla_hours],
    ["Status", rr.status],
  ];
  resultEl.innerHTML =
    `<div class="rr-id">✅ ${rr.rr_id}</div>` +
    rows.slice(1).map(([k, v]) =>
      `<div class="rr-row"><span>${k}</span><b>${v}</b></div>`).join("");
}

// ---- events ----
callBtn.addEventListener("click", startCall);
sendBtn.addEventListener("click", () => {
  const t = typeInput.value.trim();
  if (!t || !onCall) return;
  addBubble("caller", t);
  typeInput.value = "";
  sendTurn(t);
});
typeInput.addEventListener("keydown", (e) => { if (e.key === "Enter") sendBtn.click(); });
