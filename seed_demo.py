#!/usr/bin/env python3
"""
seed_demo.py
------------
Resets the local store and seeds realistic demo RRs so the dashboard looks
populated during a presentation. Uses the real pipeline (router + builder),
NOT the LLM, so it is instant and deterministic.

Usage:  python seed_demo.py
"""
import os
import json
import random
from datetime import datetime, timedelta

import config
from core import sheet_store, router
from core.intents import INTENT_MAP

# (intent, center, bill_id, action, priority_hint)
DEMO = [
    ("bill_cancellation", "Hyderabad – Banjara Hills", "48213", "Cancel duplicate bill 48213", ""),
    ("bill_correction",   "Delhi – Rohini",           "55021", "Correct amount on bill 55021 from 5000 to 4500", ""),
    ("refund_request",    "Pune – Kothrud",           "77012", "Process refund for bill 77012 (double payment)", "high"),
    ("insurance_tpa",     "Mumbai – Andheri",         "60123", "Share TPA claim status for bill 60123", ""),
    ("payment_issue",     "Bengaluru – Jayanagar",    "66540", "Payment failed but amount debited — reconcile", "high"),
    ("discount_request",  "Delhi – Rohini",           "80001", "Apply senior-citizen concession on bill 80001", ""),
    ("bill_regeneration", "Chennai – T Nagar",        "49800", "Regenerate bill 49800 after correction", ""),
    ("bill_cancellation", "Hyderabad – Kukatpally",   "71234", "Cancel bill 71234 (wrong patient)", ""),
    ("general_query",     "Pune – Kothrud",           "",      "Clarify billing cycle for monthly dialysis package", ""),
    ("bill_correction",   "Mumbai – Andheri",         "52310", "Fix GST line on bill 52310", ""),
    ("refund_request",    "Bengaluru – Jayanagar",    "63001", "Refund excess collected on bill 63001", "high"),
    ("insurance_tpa",     "Chennai – T Nagar",        "48999", "TPA pre-auth pending for bill 48999", ""),
]

STATUSES = ["pending", "pending", "pending", "in_progress", "resolved"]


def main():
    # wipe local CSV
    if os.path.exists(config.LOCAL_SHEET):
        os.remove(config.LOCAL_SHEET)

    now = datetime.now()
    for idx, (intent, center, bill, action, phint) in enumerate(DEMO):
        routed = router.route(intent, phint)
        ts = now - timedelta(hours=random.randint(0, 60), minutes=random.randint(0, 59))
        status = random.choice(STATUSES)
        resolved_at = ""
        if status in ("resolved", "done"):
            resolved_at = (ts + timedelta(hours=random.randint(1, 20))).strftime("%Y-%m-%d %H:%M:%S")
        caller_line = f"{action}" + (f" (bill {bill})" if bill else "")
        conversation = [
            {"role": "assistant", "content": "NephroPlus billing helpline, namaste. Bataiye?"},
            {"role": "user", "content": caller_line},
            {"role": "assistant", "content": "Theek hai, aapki request note kar li gayi. Dhanyavaad."},
        ]
        rr = {
            "rr_id": "RR" + ts.strftime("%y%m%d") + f"-{1000+idx:04d}",
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "center": center,
            "caller_name": "",
            "patient": "",
            "bill_id": bill,
            "intent": intent,
            "complaint": action,
            "action": action,
            "assigned_team": routed["assigned_team"],
            "priority": routed["priority"],
            "sla_hours": routed["sla_hours"],
            "status": status,
            "source": "voice_agent",
            "conversation": json.dumps(conversation, ensure_ascii=False),
            "resolved_at": resolved_at,
        }
        sheet_store.add_ticket(rr)
        print(f"  + {rr['rr_id']}  {INTENT_MAP[intent]['label']:<20} {rr['status']}")

    print(f"\n✓ Seeded {len(DEMO)} demo RRs into {sheet_store.backend_name()}.")


if __name__ == "__main__":
    main()
