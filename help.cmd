@echo off
echo Saving Swytchcode help pages to help.txt ...
(
echo ===== swy --help
call swy --help
echo ===== swy exec --help
call swy exec --help
echo ===== swy policy --help
call swy policy --help
echo ===== swy policy add --help
call swy policy add --help
echo ===== swy approve --help
call swy approve --help
echo ===== swy sync --help
call swy sync --help
echo ===== swy runtime --help
call swy runtime --help
) > help.txt 2>&1
echo Done. Tell Claude "help done".
pause
