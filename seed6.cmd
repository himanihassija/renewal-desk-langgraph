@echo off
echo === Adding the 6th made-up deal (asks for a 50 percent discount) ===
echo (Run this only ONCE.)
call swy exec salesforce_platform_apis.data.sobjects.create2 --input version=66.0 --input SOBJECT_API_NAME=Opportunity --body seed\opp6.json
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
