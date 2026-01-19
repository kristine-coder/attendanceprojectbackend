@echo off
cls
echo.
echo ================================================================================
echo                    DJANGO LOGIN FIX - AUTOMATED SOLUTION
echo ================================================================================
echo.
echo This script will:
echo   1. Stop any running Django servers
echo   2. Start the CORRECT Django server
echo   3. Test if login works
echo.
echo ================================================================================
echo.
pause

echo.
echo [Step 1] Stopping any running Django servers...
echo.
taskkill /F /IM python.exe 2>nul
if %errorlevel% == 0 (
    echo   Done! Stopped existing Python processes.
    timeout /t 2 >nul
) else (
    echo   No Python processes were running.
)

echo.
echo [Step 2] Activating virtual environment...
echo.
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo   ERROR: Could not activate virtual environment!
    echo   Make sure you're in the correct directory.
    pause
    exit /b 1
)
echo   Done!

echo.
echo [Step 3] Verifying configuration...
echo.
python -c "import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings'); import django; django.setup(); from django.conf import settings; print('  Settings:', settings.SETTINGS_MODULE); print('  Database:', settings.DATABASES['default']['NAME'])"

echo.
echo [Step 4] Starting Django server in background...
echo.
start /B python manage.py runserver >server.log 2>&1

echo   Waiting for server to start...
timeout /t 3 >nul

echo.
echo [Step 5] Testing login...
echo.
python test_login_simple.py

echo.
echo ================================================================================
echo.
echo If you see "SUCCESS! Login works on port 8000" above, you're all set!
echo.
echo Server is running at: http://127.0.0.1:8000
echo Login endpoint: http://127.0.0.1:8000/api/auth/login/
echo Admin panel: http://127.0.0.1:8000/admin/
echo.
echo Credentials:
echo   Email: root@gmail.com
echo   Password: 1
echo.
echo To stop the server: Press Ctrl+C or close this window
echo Server logs: server.log
echo.
echo ================================================================================
pause



