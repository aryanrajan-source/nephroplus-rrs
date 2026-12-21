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
from core.intents import INTENTS, INTENT_MAP, valid_intent


def _intent_list_text() -> str:
    return "\n".join(f'- {i["id"]}: {i["label"]} ({i["desc"]})' for i in INTENTS)


AGENT_PROMPT = f"""You are the AI billing-helpline agent for NephroPlus (dialysis centers).
NephroPlus centers call you for billing resolution requests (bill cancel,
regenerate, correct, refund, etc.). You must handle the call yourself.

Available intents (pick exactly one id):
{_intent_list_text()}

To complete a request you ONLY need these two:
- intent (from the list)
- bill_id (the bill number)
(center and patient are OPTIONAL — capture if offered, do not ask for them.)

Your job each turn:
- Read the whole conversation. Never re-ask something already provided.
- If intent or bill_id is still missing, ask for just that one thing.
- The moment intent + bill_id are known, set done:true and confirm.
- If the caller says everything at once, go straight to done:true.
- Keep replies short and natural, in Hinglish (Hindi-English), like a phone call.

ALWAYS return exactly ONE JSON object:
{{"done": false, "reply": "<next short question in Hinglish>"}}
   -- when more info is needed
OR
{{"done": true, "reply": "<confirmation in Hinglish>",
  "intent": "<id>", "center": "", "patient": "", "bill_id": "",
  "action": "<one-line summary of what to do>", "priority": "normal"}}
   -- when intent + bill_id are captured
"""

GREETING = ("NephroPlus billing helpline, namaste. Bataiye kaunse bill ya "
            "center ke liye call kiya hai?")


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
    if "cancel" in t:
        intent = "bill_cancellation"
    elif "regenerate" in t or "naya bill" in t or "new bill" in t:
        intent = "bill_regeneration"
    elif "correct" in t or "galat" in t or "theek" in t:
        intent = "bill_correction"
    elif "refund" in t or "wapas" in t:
        intent = "refund_request"
    elif "payment" in t or "paisa" in t or "paise" in t:
        intent = "payment_issue"
    elif "insurance" in t or "tpa" in t:
        intent = "insurance_tpa"
    elif "discount" in t or "concession" in t:
        intent = "discount_request"
    bill = re.search(r"\b(\d{3,8})\b", transcript)
    return {"intent": intent, "center": "", "patient": "",
            "bill_id": bill.group(1) if bill else "",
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
