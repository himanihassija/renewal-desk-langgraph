@echo off
echo === Policy test: trying a 50 percent discount on Nimbus. It should be BLOCKED. ===
call swy exec salesforce_platform_apis.data.records.update --input version=66.0 --input RECORD_ID=006fj00000RyrujAAB --body seed\block-test.json
echo EXIT CODE: %errorlevel%
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
