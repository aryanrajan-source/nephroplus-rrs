"""
seed_hr_bills.py
----------------
Populate the HR (center managers) and Billing modules with demo data so the
WhatsApp complaint-alert flow has real recipients. Idempotent-ish: appends.

Run:  python seed_hr_bills.py
"""
from core import user_store, bill_store

# center -> (manager name, demo WhatsApp number)
MANAGERS = {
    "Delhi – Rohini":              ("Rahul Mehta",   "919812300001"),
    "Pune – Kothrud":             ("Sneha Kulkarni", "919812300002"),
    "Mumbai – Andheri":           ("Imran Shaikh",   "919812300003"),
    "Bengaluru – Jayanagar":      ("Divya Rao",      "919812300004"),
    "Chennai – T Nagar":          ("Karthik Iyer",   "919812300005"),
    "Bandra Hills":               ("Fatima Qureshi", "919812300006"),
    "Hyderabad – Banjara Hills":  ("Anil Reddy",     "919812300007"),
    "Hyderabad – Kukatpally":     ("Priya Nair",     "919812300008"),
    "Nagpur-Sadar":               ("Vikram Deshmukh","919812300009"),
    "बंजारा हिल्स":                ("Anil Reddy",     "919812300007"),
    "Jaipur":                     ("Meena Sharma",   "919812300010"),
}


def seed_managers():
    existing = {(u.get("center"), u.get("role")) for u in user_store.get_users()}
    n = 0
    for center, (name, phone) in MANAGERS.items():
        if (center, "Manager") in existing:
            continue
        uname = name.split()[0].lower() + "." + center.split()[0].lower().strip("–- ")
        user_store.add_user({
            "name": name, "username": uname,
            "email": uname.replace(" ", "") + "@nephroplus.com",
            "phone": phone, "role": "Manager", "center": center, "status": "active",
        })
        n += 1
    print(f"Managers added: {n}")


def seed_bills():
    if bill_store.get_bills():
        print("Bills already present, skipping.")
        return
    samples = [
        ("Delhi – Rohini", "Ramesh Gupta", "Ramesh Gupta", 4500, "UPI", "paid"),
        ("Mumbai – Andheri", "Sunita Patil", "Sunita Patil", 12800, "Insurance", "partial"),
        ("Chennai – T Nagar", "Arjun Menon", "Arjun Menon", 6200, "Card", "unpaid"),
        ("Pune – Kothrud", "Neha Jain", "Neha Jain", 3100, "Cash", "paid"),
        ("Bengaluru – Jayanagar", "Vivek Shetty", "Vivek Shetty", 9800, "Online", "unpaid"),
    ]
    for center, guest, patient, amt, mode, status in samples:
        bill_store.add_bill({
            "center": center, "guest": guest, "patient": patient,
            "amount": amt, "payment_mode": mode, "bill_status": status, "is_draft": "no",
        })
    print(f"Bills added: {len(samples)}")


if __name__ == "__main__":
    seed_managers()
    seed_bills()
    print("Done.")
