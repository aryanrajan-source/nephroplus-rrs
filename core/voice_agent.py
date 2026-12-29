"""
voice_agent.py
--------------
The brain of the AI voice agent. It handles the live call conversation,
gathers the required info (intent + bill_id), and once complete returns a
structured RR. Understanding happens HERE (during the call), not at the
dashboard.

Backed by a local Ollama LLM. Includes a keyword fallback so the demo never
crashes if the model is unavailable.
"""
import json
import re
import config
from core.intents import INTENTS, INTENT_MAP, valid_intent, DEPARTMENTS


def _intent_list_text() -> str:
    """Group intents by owning team, with their sub-types, for the LLM."""
    lines = []
    for team, ids in DEPARTMENTS.items():
        lines.append(f"\n[{team}]")
        for iid in ids:
            i = INTENT_MAP[iid]
            subs = ", ".join(i.get("subtypes", []))
            lines.append(f'- {i["id"]}: {i["label"]} ({i["desc"]}) | sub-types: {subs}')
    return "\n".join(lines)


AGENT_PROMPT = f"""You are the AI helpline agent for NephroPlus (dialysis centers).
Centers call you to raise resolution requests across Billing, IT and Supply
Chain (SCM). You must handle the call yourself and classify it correctly.

Available intents, grouped by the team that will handle them (pick exactly one id):
{_intent_list_text()}

To complete a request you need:
- intent (the single best-matching id above)
- reference: for Billing intents this is the bill_id (bill number); for IT/SCM
  intents it can be a ticket/PO number OR a one-line description of the issue.
- rr_sub_type: pick the closest sub-type for the chosen intent (optional but preferred).
(center and patient are OPTIONAL — capture if offered, never ask for them.)

Your job each turn:
- Read the whole conversation. Never re-ask something already provided.
- First understand which team/intent it belongs to, then ask only for the
  missing reference (one thing at a time).
- The moment intent + reference are known, set done:true and confirm.
- If the caller says everything at once, go straight to done:true.
- Keep replies short and natural, in Hinglish (Hindi-English), like a phone call.

ALWAYS return exactly ONE JSON object:
{{"done": false, "reply": "<next short question in Hinglish>"}}
   -- when more info is needed
OR
{{"done": true, "reply": "<confirmation in Hinglish>",
  "intent": "<id>", "rr_sub_type": "<sub-type>", "center": "", "patient": "",
  "bill_id": "<bill/PO/ticket no. or short ref>",
  "action": "<one-line summary of what to do>", "priority": "normal"}}
   -- when intent + reference are captured
"""

GREETING = ("NephroPlus helpline, namaste. Bataiye Billing, IT ya SCM — kis "
            "cheez ke liye call kiya hai?")


# ---------------- Gemini backend (preferred) ----------------
_gemini_client = None


def _get_gemini():
    global _gemini_client
    if _gemini_client is None:
        from google import genai
        _gemini_client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _gemini_client


def _gemini_json(messages: list[dict]) -> dict | None:
    """Run the conversation through Gemini and parse a single JSON reply."""
    try:
        from google.genai import types
        client = _get_gemini()
        system = messages[0]["content"]
        # build transcript for the turn
        convo = "\n".join(
            ("Caller: " if m["role"] == "user" else "Agent: ") + m["content"]
            for m in messages[1:]
        )
        prompt = (system + "\n\n--- Conversation so far ---\n" + convo +
                  "\n\nReturn ONLY the next JSON object.")
        r = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
            ),
        )
        return json.loads(r.text)
    except Exception as e:
        print("Gemini error:", e)
        return None


def _ollama_json(messages: list[dict]) -> dict | None:
    import requests
    try:
        r = requests.post(
            f"{config.OLLAMA_HOST}/api/chat",
            json={
                "model": config.OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0.2},
            },
            timeout=90,
        )
        return json.loads(r.json()["message"]["content"])
    except Exception as e:
        print("Ollama error:", e)
        return None


def _llm_json(messages: list[dict]) -> dict | None:
    """Provider priority: Gemini -> Ollama -> None (keyword fallback)."""
    if config.has_gemini():
        data = _gemini_json(messages)
        if data is not None:
            return data
    return _ollama_json(messages)


