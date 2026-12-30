"""
api.py
------
NephroPlus RRS backend (FastAPI).

Core principle: all understanding happens DURING the call (/api/call/turn).
The dashboard endpoints only READ — no LLM, no processing.

Run:  uvicorn api:app --reload --port 8100
"""
import io
import csv
import time
import threading
from datetime import datetime
from collections import Counter

from fastapi import FastAPI, Form, File, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import os
import uuid as _uuid

import config
from core.intents import INTENTS, INTENT_IDS, INTENT_MAP
from core import voice_agent, rr_builder, sheet_store, bill_store, user_store, notifier, router, ai_insights

app = FastAPI(title="NephroPlus RRS")


class TurnIn(BaseModel):
    session_id: str
    text: str = ""
    center: str = ""


class StatusIn(BaseModel):
    rr_id: str
    status: str


class BillIn(BaseModel):
    center: str = ""
    guest: str = ""
    patient: str = ""
    amount: str = ""
    payment_mode: str = ""
    bill_status: str = "unpaid"
    is_draft: str = "no"
    casesheet_status: str = ""
    bill_number: str = ""
    receipt_number: str = ""
    date: str = ""


class UserIn(BaseModel):
    name: str = ""
    username: str = ""
    email: str = ""
    phone: str = ""
    role: str = "Staff"
    center: str = ""
    status: str = "active"


class UserStatusIn(BaseModel):
    user_id: str
    status: str


class SuggestIn(BaseModel):
    rr_id: str


# in-memory active call sessions
sessions: dict[str, list] = {}


def _spell_id(rr_id: str) -> str:
    """Make the ticket ID easy to hear on a call (R R 2 6 ... dash 2 2 1 2 A)."""
    return " ".join("dash" if ch == "-" else ch for ch in rr_id)


def _dump_conv(hist: list) -> str:
    import json
    return json.dumps(list(hist), ensure_ascii=False)


@app.get("/api/health")
def health():
    if config.has_gemini():
        brain = "gemini:" + config.GEMINI_MODEL
    else:
        brain = "ollama:" + config.OLLAMA_MODEL
    return {"ok": True, "storage": sheet_store.backend_name(),
            "intents": len(INTENTS), "brain": brain}


@app.get("/api/intents")
def intents():
    return {"intents": INTENTS}


@app.get("/api/intents/catalog")
def intents_catalog():
    """Intents grouped by owning team, with routing (priority + SLA) merged.
    Powers the Intents & Routing menu page."""
    from core.intents import DEPARTMENTS
    tickets = sheet_store.get_tickets()
    counts = Counter((t.get("intent") or "general_query") for t in tickets)
    groups = []
    for team, ids in DEPARTMENTS.items():
        items = []
        for iid in ids:
            i = INTENT_MAP[iid]
            r = router.route(iid)
            items.append({
                "id": iid, "label": i["label"], "desc": i["desc"],
                "color": i["color"], "subtypes": i.get("subtypes", []),
                "priority": r["priority"], "sla_hours": r["sla_hours"],
                "count": counts.get(iid, 0),
            })
        groups.append({"team": team, "intents": items,
                       "total": sum(x["count"] for x in items)})
    return {"groups": groups, "total_intents": len(INTENT_MAP)}


