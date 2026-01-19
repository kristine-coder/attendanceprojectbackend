@echo off
echo ================================================================================
echo Starting CORRECT Django Server
echo ================================================================================
echo.
echo Project: Attendance System
echo Location: %CD%
echo Settings: attendance_system.settings
echo Database: MySQL (attendance_db)
echo.
echo ================================================================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Show which Python is being used
echo Using Python: 
python --version
echo.

REM Show Django version and settings
echo Django Configuration:
python -c "import django; print('Django version:', django.get_version())"
python -c "import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings'); import django; django.setup(); from django.conf import settings; print('Settings module:', settings.SETTINGS_MODULE); print('Database:', settings.DATABASES['default']['NAME'])"
echo.

echo ================================================================================
echo Starting server on http://127.0.0.1:8000
echo.
echo Login endpoint: http://127.0.0.1:8000/api/auth/login/
echo Admin panel: http://127.0.0.1:8000/admin/
echo.
echo Credentials:
echo   Email: root@gmail.com
echo   Password: 1
echo.
echo Press Ctrl+C to stop the server
echo ================================================================================
echo.

REM Start Django server
python manage.py runserver



