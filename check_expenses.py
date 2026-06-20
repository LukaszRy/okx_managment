#!/usr/bin/env python3
import sqlite3
from datetime import datetime

db_path = r"E:\Python\okx-tracker\database\okx_tracker.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Manual expenses in database:")
cursor.execute("SELECT id, label, category, amount, currency, occurred_at FROM manual_expense")
rows = cursor.fetchall()
print(f"Total rows: {len(rows)}")
for row in rows:
    print(f"  {row}")

print("\nCheck time filter (since 365 days ago):")
cursor.execute("SELECT COUNT(*) FROM manual_expense WHERE occurred_at >= datetime('now', '-365 days')")
count = cursor.fetchone()[0]
print(f"Rows matching filter: {count}")

conn.close()
