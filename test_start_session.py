#!/usr/bin/env python
"""
Test script to start a session for timetable 20 (CALC101 - Thursday 22:00-00:00)
This will test the midnight-spanning class fix.
"""

import os
import sys
import django
import requests
import json

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import User, Timetable, Session
from django.utils import timezone

print("=" * 80)
print("SESSION START TEST")
print("=" * 80)

# Get the timetable
try:
    timetable = Timetable.objects.get(id=20)
    print(f"\n[TIMETABLE] ID: {timetable.id}")
    print(f"  Course: {timetable.course.code} - {timetable.course.name}")
    print(f"  Schedule: {timetable.get_day_of_week_display()} {timetable.start_time} - {timetable.end_time}")
    print(f"  Professor: {timetable.course.professor.email}")
except Timetable.DoesNotExist:
    print("\n[ERROR] Timetable 20 not found!")
    sys.exit(1)

# Get session 411 (scheduled for today)
try:
    session = Session.objects.get(id=411)
    print(f"\n[SESSION] ID: {session.id}")
    print(f"  Scheduled Date: {session.scheduled_date}")
    print(f"  Is Active: {session.is_active}")
    print(f"  Is Started: {session.is_started}")
    print(f"  Expires At: {session.expires_at if session.expires_at else 'NOT SET'}")
except Session.DoesNotExist:
    print("\n[ERROR] Session 411 not found!")
    sys.exit(1)

# Calculate what the expires_at should be after starting
now = timezone.now()
print(f"\n[TIME CHECK]")
print(f"  Current Time: {now}")
print(f"  Class Start: {timetable.start_time}")
print(f"  Class End: {timetable.end_time}")

# Check if end_time <= start_time (spans midnight)
spans_midnight = timetable.end_time <= timetable.start_time
print(f"  Spans Midnight: {spans_midnight}")

if spans_midnight:
    print(f"  [INFO] This class spans midnight. End time should be interpreted as next day.")

# Test starting the session programmatically
from datetime import datetime, timedelta

session_date = session.scheduled_date if session.scheduled_date else now.date()
scheduled_end_datetime = datetime.combine(session_date, timetable.end_time)
scheduled_end_datetime = timezone.make_aware(scheduled_end_datetime) if timezone.is_naive(scheduled_end_datetime) else scheduled_end_datetime

if spans_midnight:
    scheduled_end_datetime += timedelta(days=1)

print(f"  Expected Expires At: {scheduled_end_datetime}")

two_hours_from_now = now + timedelta(hours=2)
expected_expires_at = max(scheduled_end_datetime, two_hours_from_now)
print(f"  Two Hours From Now: {two_hours_from_now}")
print(f"  Final Expected Expires At: {expected_expires_at}")

# Instructions
print("\n" + "=" * 80)
print("TO START THIS SESSION:")
print("=" * 80)
print("\n1. Via API (requires JWT token):")
print(f"""
   POST /api/start-session/
   {{
       "timetable_id": {timetable.id},
       "session_id": {session.id}
   }}
""")

print("\n2. Via Django Shell:")
print("""
   from core.views import start_session
   from rest_framework.test import APIRequestFactory
   from core.models import User
   
   factory = APIRequestFactory()
   professor = User.objects.get(email='random@gmail.com')
   
   request = factory.post('/api/start-session/', {
       'timetable_id': 20,
       'session_id': 411
   }, format='json')
   request.user = professor
   
   response = start_session(request)
   print(response.data)
""")

print("\n3. Or run this command to start it directly:")
print("   python start_session_direct.py")

print("\n" + "=" * 80)




