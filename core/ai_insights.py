"""
ai_insights.py
--------------
Gemini-powered analytics narrator. Feeds the current RR metrics to the LLM and
gets back a short executive summary, risk alerts and concrete recommendations.
Falls back to a rule-based summary when Gemini is unavailable.
"""
import json
from datetime import datetime

import config
from core import voice_agent  # reuse the configured Gemini client


def _fallback(stats: dict) -> dict:
    by_intent = stats.get("by_intent", {})
    by_center = stats.get("by_center", {})
    top_intent = max(by_intent.items(), key=lambda x: x[1])[0] if by_intent else "—"
    busiest = max(by_center.items(), key=lambda x: x[1])[0] if by_center else "—"
    rate = round((stats.get("resolved", 0) / stats["total"]) * 100) if stats.get("total") else 0
    alerts = []
    if stats.get("breached"):
        alerts.append(f"{stats['breached']} request(s) have breached SLA — escalate now.")
    if stats.get("pending", 0) > stats.get("resolved", 0):
        alerts.append("Pending backlog exceeds resolved count — add capacity.")
    recs = [
        f"Prioritise '{top_intent}' requests — they dominate the queue.",
        f"Audit center '{busiest}', it generates the most complaints.",
        "Clear SLA-breached tickets first to protect patient satisfaction.",
    ]
    return {
        "summary": (f"{stats.get('total', 0)} total requests with a {rate}% resolution rate. "
                    f"Top intent is '{top_intent}' and '{busiest}' is the busiest center."),
        "alerts": alerts or ["No critical SLA risks right now — queue is healthy."],
        "recommendations": recs,
        "source": "rules",
    }


def suggest_resolution(rr: dict) -> dict:
    """Draft a resolution plan + a polite reply to the caller for one RR."""
    ctx = {
        "intent": rr.get("intent"), "center": rr.get("center"),
        "bill_id": rr.get("bill_id"), "priority": rr.get("priority"),
        "complaint": rr.get("complaint") or rr.get("title") or "",
        "assigned_team": rr.get("assigned_team"),
    }
    if not config.has_gemini():
        return {
            "steps": [
                f"Verify bill {ctx['bill_id'] or 'details'} in the billing system.",
                f"Route to {ctx['assigned_team'] or 'the relevant team'} and confirm the fix.",
                "Call the patient back to confirm resolution and close the ticket.",
            ],
            "reply": ("Namaste, aapki request par hamari team kaam kar rahi hai. "
                      "Hum jald hi ispe update denge. Dhanyavaad."),
            "source": "rules",
        }
    try:
        from google.genai import types
        client = voice_agent._get_gemini()
        prompt = (
            "You are a senior NephroPlus billing-resolution specialist. For the "
            "complaint below, give the internal team a short action plan and a "
            "polite reply to send the patient (in simple Hindi-English mix).\n\n"
            f"COMPLAINT:\n{json.dumps(ctx, ensure_ascii=False)}\n\n"
            "Return ONLY JSON: {\"steps\": [\"3-4 concrete internal steps\"], "
            "\"reply\": \"1-2 sentence message to the patient\"}"
        )
        r = client.models.generate_content(
            model=config.GEMINI_MODEL, contents=prompt,
            config=types.GenerateContentConfig(temperature=0.5, response_mime_type="application/json"))
        data = json.loads(r.text)
        data.setdefault("steps", [])
        data.setdefault("reply", "")
        data["source"] = "gemini"
        return data
    except Exception as e:
        print("AI suggest error:", e)
        return {"steps": [], "reply": "", "source": "error"}


def generate(stats: dict) -> dict:
    """Return {summary, alerts[], recommendations[], source}."""
    if not config.has_gemini():
        return _fallback(stats)
    try:
        from google.genai import types
        client = voice_agent._get_gemini()
        compact = {
            "total": stats.get("total"), "pending": stats.get("pending"),
            "resolved": stats.get("resolved"), "breached": stats.get("breached"),
            "today": stats.get("today"), "avg_resolution_hrs": stats.get("avg_resolution"),
            "by_intent": stats.get("by_intent"), "by_center": stats.get("by_center"),
            "by_priority": stats.get("by_priority"), "by_team": stats.get("by_team"),
        }
        prompt = (
            "You are an operations analyst for NephroPlus, a dialysis-center chain. "
            "Below are live metrics from the billing Resolution-Request (RR) system. "
            "Give a crisp executive read-out for a regional manager.\n\n"
            f"METRICS:\n{json.dumps(compact, ensure_ascii=False)}\n\n"
            "Return ONLY JSON with this shape:\n"
            '{"summary": "2-3 sentence plain-English overview",'
            ' "alerts": ["short risk/urgent items, max 3"],'
            ' "recommendations": ["concrete next actions, max 3"]}'
        )
        r = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.4, response_mime_type="application/json"),
        )
        data = json.loads(r.text)
        data["source"] = "gemini"
        data.setdefault("alerts", [])
        data.setdefault("recommendations", [])
        data["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return data
    except Exception as e:
        print("AI insights error:", e)
        out = _fallback(stats)
        return out
