@echo off
set PY=python
where python >nul 2>nul || set PY=py
where %PY% >nul 2>nul || (echo PYTHON IS NOT INSTALLED. Tell Claude. & pause & exit /b 1)
echo === 1/3 Installing the Python packages ===
%PY% -m pip install -r requirements.txt
echo.
echo === 2/3 Adding the Discount Percent field in Salesforce ===
%PY% create_field.py
echo.
echo === 3/3 Checking the policy file ===
call swy policy validate
echo.
echo Done. Copy everything shown above and send it to Claude.
pause
