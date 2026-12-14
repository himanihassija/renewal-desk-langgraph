"""Delete the leftover test deals named 'ZZ Idempotency Test (delete me)'."""
import shutil
import subprocess

import swy_client as swy

DELETE = "salesforce_platform_apis.data.records.delete"
subprocess.run([shutil.which(swy.SWY) or swy.SWY, "add", "method", DELETE], check=False)

rows = swy.soql("SELECT Id, Name FROM Opportunity WHERE Name = 'ZZ Idempotency Test (delete me)'")
print("found", len(rows), "test deals")
for r in rows:
    res = swy.exec_tool(DELETE, {"version": swy.API_VERSION, "RECORD_ID": r["Id"]})
    print("deleted" if res.ok else "FAILED", r["Id"], "" if res.ok else res.message)
