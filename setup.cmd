@echo off
echo.
echo === Step 1: create a Swytchcode project in THIS folder ===
echo (If it asks which editor, pick the option that skips editor setup. If there is no such option, press Ctrl+C and tell Claude.)
call swy init
echo.
echo === Step 2: install the Salesforce methods ===
call swy get Salesforce
call swy add method salesforce_platform_apis.data.queryAll.list
call swy add method salesforce_platform_apis.data.sobjects.create2
call swy add method salesforce_platform_apis.data.records.update
echo.
echo === Step 3: sign in and connect Salesforce (a browser window will open) ===
call swy login
call swy auth connect salesforce
call swy auth status
echo.
echo === Step 4: check setup ===
call swy doctor
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
