"""Put the demo deals back to their starting amounts so you can run the demo again.

Run:  python reset.py
"""
import json
from pathlib import Path

import swy_client as swy

seed_dir = Path(__file__).parent / "seed"
original = {}
for f in sorted(seed_dir.glob("opp*.json")):
    deal = json.loads(f.read_text(encoding="utf-8"))
    original[deal["Name"]] = deal["Amount"]

rows = swy.soql("SELECT Id, Name, Amount, Discount_Percent__c FROM Opportunity")
for row in rows:
    start = original.get(row["Name"])
    if start is None:
        continue
    if row["Amount"] == start and not row.get("Discount_Percent__c"):
        print("already clean:", row["Name"])
        continue
    # 0 is sent on purpose: it is not above any policy limit, and the policy
    # needs the field to be present on every call.
    result = swy.update_opportunity(row["Id"], start, 0)
    print("reset:", row["Name"], "->", "ok" if result.ok else result.message)
