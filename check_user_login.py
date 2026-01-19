#!/usr/bin/env python
"""
Check if a user exists and can authenticate
"""

import os
import sys
import django

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from django.contrib.auth import authenticate
from core.models import User

email = "root@gmail.com"
password = "1"

print("=" * 80)
print("USER LOGIN DIAGNOSTIC")
print("=" * 80)

# Check if user exists
print(f"\n[1] Checking if user '{email}' exists...")
try:
    user = User.objects.get(email=email)
    print(f"  ✓ User found!")
    print(f"    - Email: {user.email}")
    print(f"    - Full Name: {user.get_full_name()}")
    print(f"    - Is Active: {user.is_active}")
    print(f"    - Is Staff: {user.is_staff}")
    print(f"    - Is Superuser: {user.is_superuser}")
    print(f"    - Is Student: {user.is_student}")
    print(f"    - Is Professor: {user.is_professor}")
except User.DoesNotExist:
    print(f"  ✗ User '{email}' does NOT exist in database!")
    print(f"\n[SOLUTION] You need to create this user first.")
    print(f"\nOptions:")
    print(f"  1. Create superuser: python manage.py createsuperuser")
    print(f"  2. Create via Django shell or admin panel")
    sys.exit(1)

# Check authentication
print(f"\n[2] Testing authentication with password '{password}'...")
auth_user = authenticate(email=email, password=password)

if auth_user is not None:
    print(f"  ✓ Authentication SUCCESSFUL!")
    print(f"    You can log in with these credentials.")
else:
    print(f"  ✗ Authentication FAILED!")
    print(f"    The password is incorrect.")
    print(f"\n[SOLUTION] Reset the password:")
    print(f"  Option 1: Use Django admin to change password")
    print(f"  Option 2: Run this in Django shell:")
    print(f"    from core.models import User")
    print(f"    user = User.objects.get(email='{email}')")
    print(f"    user.set_password('1')")
    print(f"    user.save()")

# Check database connection
print(f"\n[3] Database Connection Info:")
from django.conf import settings
db_config = settings.DATABASES['default']
print(f"  - Engine: {db_config['ENGINE']}")
print(f"  - Database: {db_config['NAME']}")
print(f"  - Host: {db_config['HOST']}")
print(f"  - Port: {db_config['PORT']}")
print(f"  - User: {db_config['USER']}")

print(f"\n[4] Total users in database: {User.objects.count()}")
if User.objects.count() > 0:
    print(f"\n  All users:")
    for u in User.objects.all()[:10]:
        print(f"    - {u.email} (Active: {u.is_active}, Staff: {u.is_staff})")

print("\n" + "=" * 80)