# ---------------- Call side: understand + store ----------------
@app.post("/api/call/turn")
def call_turn(body: TurnIn):
    """Process one conversation turn. When the agent completes the request,
    build a structured RR, route it, and store it."""
    sid = body.session_id
    hist = sessions.setdefault(sid, [])

    # call start (no text yet) -> greeting
    if not body.text.strip() and not hist:
        hist.append({"role": "assistant", "content": voice_agent.GREETING})
        return {"done": False, "reply": voice_agent.GREETING, "rr": None}

    if body.text.strip():
        hist.append({"role": "user", "content": body.text.strip()})

    result = voice_agent.converse(hist)

    if not result.get("done"):
        hist.append({"role": "assistant", "content": result["reply"]})
        return {"done": False, "reply": result["reply"], "rr": None}

    # completed -> build + route + store (with full conversation)
    transcript = " | ".join(h["content"] for h in hist if h["role"] == "user")
    rr = rr_builder.build(result, transcript, center_override=body.center,
                          conversation=list(hist))

    # standard confirmation with ticket ID (same for every caller)
    # `reply` -> clean text for display;  `speak` -> spelled ID for clear TTS
    reply = (
        f"Aapki complaint darj kar li gayi hai. Aapka ticket ID hai "
        f"{rr['rr_id']}. Hamari team jald hi aapse sampark karegi. Dhanyavaad."
    )
    speak = (
        f"Aapki complaint darj kar li gayi hai. Aapka ticket ID hai "
        f"{_spell_id(rr['rr_id'])}. Hamari team jald hi aapse sampark karegi. Dhanyavaad."
    )
    hist.append({"role": "assistant", "content": reply})
    rr["conversation"] = _dump_conv(hist)
    sheet_store.add_ticket(rr)
    # fire-and-forget WhatsApp alert to the center manager
    try:
        notifier.notify_new_complaint(rr)
    except Exception:
        pass
    sessions.pop(sid, None)
    return {"done": True, "reply": reply, "speak": speak, "ticket_id": rr["rr_id"], "rr": rr}


# ---------------- Dashboard side: read-only ----------------
@app.get("/api/rr")
def list_rr():
    """Return all RRs grouped by intent. No LLM — pure read."""
    tickets = sheet_store.get_tickets()
    grouped = {iid: [] for iid in INTENT_IDS}
    for t in tickets:
        grouped.setdefault(t.get("intent") or "general_query", []).append(t)
    return {"total": len(tickets), "tickets": tickets, "grouped": grouped,
            "updated": time.time()}


def _is_breached(t) -> bool:
    """True if an open RR has crossed its SLA window."""
    status = (t.get("status") or "pending").lower()
    if status in ("resolved", "done"):
        return False
    try:
        created = datetime.strptime(t.get("timestamp", ""), "%Y-%m-%d %H:%M:%S")
        sla = float(t.get("sla_hours") or 0)
    except (ValueError, TypeError):
        return False
    return sla > 0 and (datetime.now() - created).total_seconds() > sla * 3600


@app.get("/api/stats")
def stats():
    """Aggregated metrics for dashboard charts."""
    tickets = sheet_store.get_tickets()
    by_intent = Counter(t.get("intent") or "general_query" for t in tickets)
    by_status = Counter((t.get("status") or "pending").lower() for t in tickets)
    by_center = Counter((t.get("center") or "Unknown") for t in tickets)
    by_priority = Counter((t.get("priority") or "normal").lower() for t in tickets)
    by_team = Counter((t.get("assigned_team") or "Unassigned") for t in tickets)
    by_day = Counter((t.get("timestamp") or "")[:10] for t in tickets if t.get("timestamp"))
    breached = sum(1 for t in tickets if _is_breached(t))

    # average resolution time (hours) over resolved RRs
    durations = []
    for t in tickets:
        if (t.get("status") or "").lower() in ("resolved", "done") and t.get("resolved_at"):
            try:
                c = datetime.strptime(t["timestamp"], "%Y-%m-%d %H:%M:%S")
                r = datetime.strptime(t["resolved_at"], "%Y-%m-%d %H:%M:%S")
                durations.append((r - c).total_seconds() / 3600)
            except (ValueError, TypeError, KeyError):
                pass
    avg_resolution = round(sum(durations) / len(durations), 1) if durations else 0

    today = time.strftime("%Y-%m-%d")
    return {
        "total": len(tickets),
        "pending": by_status.get("pending", 0),
        "resolved": by_status.get("resolved", 0) + by_status.get("done", 0),
        "today": by_day.get(today, 0),
        "breached": breached,
        "avg_resolution": avg_resolution,
        "by_intent": {INTENT_MAP.get(k, {}).get("label", k): v for k, v in by_intent.items()},
        "by_status": dict(by_status),
        "by_center": dict(by_center),
        "by_priority": dict(by_priority),
        "by_team": dict(by_team),
        "by_day": dict(sorted(by_day.items())),
    }


