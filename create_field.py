"""One-time setup: add a "Discount Percent" field to Opportunity in your dev org.

Run:  python create_field.py
"""
import sys

import swy_client as swy


def main():
    print("1/4 Installing the Salesforce tool that can create fields...")
    import shutil
    import subprocess

    exe = shutil.which(swy.SWY) or swy.SWY
    subprocess.run([exe, "add", "method", swy.TOOLING_CREATE], check=False)

    print("2/4 Creating the field Opportunity.Discount_Percent__c ...")
    body = {
        "FullName": "Opportunity.Discount_Percent__c",
        "Metadata": {
            "label": "Discount Percent",
            "type": "Number",
            "precision": 5,
            "scale": 0,
            "description": "Renewal discount agreed by the Renewal Desk agent",
        },
    }
    result = swy.exec_tool(
        swy.TOOLING_CREATE, {"version": swy.API_VERSION, "SOBJECT_API_NAME": "CustomField"}, body=body
    )
    print("   ->", result.http_status, result.message)
    if not result.ok and "DUPLICATE" not in result.message.upper():
        print("Could not create the field. Copy the lines above to Claude.")
        sys.exit(1)

    print("3/4 Letting the admin profile see and edit the field...")
    perm_sets = swy.soql(
        "SELECT Id FROM PermissionSet WHERE Profile.Name = 'System Administrator'"
    )
    if not perm_sets:
        print("Could not find the admin permission set. Copy the lines above to Claude.")
        sys.exit(1)
    fls = {
        "ParentId": perm_sets[0]["Id"],
        "SobjectType": "Opportunity",
        "Field": "Opportunity.Discount_Percent__c",
        "PermissionsRead": True,
        "PermissionsEdit": True,
    }
    result = swy.exec_tool(
        swy.CREATE, {"version": swy.API_VERSION, "SOBJECT_API_NAME": "FieldPermissions"}, body=fls
    )
    print("   ->", result.http_status, result.message)

    print("4/4 Checking that Salesforce can read the field...")
    rows = swy.soql("SELECT Id, Name, Discount_Percent__c FROM Opportunity LIMIT 2")
    print("   -> OK, read", len(rows), "deals")
    print("Done.")


if __name__ == "__main__":
    main()
