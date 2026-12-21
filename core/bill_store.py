"""
bill_store.py
-------------
Billing module store (Bills List + Create Bill). CSV-backed so it runs
with zero setup, mirroring the main RR store design.
"""
import uuid
from datetime import datetime

import config
from core import csv_store

COLS = config.BILL_COLUMNS
PATH = config.LOCAL_BILLS


def get_bills() -> list[dict]:
    rows = csv_store.read_all(PATH, COLS)
    rows.reverse()  # newest first
    return rows


def add_bill(data: dict) -> dict:
    """Create one bill. Auto-generates bill/receipt numbers if absent."""
    now = datetime.now()
    row = {c: str(data.get(c, "")) for c in COLS}
    suf = uuid.uuid4().hex[:4].upper()
    if not row.get("bill_number"):
        row["bill_number"] = "BL" + now.strftime("%y%m%d%H%M%S") + suf
    if not row.get("receipt_number"):
        row["receipt_number"] = "RC" + now.strftime("%y%m%d%H%M%S") + suf
    if not row.get("date"):
        row["date"] = now.strftime("%Y-%m-%d")
    row["created_at"] = now.strftime("%Y-%m-%d %H:%M:%S")
    row.setdefault("bill_status", "unpaid")
    row.setdefault("is_draft", "no")
    csv_store.append(PATH, COLS, row)
    return row
