@echo off
echo === Testing Salesforce connection: list 3 accounts ===
call swy exec salesforce_platform_apis.data.queryAll.list --input version=66.0 --input "q=SELECT Id, Name FROM Account LIMIT 3"
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
