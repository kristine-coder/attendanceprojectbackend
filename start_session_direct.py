#!/usr/bin/env python
"""
Direct script to start session 411 for testing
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

from core.models import User, Timetable, Session
from rest_framework.test import APIRequestFactory
from core.views import start_session
from django.utils import timezone

print("=" * 80)
print("STARTING SESSION 411")
print("=" * 80)

# Get the professor
try:
    professor = User.objects.get(email='random@gmail.com')
    print(f"\n[PROFESSOR] {professor.email} (ID: {professor.id})")
except User.DoesNotExist:
    print("\n[ERROR] Professor 'random@gmail.com' not found!")
    sys.exit(1)

# Get the timetable
try:
    timetable = Timetable.objects.get(id=20)
    print(f"\n[TIMETABLE] ID: {timetable.id}")
    print(f"  Course: {timetable.course.code}")
    print(f"  Schedule: {timetable.get_day_of_week_display()} {timetable.start_time} - {timetable.end_time}")
except Timetable.DoesNotExist:
    print("\n[ERROR] Timetable 20 not found!")
    sys.exit(1)

# Get the session before starting
try:
    session_before = Session.objects.get(id=411)
    print(f"\n[SESSION BEFORE] ID: {session_before.id}")
    print(f"  Scheduled Date: {session_before.scheduled_date}")
    print(f"  Is Active: {session_before.is_active}")
    print(f"  Is Started: {session_before.is_started}")
    print(f"  Expires At: {session_before.expires_at if session_before.expires_at else 'NOT SET'}")
except Session.DoesNotExist:
    print("\n[ERROR] Session 411 not found!")
    sys.exit(1)

# Create API request
factory = APIRequestFactory()
request = factory.post('/api/start-session/', {
    'timetable_id': 20,
    'session_id': 411
}, format='json')
request.user = professor

print(f"\n[STARTING SESSION]...")
print(f"  Current Time: {timezone.now()}")

# Call the view
response = start_session(request)

print(f"\n[RESPONSE] Status: {response.status_code}")
if response.status_code == 201:
    print("  [SUCCESS] Session started!")
    data = response.data
    print(f"  Session ID: {data.get('id')}")
    print(f"  Is Active: {data.get('is_active')}")
    print(f"  Expires At: {data.get('expires_at')}")
    print(f"  QR Code (first 50 chars): {data.get('qr_code', '')[:50]}...")
else:
    print(f"  [ERROR] {response.data}")

# Get the session after starting
try:
    session_after = Session.objects.get(id=411)
    print(f"\n[SESSION AFTER] ID: {session_after.id}")
    print(f"  Scheduled Date: {session_after.scheduled_date}")
    print(f"  Is Active: {session_after.is_active}")
    print(f"  Is Started: {session_after.is_started}")
    print(f"  Expires At: {session_after.expires_at}")
    
    # Check if it will appear in API
    now = timezone.now()
    is_expired = session_after.expires_at is not None and now > session_after.expires_at
    should_appear = session_after.is_active and not is_expired
    
    print(f"\n[VALIDATION]")
    print(f"  Current Time: {now}")
    print(f"  Is Expired: {is_expired}")
    print(f"  Should Appear in API: {should_appear}")
    
    if should_appear:
        print("\n[SUCCESS] Session is now active and should appear in your frontend!")
    else:
        print("\n[WARNING] Session may not appear. Check the issues above.")
        
except Session.DoesNotExist:
    print("\n[ERROR] Session 411 not found after starting!")

print("\n" + "=" * 80)




