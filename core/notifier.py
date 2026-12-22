"""
notifier.py
-----------
WhatsApp notifications for complaints (Resolution Requests).

Flow
----
1. A complaint is logged  ->  the center's manager gets a WhatsApp message.
2. If that complaint is still open after config.REMINDER_HOURS (default 24h),
   a reminder WhatsApp is sent once to the same manager.

Transport
---------
If WHATSAPP_TOKEN + WHATSAPP_PHONE_ID are set we call the Meta WhatsApp
Cloud API. Otherwise every message is recorded to data/notifications.csv with
channel="log" so the whole feature is demo-able with zero credentials.
Every message (sent or logged) is stored in the notification outbox and shown
on the dashboard.
"""
import uuid
from datetime import datetime

import config
from core import csv_store, user_store, sheet_store

NCOLS = config.NOTIF_COLUMNS
NPATH = config.LOCAL_NOTIFS


# ---------------- outbox ----------------
def get_notifications() -> list[dict]:
    rows = csv_store.read_all(NPATH, NCOLS)
    rows.reverse()
    return rows


def _log(rr_id, center, to_name, to_phone, kind, channel, status, message):
    csv_store.append(NPATH, NCOLS, {
        "id": uuid.uuid4().hex[:8],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "rr_id": rr_id, "center": center, "to_name": to_name,
        "to_phone": to_phone, "kind": kind, "channel": channel,
        "status": status, "message": message,
    })


# ---------------- transport ----------------
def _post(payload: dict) -> tuple[bool, str]:
    """POST a ready payload to the Meta WhatsApp Cloud API."""
    import requests
    url = (f"https://graph.facebook.com/{config.WHATSAPP_API_VERSION}"
           f"/{config.WHATSAPP_PHONE_ID}/messages")
    headers = {"Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
               "Content-Type": "application/json"}
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=15)
        ok = r.status_code < 300
        if not ok:
            print("WhatsApp API error:", r.status_code, r.text[:300])
        return ok, ("whatsapp" if ok else "error")
    except Exception as e:
        print("WhatsApp send error:", e)
        return False, "error"


def _send_whatsapp(phone: str, text: str, template: str = "",
                   params: list[str] | None = None) -> tuple[bool, str]:
    """Send via Meta Cloud API, else fall back to the local log.

    If a `template` name is configured we send an approved template message
    (works for the FIRST contact / outside the 24h session window). Otherwise
    a plain text message is sent (only delivered inside an open session).
    """
    if not config.has_whatsapp():
        return False, "log"
    if template:
        payload = {
            "messaging_product": "whatsapp", "to": phone, "type": "template",
            "template": {
                "name": template,
                "language": {"code": config.WHATSAPP_TEMPLATE_LANG},
                "components": [{
                    "type": "body",
                    "parameters": [{"type": "text", "text": str(p)} for p in (params or [])],
                }],
            },
        }
        ok, channel = _post(payload)
        return ok, ("template" if ok else channel)
    # free-text (session message)
    payload = {"messaging_product": "whatsapp", "to": phone,
               "type": "text", "text": {"body": text}}
    return _post(payload)


# ---------------- messages ----------------
def _msg_new(rr: dict, mgr: dict) -> str:
    return (
        f"🔔 *New Complaint — {rr.get('center', '')}*\n"
        f"Hi {mgr.get('name', 'Manager')}, a new resolution request has been "
        f"logged for your center.\n\n"
        f"Ticket: *{rr.get('rr_id', '')}*\n"
        f"Intent: {rr.get('intent', '')}\n"
        f"Bill: {rr.get('bill_id', '') or '—'}\n"
        f"Priority: {rr.get('priority', 'normal')}  |  SLA: {rr.get('sla_hours', '')}h\n"
        f"Details: {(rr.get('complaint') or '')[:180]}\n\n"
        f"Please action this via the NephroPlus RRS dashboard."
    )


