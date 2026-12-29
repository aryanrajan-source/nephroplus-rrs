"""
rr_builder.py
-------------
Turns the voice agent's completed output into a structured RR record,
applies routing (team/priority/SLA), and returns a row ready for storage.
"""
import json
import uuid
from datetime import datetime

from core import router


def build(agent_result: dict, transcript: str, center_override: str = "",
          conversation: list | None = None) -> dict:
    """agent_result: cleaned dict from voice_agent (done=True).
    conversation: full [{role, content}] history for the call record."""
    intent = agent_result.get("intent", "general_query")
    routed = router.route(intent, agent_result.get("priority", ""))

    rr_id = "RR" + datetime.now().strftime("%y%m%d") + "-" + uuid.uuid4().hex[:5].upper()
    return {
        "rr_id": rr_id,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "center": center_override or agent_result.get("center", ""),
        "caller_name": "",
        "patient": agent_result.get("patient", ""),
        "bill_id": agent_result.get("bill_id", ""),
        "intent": intent,
        "complaint": transcript,
        "action": agent_result.get("action", ""),
        "assigned_team": routed["assigned_team"],
        "priority": routed["priority"],
        "sla_hours": routed["sla_hours"],
        "status": "pending",
        "source": "voice_agent",
        "conversation": json.dumps(conversation or [], ensure_ascii=False),
        "resolved_at": "",
        "rr_sub_type": agent_result.get("rr_sub_type", ""),
    }


def build_manual(form: dict, attachments: list[str] | None = None) -> dict:
    """Build an RR from the manual 'Create New RR' form.
    RR Type maps to an intent; routing fills team/SLA unless overridden."""
    intent = form.get("intent") or form.get("rr_type") or "general_query"
    routed = router.route(intent, form.get("priority", ""))

    rr_id = "RR" + datetime.now().strftime("%y%m%d") + "-" + uuid.uuid4().hex[:5].upper()
    title = form.get("title", "").strip()
    desc = form.get("description", "").strip()
    complaint = (title + "\n" + desc).strip() if title else desc
    return {
        "rr_id": rr_id,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "center": form.get("center", ""),
        "caller_name": form.get("caller_name", ""),
        "patient": form.get("patient", ""),
        "bill_id": form.get("bill_id", ""),
        "intent": intent,
        "complaint": complaint,
        "action": title or desc[:80],
        "assigned_team": form.get("assign_to") or routed["assigned_team"],
        "priority": routed["priority"],
        "sla_hours": routed["sla_hours"],
        "status": form.get("status") or "pending",
        "source": "manual",
        "conversation": "[]",
        "resolved_at": "",
        "notified_at": "",
        "reminded_at": "",
        "title": title,
        "rr_sub_type": form.get("rr_sub_type", ""),
        "watch_list": form.get("watch_list", ""),
        "expected_completion": form.get("expected_completion", ""),
        "attachments": ",".join(attachments or []),
    }
