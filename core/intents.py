"""
intents.py
----------
Predefined Resolution Request (RR) intents (NephroPlus billing context).

This is configuration-driven: update this list when the exact intents are
finalized — the LLM, router, and dashboard all read from here.
"""

INTENTS = [
    {"id": "bill_cancellation", "label": "Bill Cancellation",
     "desc": "Cancel an incorrect or duplicate bill", "color": "#ef4444"},
    {"id": "bill_regeneration", "label": "Bill Regeneration",
     "desc": "Issue a new bill after cancellation", "color": "#f59e0b"},
    {"id": "bill_correction", "label": "Bill Correction",
     "desc": "Fix amount or details on a bill", "color": "#eab308"},
    {"id": "refund_request", "label": "Refund Request",
     "desc": "Process a refund to the patient/center", "color": "#10b981"},
    {"id": "payment_issue", "label": "Payment Issue",
     "desc": "Payment failure or amount mismatch", "color": "#3b82f6"},
    {"id": "insurance_tpa", "label": "Insurance / TPA",
     "desc": "Insurance or TPA-related query", "color": "#8b5cf6"},
    {"id": "discount_request", "label": "Discount Request",
     "desc": "Apply a discount or concession", "color": "#ec4899"},
    {"id": "general_query", "label": "General Query",
     "desc": "Anything not covered above", "color": "#6b7280"},
]

INTENT_IDS = [i["id"] for i in INTENTS]
INTENT_MAP = {i["id"]: i for i in INTENTS}


def valid_intent(iid: str) -> str:
    """Fallback to general_query if the LLM returns an unknown intent."""
    return iid if iid in INTENT_MAP else "general_query"
