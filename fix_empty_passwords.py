#!/usr/bin/env python
"""
Fix users with empty passwords by setting a default password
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

from core.models import User

print("=" * 80)
print("FIXING USERS WITH EMPTY PASSWORDS")
print("=" * 80)

# Default password for fixed users
DEFAULT_PASSWORD = "Password123!"

# Find users with empty passwords
users_to_fix = []
for user in User.objects.all():
    if user.password == '' or not user.has_usable_password():
        users_to_fix.append(user)

print(f"\nFound {len(users_to_fix)} users with empty/unusable passwords:")

for user in users_to_fix:
    print(f"\n  Fixing: {user.email}")
    print(f"    - Name: {user.first_name} {user.last_name}")
    print(f"    - Is Student: {user.is_student}")
    print(f"    - Is Professor: {user.is_professor}")
    
    # Set the password properly using set_password (which hashes it)
    user.set_password(DEFAULT_PASSWORD)
    user.save()
    
    # Verify it was saved correctly
    user.refresh_from_db()
    if user.password.startswith('pbkdf2_sha256$'):
        print(f"    - Password set successfully! Hash: {user.password[:40]}...")
    else:
        print(f"    - ERROR: Password not hashed properly!")

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"\nFixed {len(users_to_fix)} users")
print(f"\nAll fixed users can now log in with password: {DEFAULT_PASSWORD}")
print("\nIMPORTANT: Tell your users to change their password after first login!")
print("=" * 80)


