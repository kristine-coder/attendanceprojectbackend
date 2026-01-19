#!/usr/bin/env python
"""
Find today's session for timetable 20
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

from core.models import Session, Timetable
from django.utils import timezone

now = timezone.now()
today = now.date()

print("=" * 80)
print("FIND TODAY'S SESSION")
print("=" * 80)
print(f"\nCurrent Time: {now}")
print(f"Today's Date: {today}")
print(f"Day of Week: {now.strftime('%A')}")

# Get timetable 20
try:
    timetable = Timetable.objects.get(id=20)
    print(f"\n[TIMETABLE] ID: {timetable.id}")
    print(f"  Course: {timetable.course.code}")
    print(f"  Schedule: {timetable.get_day_of_week_display()} {timetable.start_time} - {timetable.end_time}")
except Timetable.DoesNotExist:
    print("\n[ERROR] Timetable 20 not found!")
    sys.exit(1)

# Find session for today
todays_session = Session.objects.filter(
    timetable=timetable,
    scheduled_date=today
).first()

if todays_session:
    print(f"\n[TODAY'S SESSION] Found!")
    print(f"  Session ID: {todays_session.id}")
    print(f"  Scheduled Date: {todays_session.scheduled_date}")
    print(f"  Is Active: {todays_session.is_active}")
    print(f"  Is Started: {todays_session.is_started}")
    print(f"  Expires At: {todays_session.expires_at if todays_session.expires_at else 'NOT SET'}")
    
    print(f"\n[ACTION] To start this session, run:")
    print(f"  python start_specific_session.py {todays_session.id}")
else:
    print(f"\n[NOT FOUND] No session scheduled for today ({today})")
    print(f"\nSearching for sessions near today...")
    
    # Find sessions within a week
    from datetime import timedelta
    week_ago = today - timedelta(days=7)
    week_ahead = today + timedelta(days=7)
    
    nearby = Session.objects.filter(
        timetable=timetable,
        scheduled_date__gte=week_ago,
        scheduled_date__lte=week_ahead
    ).order_by('scheduled_date')
    
    print(f"\n[NEARBY SESSIONS] Within 1 week:")
    for session in nearby:
        print(f"  Session {session.id}: {session.scheduled_date} (is_active: {session.is_active})")

print("\n" + "=" * 80)




