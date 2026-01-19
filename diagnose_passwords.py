#!/usr/bin/env python
"""
Diagnose password issues for users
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
print("PASSWORD DIAGNOSIS FOR ALL USERS")
print("=" * 80)

users = User.objects.all()

for user in users:
    print(f"\nUser: {user.email}")
    print(f"  - Is Active: {user.is_active}")
    print(f"  - Is Student: {user.is_student}")
    print(f"  - Is Professor: {user.is_professor}")
    
    # Check password hash
    pwd_hash = user.password
    if pwd_hash.startswith('pbkdf2_sha256$'):
        print(f"  - Password: PROPERLY HASHED (pbkdf2_sha256)")
    elif pwd_hash.startswith('bcrypt$') or pwd_hash.startswith('argon2'):
        print(f"  - Password: PROPERLY HASHED ({pwd_hash.split('$')[0]})")
    elif pwd_hash == '':
        print(f"  - Password: EMPTY (no password set!)")
    elif not '$' in pwd_hash:
        print(f"  - Password: PLAINTEXT! Value: '{pwd_hash}'")
        print(f"    ** THIS IS THE PROBLEM - Password was not hashed! **")
    else:
        print(f"  - Password: Unknown format - {pwd_hash[:50]}...")
    
    # Check if password has unusable password marker
    if not user.has_usable_password():
        print(f"  - WARNING: User has unusable password!")

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

# Count issues
plaintext_count = 0
empty_count = 0
unusable_count = 0

for user in users:
    if user.password == '':
        empty_count += 1
    elif not '$' in user.password:
        plaintext_count += 1
    if not user.has_usable_password():
        unusable_count += 1

print(f"\nTotal users: {users.count()}")
print(f"Users with plaintext passwords: {plaintext_count}")
print(f"Users with empty passwords: {empty_count}")
print(f"Users with unusable passwords: {unusable_count}")

if plaintext_count > 0 or empty_count > 0:
    print("\n** FIX: Run fix_passwords.py to reset all problematic passwords **")


