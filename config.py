"""
config.py
---------
Central configuration for the NephroPlus RRS system.
All tunable settings live here (LLM, storage, paths).
"""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
os.makedirs(DATA_DIR, exist_ok=True)

# ---- LLM providers ----
# Gemini (preferred if key present) -> Ollama (local) -> keyword fallback
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_LIVE_MODEL = os.getenv("GEMINI_LIVE_MODEL", "")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5")


def has_gemini() -> bool:
    return bool(GEMINI_API_KEY and GEMINI_API_KEY != "PASTE_YOUR_KEY_HERE")

# ---- WhatsApp notifications (Meta Cloud API) ----
# If token+phone id are set we send real WhatsApp messages, otherwise every
# message is logged to data/notifications.csv so the demo still works offline.
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")
WHATSAPP_API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v21.0")
# Approved Meta template names. If set, the FIRST message (outside the 24h
# session window) is sent as a template so WhatsApp accepts it. Leave blank to
# always send free text (only works inside an open session).
WHATSAPP_NEW_TEMPLATE = os.getenv("WHATSAPP_NEW_TEMPLATE", "")
WHATSAPP_REMINDER_TEMPLATE = os.getenv("WHATSAPP_REMINDER_TEMPLATE", "")
WHATSAPP_TEMPLATE_LANG = os.getenv("WHATSAPP_TEMPLATE_LANG", "en")
# hours after which an unresolved complaint triggers a reminder to the manager
REMINDER_HOURS = float(os.getenv("REMINDER_HOURS", "24"))
# how often the background scheduler scans for overdue tickets (seconds)
REMINDER_SCAN_SECONDS = float(os.getenv("REMINDER_SCAN_SECONDS", "300"))


def has_whatsapp() -> bool:
    return bool(WHATSAPP_TOKEN and WHATSAPP_PHONE_ID)

# ---- Google Sheets (optional; CSV fallback if absent) ----
GOOGLE_SA_FILE = os.getenv("GOOGLE_SA_FILE", os.path.join(BASE_DIR, "service_account.json"))
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
SHEET_TAB = os.getenv("SHEET_TAB", "RR_Tickets")

# ---- Local fallback store ----
LOCAL_SHEET = os.path.join(DATA_DIR, "rr_tickets.csv")

# ---- Sheet / CSV columns (single source of truth schema) ----
COLUMNS = [
    "rr_id", "timestamp", "center", "caller_name", "patient", "bill_id",
    "intent", "complaint", "action", "assigned_team", "priority",
    "sla_hours", "status", "source", "conversation", "resolved_at",
    "notified_at", "reminded_at", "title", "rr_sub_type", "watch_list",
    "expected_completion", "attachments",
]

# ---- Attachments (manual RR uploads) ----
ATTACH_DIR = os.path.join(DATA_DIR, "attachments")
os.makedirs(ATTACH_DIR, exist_ok=True)

# ---- Billing module (Bills List) ----
LOCAL_BILLS = os.path.join(DATA_DIR, "bills.csv")
BILL_COLUMNS = [
    "bill_number", "receipt_number", "center", "guest", "patient",
    "amount", "payment_mode", "bill_status", "is_draft",
    "casesheet_status", "date", "created_at",
]

# ---- HR module (Users List / center managers) ----
LOCAL_USERS = os.path.join(DATA_DIR, "users.csv")
USER_COLUMNS = [
    "user_id", "name", "username", "email", "phone",
    "role", "center", "status", "created_at",
]

# ---- Notification outbox (WhatsApp log) ----
LOCAL_NOTIFS = os.path.join(DATA_DIR, "notifications.csv")
NOTIF_COLUMNS = [
    "id", "timestamp", "rr_id", "center", "to_name", "to_phone",
    "kind", "channel", "status", "message",
]


def has_google_sheets() -> bool:
    """True only if both a sheet ID and credentials file are present."""
    return bool(GOOGLE_SHEET_ID and os.path.exists(GOOGLE_SA_FILE))