def _keyword_fallback(transcript: str) -> dict:
    t = transcript.lower()
    intent = "general_query"
    # ---- Billing ----
    if "cancel" in t:
        intent = "bill_cancellation"
    elif "regenerate" in t or "naya bill" in t or "new bill" in t:
        intent = "bill_regeneration"
    elif "correct" in t or "galat" in t or "theek" in t:
        intent = "bill_correction"
    elif "refund" in t or "wapas" in t:
        intent = "refund_request"
    elif "payment" in t or "paisa" in t or "paise" in t or "upi" in t:
        intent = "payment_issue"
    elif "insurance" in t or "tpa" in t or "claim" in t:
        intent = "insurance_tpa"
    elif "discount" in t or "concession" in t:
        intent = "discount_request"
    # ---- IT ----
    elif "login" in t or "bug" in t or "error" in t or "not loading" in t or "slow" in t:
        intent = "software_bug"
    elif "password" in t or "access" in t or "account" in t or "user bana" in t or "permission" in t:
        intent = "access_request"
    elif "printer" in t or "system down" in t or "network" in t or "internet" in t or "device" in t or "hardware" in t:
        intent = "hardware_issue"
    elif "report" in t:
        intent = "report_issue"
    # ---- SCM ----
    elif "shortage" in t or "stock khatam" in t or "dialyzer" in t or "consumable" in t or "medicine" in t or "reagent" in t:
        intent = "inventory_shortage"
    elif "purchase order" in t or " po " in t or "p.o" in t:
        intent = "purchase_order"
    elif "vendor" in t or "supplier" in t or "delivery" in t or "wrong item" in t:
        intent = "vendor_issue"
    elif "transfer" in t or "stock return" in t or "expiry" in t or "damaged" in t:
        intent = "stock_transfer"
    # ---- HR ----
    elif "leave" in t or "chutti" in t or "chhutti" in t:
        intent = "leave_request"
    elif "salary" in t or "payroll" in t or "payslip" in t or "tankhwah" in t:
        intent = "payroll_issue"
    elif "attendance" in t or "biometric" in t or "shift change" in t:
        intent = "attendance_issue"
    elif "recruit" in t or "hiring" in t or "onboard" in t or "interview" in t:
        intent = "recruitment"
    # ---- Operations ----
    elif "staff short" in t or "nurse short" in t or "technician" in t or "staff nahi" in t:
        intent = "staff_shortage"
    elif "water" in t or "electricity" in t or "bijli" in t or " ac " in t or "cleanliness" in t or "facility" in t:
        intent = "facility_issue"
    elif "machine" in t or "ro plant" in t or "breakdown" in t or "maintenance" in t:
        intent = "machine_maintenance"
    elif "slot" in t or "roster" in t or "schedule" in t or "reschedule" in t:
        intent = "scheduling"
    # ---- Clinical ----
    elif "patient complaint" in t or "behaviour" in t or "behavior" in t or "waiting time" in t or "treatment quality" in t:
        intent = "patient_complaint"
    elif "protocol" in t or "medication" in t or "lab report" in t or "diet" in t:
        intent = "clinical_query"
    elif "infection" in t or "hygiene" in t or "steriliz" in t:
        intent = "infection_control"
    # ---- Quality ----
    elif "audit" in t or "nabh" in t or "non-conformity" in t or "documentation" in t:
        intent = "audit_finding"
    elif "incident" in t or "adverse" in t or "near miss" in t:
        intent = "incident_report"
    elif "feedback" in t or "suggestion" in t or "complaint box" in t:
        intent = "feedback"
    bill = re.search(r"\b(\d{3,8})\b", transcript)
    return {"intent": intent, "center": "", "patient": "",
            "bill_id": bill.group(1) if bill else "", "rr_sub_type": "",
            "action": transcript[:120], "priority": "normal"}


def _clean(data: dict) -> dict:
    intent = valid_intent(str(data.get("intent", "")).strip())
    return {
        "done": True,
        "reply": str(data.get("reply", "")).strip() or "Aapki request note kar li gayi hai. Dhanyavaad.",
        "intent": intent,
        "intent_label": INTENT_MAP[intent]["label"],
        "center": str(data.get("center", "")).strip(),
        "patient": str(data.get("patient", "")).strip(),
        "bill_id": str(data.get("bill_id", "")).strip(),
        "rr_sub_type": str(data.get("rr_sub_type", "")).strip(),
        "action": str(data.get("action", "")).strip(),
        "priority": str(data.get("priority", "normal")).strip().lower() or "normal",
    }


def converse(history: list[dict]) -> dict:
    """history: [{"role": "user"/"assistant", "content": ...}, ...]

    Returns {"done": bool, "reply": str, ...structured fields if done}.
    """
    messages = [{"role": "system", "content": AGENT_PROMPT}] + history[-12:]
    data = _llm_json(messages)

    if not data:
        joined = " ".join(h["content"] for h in history if h["role"] == "user")
        fb = _keyword_fallback(joined)
        if fb["bill_id"] and fb["intent"] != "general_query":
            fb["reply"] = f"Theek hai, aapki request note kar li — {fb['action']}. Dhanyavaad."
            return _clean(fb)
        return {"done": False,
                "reply": "Maaf kijiye, dobara bata sakte hain — kaunsa bill aur kya karna hai?"}

    if data.get("done"):
        return _clean(data)
    return {"done": False, "reply": data.get("reply", "Aur bataiye?")}
