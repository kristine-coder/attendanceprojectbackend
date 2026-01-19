#!/usr/bin/env python
"""
Check all active sessions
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

from core.models import Session
from django.utils import timezone

now = timezone.now()

print("=" * 80)
print("ACTIVE SESSIONS CHECK")
print("=" * 80)
print(f"\nCurrent Time: {now}")

# Get all active sessions
active_sessions = Session.objects.filter(is_active=True).select_related('timetable', 'timetable__course')

print(f"\n[ACTIVE SESSIONS] Found: {active_sessions.count()}")

if active_sessions.count() == 0:
    print("  No active sessions found.")
else:
    for session in active_sessions:
        is_expired = session.expires_at is not None and now > session.expires_at
        print(f"\n  Session ID: {session.id}")
        print(f"    Course: {session.timetable.course.code}")
        print(f"    Schedule: {session.timetable.get_day_of_week_display()} {session.timetable.start_time}-{session.timetable.end_time}")
        print(f"    Scheduled Date: {session.scheduled_date}")
        print(f"    Is Started: {session.is_started}")
        print(f"    Expires At: {session.expires_at}")
        print(f"    Is Expired: {is_expired}")
        print(f"    Should Appear: {not is_expired}")

# Get recent sessions (last 10)
print(f"\n[RECENT SESSIONS] Last 10:")
recent = Session.objects.all().order_by('-started_at')[:10]
for session in recent:
    is_expired = session.expires_at is not None and now > session.expires_at
    print(f"\n  Session ID: {session.id}")
    print(f"    Course: {session.timetable.course.code}")
    print(f"    Is Active: {session.is_active}")
    print(f"    Is Started: {session.is_started}")
    print(f"    Scheduled Date: {session.scheduled_date}")
    print(f"    Expires At: {session.expires_at if session.expires_at else 'NOT SET'}")

print("\n" + "=" * 80)




