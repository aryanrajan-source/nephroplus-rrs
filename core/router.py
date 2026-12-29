"""
router.py
---------
Rule-based routing layer. The owning TEAM for each intent lives in intents.py
(single source of truth); here we only hold the default priority + SLA per
intent. Change the tables, not the code.
"""
from core.intents import team_for

# intent -> (default_priority, sla_hours)
SLA_TABLE = {
    # Billing Team
    "bill_cancellation": ("high",   12),
    "bill_regeneration": ("normal", 24),
    "bill_correction":   ("normal", 24),
    "refund_request":    ("high",   48),
    "payment_issue":     ("high",   12),
    "discount_request":  ("normal", 24),
    "insurance_tpa":     ("normal", 48),
    # IT Team
    "software_bug":      ("high",   8),
    "access_request":    ("normal", 12),
    "hardware_issue":    ("high",   8),
    "report_issue":      ("normal", 24),
    # SCM Team
    "inventory_shortage":("high",   12),
    "purchase_order":    ("normal", 48),
    "vendor_issue":      ("normal", 48),
    "stock_transfer":    ("normal", 24),
    # HR Team
    "leave_request":     ("normal", 24),
    "payroll_issue":     ("high",   24),
    "attendance_issue":  ("normal", 24),
    "recruitment":       ("low",    72),
    # Operations Team
    "staff_shortage":    ("high",   8),
    "facility_issue":    ("high",   12),
    "machine_maintenance":("high",  6),
    "scheduling":        ("normal", 24),
    # Clinical Team
    "patient_complaint": ("high",   8),
    "clinical_query":    ("normal", 12),
    "infection_control": ("high",   4),
    # Quality Team
    "audit_finding":     ("normal", 48),
    "incident_report":   ("high",   8),
    "feedback":          ("low",    72),
    # Fallback
    "general_query":     ("low",    72),
}

DEFAULT_SLA = ("low", 72)


def route(intent: str, priority_override: str = "") -> dict:
    """Return routing decision for an intent.

    Team comes from intents.py; priority/SLA from SLA_TABLE.
    priority_override: if the LLM/caller flagged urgency, respect it.
    """
    team = team_for(intent)
    priority, sla = SLA_TABLE.get(intent, DEFAULT_SLA)
    if priority_override:
        priority = priority_override.strip().lower()
    return {"assigned_team": team, "priority": priority, "sla_hours": sla}
