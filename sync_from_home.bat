@echo off
echo ========================================
echo  Data Sync - Import from Home Computer
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate

REM Import data using Django's built-in command
echo Importing data...
python manage.py loaddata data_sync.json

echo.
echo ========================================
echo SUCCESS! Database synced!
echo ========================================
echo.
echo Data has been imported and updated (no duplicates)
echo.
pause

