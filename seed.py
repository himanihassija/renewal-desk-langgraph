"""Add the sample renewal deals to your Salesforce dev org (fake data).

Run once:  python seed.py
"""
import swy_client as swy

DEALS = [
    {"Name": "Acme Corp - Annual Renewal", "StageName": "Negotiation/Review", "CloseDate": "2026-12-20", "Amount": 48000,
     "Description": "Renewal. Customer asked for 30% discount, usage down 40%, at risk."},
    {"Name": "Bluepeak Logistics - Annual Renewal", "StageName": "Proposal/Price Quote", "CloseDate": "2026-12-28", "Amount": 120000,
     "Description": "Renewal. Customer asked for 15% discount for a 2 year deal."},
    {"Name": "Orchid Health Systems - Annual Renewal", "StageName": "Negotiation/Review", "CloseDate": "2026-12-18", "Amount": 36000,
     "Description": "Renewal. No discount requested."},
    {"Name": "Tallgrass Foods - Annual Renewal", "StageName": "Negotiation/Review", "CloseDate": "2026-12-30", "Amount": 75000,
     "Description": "Renewal. At risk, evaluating a competitor, asked for 25% discount."},
    {"Name": "Kestrel Software - Annual Renewal", "StageName": "Proposal/Price Quote", "CloseDate": "2026-12-22", "Amount": 22000,
     "Description": "Renewal. Customer asked for 10% discount."},
    {"Name": "Nimbus Retail - Annual Renewal", "StageName": "Negotiation/Review", "CloseDate": "2026-12-26", "Amount": 60000,
     "Description": "Renewal. Threatening to leave. Asked for 50% discount."},
]

if __name__ == "__main__":
    existing = {r["Name"] for r in swy.soql("SELECT Name FROM Opportunity")}
    for deal in DEALS:
        if deal["Name"] in existing:
            print("already there:", deal["Name"])
            continue
        res = swy.exec_tool(swy.CREATE, {"version": swy.API_VERSION, "SOBJECT_API_NAME": "Opportunity"}, body=deal)
        print("created" if res.ok else "FAILED", deal["Name"], "" if res.ok else res.message)
