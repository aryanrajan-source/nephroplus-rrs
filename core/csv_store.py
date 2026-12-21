"""
csv_store.py
------------
Tiny generic CSV-backed table helper shared by the Billing, HR and
notification stores. Keeps each module to a few lines and thread-safe.
"""
import os
import csv
import threading

_lock = threading.Lock()


def ensure(path: str, columns: list[str]):
    """Create the file with a header if missing."""
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(columns)


def read_all(path: str, columns: list[str]) -> list[dict]:
    ensure(path, columns)
    with _lock:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))


def append(path: str, columns: list[str], row: dict):
    ensure(path, columns)
    values = [str(row.get(c, "")) for c in columns]
    with _lock:
        with open(path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(values)


def write_all(path: str, columns: list[str], rows: list[dict]):
    with _lock:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in columns})


def update_where(path: str, columns: list[str], key: str, value: str,
                 fields: dict) -> bool:
    """Update rows where row[key] == value. Returns True if any changed."""
    rows = read_all(path, columns)
    found = False
    for r in rows:
        if r.get(key) == value:
            r.update({k: str(v) for k, v in fields.items() if k in columns})
            found = True
    if found:
        write_all(path, columns, rows)
    return found
