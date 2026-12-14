@echo off
echo === STEP 1: asking to give Acme a 30 percent discount. It should say waiting for approval (exit 7). ===
call swy exec salesforce_platform_apis.data.records.update --input version=66.0 --input RECORD_ID=006fj00000RynhRAAR --body seed\acme-30.json
echo EXIT CODE: %errorlevel%
echo.
echo === NOW go to Slack, channel renewal-approvals, and click Approve on the NEWEST request. ===
echo === If you see no new request, still click Approve on the latest one you can see. ===
pause
echo.
echo === STEP 2: running the SAME call again after approval ===
call swy exec salesforce_platform_apis.data.records.update --input version=66.0 --input RECORD_ID=006fj00000RynhRAAR --body seed\acme-30.json
echo EXIT CODE: %errorlevel%
echo.
echo === Salesforce now ===
python check.py
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
