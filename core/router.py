"""
router.py
---------
Rule-based routing layer: maps an intent to its owning team, default
priority, and SLA. Configuration-driven — change the table, not the code.
"""

# intent -> (assigned_team, default_priority, sla_hours)
ROUTING = {
    "bill_correction":   ("Billing Team",        "normal", 24),
    "bill_cancellation": ("Billing Team",        "high",   12),
    "bill_regeneration": ("Billing Team",        "normal", 24),
    "refund_request":    ("Finance / Refunds",   "high",   48),
    "payment_issue":     ("Billing Team",        "high",   12),
    "insurance_tpa":     ("TPA Desk",            "normal", 48),
    "discount_request":  ("Billing + Approver",  "normal", 24),
    "general_query":     ("Support Desk",        "low",    72),
}

DEFAULT = ("Support Desk", "low", 72)


def route(intent: str, priority_override: str = "") -> dict:
    """Return routing decision for an intent.

    priority_override: if the LLM/caller flagged urgency, respect it.
    """
    team, priority, sla = ROUTING.get(intent, DEFAULT)
    if priority_override:
        priority = priority_override.strip().lower()
    return {"assigned_team": team, "priority": priority, "sla_hours": sla}
