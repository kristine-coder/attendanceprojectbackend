#!/usr/bin/env python
"""
Start a specific session by ID
Usage: python start_specific_session.py <session_id>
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

from core.models import User, Session
from rest_framework.test import APIRequestFactory
from core.views import start_session
from django.utils import timezone

if len(sys.argv) < 2:
    print("Usage: python start_specific_session.py <session_id>")
    sys.exit(1)

session_id = int(sys.argv[1])

print("=" * 80)
print(f"STARTING SESSION {session_id}")
print("=" * 80)

# Get the session
try:
    session_obj = Session.objects.select_related('timetable', 'timetable__course', 'timetable__course__professor').get(id=session_id)
    print(f"\n[SESSION] ID: {session_obj.id}")
    print(f"  Course: {session_obj.timetable.course.code}")
    print(f"  Schedule: {session_obj.timetable.get_day_of_week_display()} {session_obj.timetable.start_time} - {session_obj.timetable.end_time}")
    print(f"  Scheduled Date: {session_obj.scheduled_date}")
    print(f"  Is Active (before): {session_obj.is_active}")
    print(f"  Is Started (before): {session_obj.is_started}")
    
    professor = session_obj.timetable.course.professor
    print(f"\n[PROFESSOR] {professor.email}")
    
except Session.DoesNotExist:
    print(f"\n[ERROR] Session {session_id} not found!")
    sys.exit(1)

# Create API request
factory = APIRequestFactory()
request = factory.post('/api/start-session/', {
    'timetable_id': session_obj.timetable.id,
    'session_id': session_id
}, format='json')
request.user = professor

print(f"\n[STARTING]...")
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
    
    # Refresh from DB
    session_obj.refresh_from_db()
    print(f"\n[SESSION AFTER]")
    print(f"  Is Active: {session_obj.is_active}")
    print(f"  Is Started: {session_obj.is_started}")
    print(f"  Expires At: {session_obj.expires_at}")
    
    # Validate
    now = timezone.now()
    is_expired = session_obj.expires_at is not None and now > session_obj.expires_at
    should_appear = session_obj.is_active and not is_expired
    
    print(f"\n[VALIDATION]")
    print(f"  Current Time: {now}")
    print(f"  Is Expired: {is_expired}")
    print(f"  Should Appear in API: {should_appear}")
    
    if should_appear:
        print("\n[SUCCESS] Session is now active and should appear in your frontend!")
    else:
        print("\n[WARNING] Session may not appear.")
else:
    print(f"  [ERROR] {response.data}")

print("\n" + "=" * 80)