def _msg_reminder(rr: dict, mgr: dict, hrs: float) -> str:
    return (
        f"⏰ *Reminder — Complaint still open*\n"
        f"Hi {mgr.get('name', 'Manager')}, ticket *{rr.get('rr_id', '')}* for "
        f"{rr.get('center', '')} is still unresolved after {int(hrs)} hours.\n\n"
        f"Intent: {rr.get('intent', '')}  |  Priority: {rr.get('priority', 'normal')}\n"
        f"Details: {(rr.get('complaint') or '')[:180]}\n\n"
        f"Kindly resolve it at the earliest. Thank you."
    )


# Template body parameters ({{1}}, {{2}}, ...). Keep this order in sync with
# the template you get approved in Meta Business Manager.
def _params_new(rr: dict, mgr: dict) -> list[str]:
    # e.g. body: "Hi {{1}}, new complaint {{2}} logged for {{3}}. Ticket {{4}}, priority {{5}}."
    return [
        mgr.get("name", "Manager"),
        rr.get("intent", "") or "general",
        rr.get("center", "") or "your center",
        rr.get("rr_id", ""),
        rr.get("priority", "normal") or "normal",
    ]


def _params_reminder(rr: dict, mgr: dict, hrs: float) -> list[str]:
    # e.g. body: "Reminder {{1}}: ticket {{2}} for {{3}} is open after {{4}} hours."
    return [
        mgr.get("name", "Manager"),
        rr.get("rr_id", ""),
        rr.get("center", "") or "your center",
        str(int(hrs)),
    ]


# ---------------- public actions ----------------
def notify_new_complaint(rr: dict) -> dict:
    """Alert the center manager about a freshly logged complaint."""
    center = rr.get("center", "")
    mgr = user_store.manager_for_center(center)
    if not mgr:
        _log(rr.get("rr_id", ""), center, "", "", "new", "none", "no_manager",
             f"No manager/phone configured for center '{center}'.")
        return {"sent": False, "reason": "no_manager"}

    text = _msg_new(rr, mgr)
    ok, channel = _send_whatsapp(mgr["phone"], text,
                                 template=config.WHATSAPP_NEW_TEMPLATE,
                                 params=_params_new(rr, mgr))
    status = "sent" if (ok or channel == "log") else "failed"
    _log(rr.get("rr_id", ""), center, mgr.get("name", ""), mgr["phone"],
         "new", channel, status, text)
    # stamp so reminders know the clock started
    sheet_store.update_fields(rr.get("rr_id", ""),
                              {"notified_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    return {"sent": status == "sent", "channel": channel, "to": mgr["phone"]}


def run_reminders() -> int:
    """Scan open complaints older than REMINDER_HOURS and remind managers once.
    Returns the number of reminders sent in this pass."""
    hrs = config.REMINDER_HOURS
    sent = 0
    for t in sheet_store.get_tickets():
        status = (t.get("status") or "pending").lower()
        if status in ("resolved", "done"):
            continue
        if (t.get("reminded_at") or "").strip():
            continue  # already reminded once
        ts = t.get("timestamp", "")
        try:
            created = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            continue
        age_h = (datetime.now() - created).total_seconds() / 3600
        if age_h < hrs:
            continue
        mgr = user_store.manager_for_center(t.get("center", ""))
        if not mgr:
            continue
        text = _msg_reminder(t, mgr, hrs)
        ok, channel = _send_whatsapp(mgr["phone"], text,
                                     template=config.WHATSAPP_REMINDER_TEMPLATE,
                                     params=_params_reminder(t, mgr, hrs))
        rstatus = "sent" if (ok or channel == "log") else "failed"
        _log(t.get("rr_id", ""), t.get("center", ""), mgr.get("name", ""),
             mgr["phone"], "reminder", channel, rstatus, text)
        sheet_store.update_fields(t.get("rr_id", ""),
                                  {"reminded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        sent += 1
    return sent