@app.post("/api/rr/status")
def set_status(body: StatusIn):
    ok = sheet_store.update_status(body.rr_id, body.status)
    # stamp resolution time when moved to resolved
    if ok and body.status.lower() in ("resolved", "done"):
        sheet_store.update_fields(body.rr_id,
                                  {"resolved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    elif ok:
        sheet_store.update_fields(body.rr_id, {"resolved_at": ""})
    return {"ok": ok}


@app.get("/api/rr/export")
def export_csv():
    """Download all RRs as a CSV file."""
    tickets = sheet_store.get_tickets()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=config.COLUMNS)
    w.writeheader()
    for t in tickets:
        w.writerow({c: t.get(c, "") for c in config.COLUMNS})
    buf.seek(0)
    fname = "nephroplus_rr_" + time.strftime("%Y%m%d_%H%M") + ".csv"
    return StreamingResponse(
        iter([buf.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={fname}"})


# ---------------- AI insights (Gemini) ----------------
_ai_cache = {"at": 0, "data": None}


@app.get("/api/ai/insights")
def ai_insights_endpoint(refresh: int = 0):
    """Gemini-generated executive summary of the current queue (cached 60s)."""
    now = time.time()
    if not refresh and _ai_cache["data"] and now - _ai_cache["at"] < 60:
        return _ai_cache["data"]
    data = ai_insights.generate(stats())
    _ai_cache.update(at=now, data=data)
    return data


@app.post("/api/ai/suggest")
def ai_suggest(body: SuggestIn):
    """Gemini-drafted resolution plan + patient reply for one RR."""
    rr = next((t for t in sheet_store.get_tickets() if t.get("rr_id") == body.rr_id), None)
    if not rr:
        return {"steps": [], "reply": "", "source": "not_found"}
    return ai_insights.suggest_resolution(rr)


@app.get("/api/centers/performance")
def centers_performance():
    """Per-center scorecard for the performance leaderboard."""
    tickets = sheet_store.get_tickets()
    agg = {}
    for t in tickets:
        c = (t.get("center") or "Unknown").strip() or "Unknown"
        a = agg.setdefault(c, {"center": c, "total": 0, "pending": 0,
                              "resolved": 0, "breached": 0, "_durations": []})
        a["total"] += 1
        st = (t.get("status") or "pending").lower()
        if st in ("resolved", "done"):
            a["resolved"] += 1
            if t.get("resolved_at"):
                try:
                    c0 = datetime.strptime(t["timestamp"], "%Y-%m-%d %H:%M:%S")
                    r0 = datetime.strptime(t["resolved_at"], "%Y-%m-%d %H:%M:%S")
                    a["_durations"].append((r0 - c0).total_seconds() / 3600)
                except (ValueError, TypeError, KeyError):
                    pass
        else:
            a["pending"] += 1
        if _is_breached(t):
            a["breached"] += 1
    out = []
    for a in agg.values():
        durs = a.pop("_durations")
        a["avg_resolution"] = round(sum(durs) / len(durs), 1) if durs else 0
        a["rate"] = round((a["resolved"] / a["total"]) * 100) if a["total"] else 0
        # simple score: resolution rate minus breach penalty
        a["score"] = max(0, a["rate"] - round((a["breached"] / a["total"]) * 100) if a["total"] else 0)
        out.append(a)
    out.sort(key=lambda x: (x["score"], x["rate"], -x["breached"]), reverse=True)
    return {"centers": out}


# ---------------- Manual RR creation (Create New RR) ----------------
@app.get("/api/formdata")
def form_data():
    """Dropdown data for the Create New RR form."""
    users = user_store.get_users()
    centers = sorted({(u.get("center") or "").strip() for u in users if u.get("center")} |
                     {(t.get("center") or "").strip() for t in sheet_store.get_tickets() if t.get("center")})
    teams = sorted({v[0] for v in router.ROUTING.values()})
    people = [{"name": u.get("name", ""), "username": u.get("username", ""),
              "center": u.get("center", "")} for u in users]
    return {"intents": INTENTS, "centers": [c for c in centers if c],
            "teams": teams, "people": people,
            "statuses": ["Assigned", "pending", "in_progress", "resolved"],
            "priorities": ["high", "normal", "low"]}


@app.post("/api/rr/create")
async def create_rr(
    title: str = Form(""),
    center: str = Form(""),
    priority: str = Form("normal"),
    rr_type: str = Form("general_query"),
    rr_sub_type: str = Form(""),
    assign_to: str = Form(""),
    expected_completion: str = Form(""),
    watch_list: str = Form(""),
    status: str = Form("Assigned"),
    description: str = Form(""),
    patient: str = Form(""),
    bill_id: str = Form(""),
    files: list[UploadFile] = File(default=[]),
):
    # save attachments
    saved = []
    for f in files or []:
        if not f or not f.filename:
            continue
        safe = _uuid.uuid4().hex[:8] + "_" + os.path.basename(f.filename)
        dest = os.path.join(config.ATTACH_DIR, safe)
        with open(dest, "wb") as out:
            out.write(await f.read())
        saved.append(safe)

    rr = rr_builder.build_manual({
        "title": title, "center": center, "priority": priority,
        "intent": rr_type, "rr_type": rr_type, "rr_sub_type": rr_sub_type,
        "assign_to": assign_to, "expected_completion": expected_completion,
        "watch_list": watch_list, "status": status, "description": description,
        "patient": patient, "bill_id": bill_id,
    }, attachments=saved)
    sheet_store.add_ticket(rr)
    try:
        notifier.notify_new_complaint(rr)
    except Exception:
        pass
    return {"ok": True, "rr_id": rr["rr_id"], "rr": rr}


# ---------------- Billing module ----------------
@app.get("/api/bills")
def list_bills():
    return {"bills": bill_store.get_bills()}


@app.post("/api/bills")
def create_bill(body: BillIn):
    row = bill_store.add_bill(body.model_dump())
    return {"ok": True, "bill": row}


# ---------------- HR module ----------------
@app.get("/api/users")
def list_users():
    return {"users": user_store.get_users()}


@app.post("/api/users")
def create_user(body: UserIn):
    row = user_store.add_user(body.model_dump())
    return {"ok": True, "user": row}


@app.post("/api/users/status")
def set_user_status(body: UserStatusIn):
    return {"ok": user_store.set_status(body.user_id, body.status)}


# ---------------- Notifications (WhatsApp outbox) ----------------
@app.get("/api/notifications")
def list_notifications():
    notifs = notifier.get_notifications()
    return {"notifications": notifs,
            "whatsapp_live": config.has_whatsapp(),
            "reminder_hours": config.REMINDER_HOURS}


@app.post("/api/notifications/scan")
def scan_reminders():
    """Manually trigger the overdue-complaint reminder sweep."""
    return {"sent": notifier.run_reminders()}


# ---------------- Startup: schema + reminder scheduler ----------------
def _reminder_loop():
    while True:
        time.sleep(config.REMINDER_SCAN_SECONDS)
        try:
            notifier.run_reminders()
        except Exception:
            pass


@app.on_event("startup")
def _startup():
    try:
        sheet_store.ensure_schema()
    except Exception:
        pass
    t = threading.Thread(target=_reminder_loop, daemon=True)
    t.start()


# ---------------- Attachments ----------------
app.mount("/attachments", StaticFiles(directory=config.ATTACH_DIR), name="attachments")

# ---------------- Frontend ----------------
app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
