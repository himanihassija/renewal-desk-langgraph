import swy_client as swy
rows = swy.soql("SELECT Name, Amount, Discount_Percent__c FROM Opportunity ORDER BY Name")
for r in rows:
    if "Renewal" in r["Name"]:
        print(r["Name"], "| amount", r["Amount"], "| discount", r["Discount_Percent__c"])
