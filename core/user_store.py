"""
user_store.py
-------------
HR module store (Users List + Create User). Doubles as the center -> manager
directory used by the WhatsApp notifier to find who to alert for a complaint.
"""
import uuid
from datetime import datetime

import config
from core import csv_store

COLS = config.USER_COLUMNS
PATH = config.LOCAL_USERS


def get_users() -> list[dict]:
    rows = csv_store.read_all(PATH, COLS)
    rows.reverse()
    return rows


def add_user(data: dict) -> dict:
    now = datetime.now()
    row = {c: str(data.get(c, "")) for c in COLS}
    if not row.get("user_id"):
        row["user_id"] = "U" + now.strftime("%y%m%d%H%M%S") + uuid.uuid4().hex[:4].upper()
    row["created_at"] = now.strftime("%Y-%m-%d %H:%M:%S")
    row.setdefault("status", "active")
    row.setdefault("role", "Staff")
    csv_store.append(PATH, COLS, row)
    return row


def set_status(user_id: str, status: str) -> bool:
    return csv_store.update_where(PATH, COLS, "user_id", user_id,
                                  {"status": status})


def manager_for_center(center: str) -> dict | None:
    """Find the active manager assigned to a center (for complaint alerts).

    Falls back to any active user at the center who has a phone number.
    """
    if not center:
        return None
    center_l = center.strip().lower()
    users = csv_store.read_all(PATH, COLS)
    managers = [u for u in users
                if (u.get("center") or "").strip().lower() == center_l
                and (u.get("status") or "active").lower() == "active"
                and u.get("phone")]
    if not managers:
        return None
    # prefer an explicit manager role
    for u in managers:
        if "manager" in (u.get("role") or "").lower():
            return u
    return managers[0]
