@echo off
echo === Same create call, run twice ===
echo.
echo --- Call 1
call swy exec salesforce_platform_apis.data.sobjects.create2 --input version=66.0 --input SOBJECT_API_NAME=Opportunity --body seed\idem.json
echo exit code: %ERRORLEVEL%
echo.
echo --- Call 2 (identical)
call swy exec salesforce_platform_apis.data.sobjects.create2 --input version=66.0 --input SOBJECT_API_NAME=Opportunity --body seed\idem.json
echo exit code: %ERRORLEVEL%
echo.
echo --- How many test records exist in Salesforce now?
call swy exec salesforce_platform_apis.data.queryAll.list --input version=66.0 --input "q=SELECT Id, Name FROM Opportunity WHERE Name = 'ZZ Idempotency Test (delete me)'"
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
