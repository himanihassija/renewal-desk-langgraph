@echo off
echo === Adding 5 made-up renewal deals to your Salesforce dev org ===
echo (Run this only ONCE, or you will get duplicates.)
for %%f in (seed\opp1.json seed\opp2.json seed\opp3.json seed\opp4.json seed\opp5.json) do (
  echo.
  echo Adding %%f
  call swy exec salesforce_platform_apis.data.sobjects.create2 --input version=66.0 --input SOBJECT_API_NAME=Opportunity --body %%f
)
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
