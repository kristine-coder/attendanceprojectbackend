@echo off
echo ========================================
echo  Data Sync - Export to Work Computer
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate

REM Export data using Django's built-in command
echo Exporting data...
python manage.py dumpdata core --indent 2 --output data_sync.json

echo.
echo ========================================
echo SUCCESS! 
echo ========================================
echo.
echo File created: data_sync.json
echo.
echo Now copy "data_sync.json" to your work computer
echo and run: sync_from_home.bat
echo.
pause

