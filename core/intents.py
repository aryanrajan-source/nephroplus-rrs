"""
intents.py
----------
Resolution-Request (RR) intents, organised by owning department.

Each intent carries:
  id       - stable key used across LLM / router / dashboard
  label    - human title
  desc     - one-line description (fed to the LLM)
  color    - dashboard accent
  team     - the department/team that owns it (single source of truth for routing)
  subtypes - finer categories the agent can optionally capture

Teams:  Billing Team · IT Team · SCM Team · Support Desk
"""

INTENTS = [
    # ===================== BILLING TEAM =====================
    {"id": "bill_cancellation", "label": "Bill Cancellation",
     "desc": "Cancel an incorrect or duplicate bill", "color": "#ef4444",
     "team": "Billing Team",
     "subtypes": ["Duplicate bill", "Wrong patient", "Service not rendered", "Billed in error"]},
    {"id": "bill_regeneration", "label": "Bill Regeneration",
     "desc": "Issue a new bill after cancellation or revision", "color": "#f97316",
     "team": "Billing Team",
     "subtypes": ["After cancellation", "Amount revision", "Print/format issue"]},
    {"id": "bill_correction", "label": "Bill Correction",
     "desc": "Fix amount or details on a bill", "color": "#f59e0b",
     "team": "Billing Team",
     "subtypes": ["Amount mismatch", "GST / tax error", "Patient details", "Service code"]},
    {"id": "refund_request", "label": "Refund Request",
     "desc": "Process a refund to the patient/center", "color": "#10b981",
     "team": "Billing Team",
     "subtypes": ["Double payment", "Excess collected", "Cancelled session", "Advance refund"]},
    {"id": "payment_issue", "label": "Payment Issue",
     "desc": "Payment failure or amount mismatch", "color": "#eab308",
     "team": "Billing Team",
     "subtypes": ["Payment failed", "Amount debited twice", "Gateway error", "UPI not reflected"]},
    {"id": "discount_request", "label": "Discount Request",
     "desc": "Apply a discount or concession", "color": "#ec4899",
     "team": "Billing Team",
     "subtypes": ["Senior citizen", "Scheme / concession", "Management approval", "Camp discount"]},
    {"id": "insurance_tpa", "label": "Insurance / TPA",
     "desc": "Insurance or TPA-related query", "color": "#d946ef",
     "team": "Billing Team",
     "subtypes": ["Pre-auth pending", "Claim status", "Claim rejection", "Document pending"]},

    # ===================== IT TEAM =====================
    {"id": "software_bug", "label": "Software Bug",
     "desc": "Application error, page not loading or a system bug", "color": "#3b82f6",
     "team": "IT Team",
     "subtypes": ["Login issue", "Page not loading", "Error on save", "Slow performance"]},
    {"id": "access_request", "label": "Access / Account",
     "desc": "User creation, password reset or role change", "color": "#6366f1",
     "team": "IT Team",
     "subtypes": ["New user creation", "Password reset", "Role / permission change", "Account unlock"]},
    {"id": "hardware_issue", "label": "Hardware Issue",
     "desc": "Printer, system, network or device not working", "color": "#0ea5e9",
     "team": "IT Team",
     "subtypes": ["Printer not working", "System down", "Network / internet", "Biometric device"]},
    {"id": "report_issue", "label": "Report Issue",
     "desc": "Report not generating or showing wrong data", "color": "#8b5cf6",
     "team": "IT Team",
     "subtypes": ["Report not generating", "Wrong data in report", "Export failing"]},

    # ===================== SCM TEAM (Supply Chain) =====================
    {"id": "inventory_shortage", "label": "Inventory Shortage",
     "desc": "Shortage of dialyzer, consumables or medicines", "color": "#14b8a6",
     "team": "SCM Team",
     "subtypes": ["Dialyzer shortage", "Consumables", "Medicines", "Reagents"]},
    {"id": "purchase_order", "label": "Purchase Order",
     "desc": "New PO, PO status or modification", "color": "#0d9488",
     "team": "SCM Team",
     "subtypes": ["New PO request", "PO status", "PO modification", "PO approval"]},
    {"id": "vendor_issue", "label": "Vendor Issue",
     "desc": "Delivery delay, quality or vendor payment problem", "color": "#059669",
     "team": "SCM Team",
     "subtypes": ["Delivery delay", "Quality issue", "Vendor payment", "Wrong item delivered"]},
    {"id": "stock_transfer", "label": "Stock Transfer",
     "desc": "Stock movement between centers or returns", "color": "#65a30d",
     "team": "SCM Team",
     "subtypes": ["Center-to-center transfer", "Stock return", "Expiry / damaged stock"]},

    # ===================== HR TEAM =====================
    {"id": "leave_request", "label": "Leave Request",
     "desc": "Leave application or approval", "color": "#f43f5e",
     "team": "HR Team",
     "subtypes": ["Casual leave", "Sick leave", "Emergency leave", "Comp-off"]},
    {"id": "payroll_issue", "label": "Payroll Issue",
     "desc": "Salary, deduction or payslip problem", "color": "#e11d48",
     "team": "HR Team",
     "subtypes": ["Salary not credited", "Deduction error", "Payslip issue", "Reimbursement"]},
    {"id": "attendance_issue", "label": "Attendance Issue",
     "desc": "Biometric, regularization or shift change", "color": "#be123c",
     "team": "HR Team",
     "subtypes": ["Biometric miss", "Regularization", "Shift change"]},
    {"id": "recruitment", "label": "Recruitment / Onboarding",
     "desc": "New hire, interview or onboarding", "color": "#fb7185",
     "team": "HR Team",
     "subtypes": ["New hire request", "Interview", "Onboarding", "Document verification"]},

    # ===================== OPERATIONS TEAM =====================
    {"id": "staff_shortage", "label": "Staff Shortage",
     "desc": "Shortage of nurse, technician or doctor", "color": "#a16207",
     "team": "Operations Team",
     "subtypes": ["Nurse", "Technician", "Doctor", "Front desk"]},
    {"id": "facility_issue", "label": "Facility Issue",
     "desc": "Water, electricity, AC or cleanliness problem", "color": "#ca8a04",
     "team": "Operations Team",
     "subtypes": ["Water supply", "Electricity", "AC / cooling", "Cleanliness"]},
    {"id": "machine_maintenance", "label": "Machine Maintenance",
     "desc": "Dialysis machine, RO plant or equipment breakdown", "color": "#854d0e",
     "team": "Operations Team",
     "subtypes": ["Dialysis machine", "RO plant", "Breakdown", "Preventive service"]},
    {"id": "scheduling", "label": "Scheduling",
     "desc": "Patient slot or staff roster scheduling", "color": "#d97706",
     "team": "Operations Team",
     "subtypes": ["Patient slot", "Shift roster", "Reschedule"]},

    # ===================== CLINICAL TEAM =====================
    {"id": "patient_complaint", "label": "Patient Complaint",
     "desc": "Treatment quality, staff behaviour or waiting time", "color": "#dc2626",
     "team": "Clinical Team",
     "subtypes": ["Treatment quality", "Staff behaviour", "Waiting time", "Cleanliness"]},
    {"id": "clinical_query", "label": "Clinical Query",
     "desc": "Protocol, medication or lab report query", "color": "#16a34a",
     "team": "Clinical Team",
     "subtypes": ["Protocol", "Medication", "Lab report", "Diet / nutrition"]},
    {"id": "infection_control", "label": "Infection Control",
     "desc": "Hygiene, sterilization or infection concern", "color": "#15803d",
     "team": "Clinical Team",
     "subtypes": ["Hygiene", "Sterilization", "Water culture"]},

    # ===================== QUALITY TEAM =====================
    {"id": "audit_finding", "label": "Audit Finding",
     "desc": "NABH, internal audit or documentation gap", "color": "#7c3aed",
     "team": "Quality Team",
     "subtypes": ["NABH", "Internal audit", "Documentation", "Non-conformity"]},
    {"id": "incident_report", "label": "Incident Report",
     "desc": "Adverse event or near-miss reporting", "color": "#9333ea",
     "team": "Quality Team",
     "subtypes": ["Adverse event", "Near miss", "Equipment failure"]},
    {"id": "feedback", "label": "Feedback / Suggestion",
     "desc": "Patient feedback or improvement suggestion", "color": "#a855f7",
     "team": "Quality Team",
     "subtypes": ["Patient feedback", "Suggestion", "Appreciation"]},

    # ===================== FALLBACK =====================
    {"id": "general_query", "label": "General Query",
     "desc": "Anything not covered above", "color": "#6b7280",
     "team": "Support Desk",
     "subtypes": ["Information", "Other"]},
]

INTENT_IDS = [i["id"] for i in INTENTS]
INTENT_MAP = {i["id"]: i for i in INTENTS}

# department -> [intent ids]  (handy for grouped UI)
DEPARTMENTS = {}
for _i in INTENTS:
    DEPARTMENTS.setdefault(_i["team"], []).append(_i["id"])


def valid_intent(iid: str) -> str:
    """Fallback to general_query if the LLM returns an unknown intent."""
    return iid if iid in INTENT_MAP else "general_query"


def team_for(iid: str) -> str:
    """Owning team for an intent (single source of truth)."""
    return INTENT_MAP.get(iid, INTENT_MAP["general_query"])["team"]


def subtypes_for(iid: str) -> list[str]:
    return INTENT_MAP.get(iid, {}).get("subtypes", [])
