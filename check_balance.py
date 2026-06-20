#!/usr/bin/env python3
import sqlite3

db_path = r"E:\Python\okx-tracker\database\okx_tracker.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Sample rows from balance_snapshot (first 3):")
cursor.execute("SELECT captured_at, ccy, balance, usd_value, account_type FROM balance_snapshot LIMIT 3")
rows = cursor.fetchall()
for row in rows:
    print(f"  {row}")

print("\nCheck MAX(captured_at):")
cursor.execute("SELECT MAX(captured_at), COUNT(*) FROM balance_snapshot")
result = cursor.fetchone()
print(f"  Max timestamp: {result[0]}")
print(f"  Total rows: {result[1]}")

# Check if there are rows matching the max timestamp
cursor.execute("SELECT COUNT(*) FROM balance_snapshot WHERE captured_at = (SELECT MAX(captured_at) FROM balance_snapshot)")
matching = cursor.fetchone()[0]
print(f"  Rows matching max timestamp: {matching}")

conn.close()
