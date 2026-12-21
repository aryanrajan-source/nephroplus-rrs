"""
sheet_store.py
--------------
Central RR store. Uses Google Sheets when credentials + sheet ID are present,
otherwise falls back to a local CSV so the system runs with zero setup.

The calling code stays identical in both modes.
"""
import os
import csv
import threading
import config

_lock = threading.Lock()


# ---------------- Google Sheets backend ----------------
def _gs_worksheet():
    import gspread
    from google.oauth2.service_account import Credentials
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file(config.GOOGLE_SA_FILE, scopes=scopes)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(config.GOOGLE_SHEET_ID)
    try:
        ws = sh.worksheet(config.SHEET_TAB)
    except Exception:
        ws = sh.add_worksheet(title=config.SHEET_TAB, rows=2000, cols=len(config.COLUMNS))
        ws.append_row(config.COLUMNS)
    if not ws.row_values(1):
        ws.append_row(config.COLUMNS)
    return ws


# ---------------- Local CSV backend ----------------
def _ensure_local():
    if not os.path.exists(config.LOCAL_SHEET):
        with open(config.LOCAL_SHEET, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(config.COLUMNS)


def _read_local():
    _ensure_local()
    with open(config.LOCAL_SHEET, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ensure_schema():
    """Add any newly introduced columns to an existing local CSV in place.
    Keeps old data intact while supporting new features (e.g. WhatsApp stamps)."""
    if config.has_google_sheets():
        return
    _ensure_local()
    with open(config.LOCAL_SHEET, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, [])
    if header == config.COLUMNS:
        return
    with _lock:
        rows = _read_local()
        _write_local(rows)  # DictWriter re-emits the full current schema


def _write_local(rows):
    with open(config.LOCAL_SHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=config.COLUMNS)
        w.writeheader()
        w.writerows(rows)


# ---------------- Public API ----------------
def backend_name() -> str:
    return "google_sheets" if config.has_google_sheets() else "local_csv"


def add_ticket(row: dict):
    """Append one RR (dict keyed by COLUMNS)."""
    values = [str(row.get(c, "")) for c in config.COLUMNS]
    with _lock:
        if config.has_google_sheets():
            _gs_worksheet().append_row(values)
        else:
            _ensure_local()
            with open(config.LOCAL_SHEET, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(values)


def get_tickets() -> list[dict]:
    """Return all RRs (newest first)."""
    with _lock:
        if config.has_google_sheets():
            rows = list(_gs_worksheet().get_all_records())
        else:
            rows = _read_local()
    rows.reverse()
    return rows


def update_fields(rr_id: str, fields: dict) -> bool:
    """Update one or more columns for a single RR."""
    fields = {k: v for k, v in fields.items() if k in config.COLUMNS}
    with _lock:
        if config.has_google_sheets():
            ws = _gs_worksheet()
            cell = ws.find(rr_id)
            if not cell:
                return False
            for key, val in fields.items():
                ws.update_cell(cell.row, config.COLUMNS.index(key) + 1, str(val))
            return True
        rows = _read_local()
        found = False
        for r in rows:
            if r.get("rr_id") == rr_id:
                r.update({k: str(v) for k, v in fields.items()})
                found = True
        if found:
            _write_local(rows)
        return found


def update_status(rr_id: str, status: str) -> bool:
    """Update the status of a single RR."""
    with _lock:
        if config.has_google_sheets():
            ws = _gs_worksheet()
            cell = ws.find(rr_id)
            if not cell:
                return False
            ws.update_cell(cell.row, config.COLUMNS.index("status") + 1, status)
            return True
        rows = _read_local()
        found = False
        for r in rows:
            if r.get("rr_id") == rr_id:
                r["status"] = status
                found = True
        if found:
            _write_local(rows)
        return found
