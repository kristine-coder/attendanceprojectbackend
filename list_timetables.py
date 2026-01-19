#!/usr/bin/env python
"""
List all timetables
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

from core.models import Timetable, Session
from django.utils import timezone

now = timezone.now()
today = now.date()

print("=" * 80)
print("ALL TIMETABLES")
print("=" * 80)
print(f"\nCurrent Time: {now}")
print(f"Today: {today} ({now.strftime('%A')})")

timetables = Timetable.objects.all().select_related('course', 'course__professor')

print(f"\n[TIMETABLES] Found: {timetables.count()}")

for tt in timetables:
    print(f"\n  Timetable ID: {tt.id}")
    print(f"    Course: {tt.course.code} - {tt.course.name}")
    print(f"    Professor: {tt.course.professor.email}")
    print(f"    Schedule: {tt.get_day_of_week_display()} {tt.start_time} - {tt.end_time}")
    print(f"    Room: {tt.room or 'N/A'}")
    
    # Check for today's session
    todays_session = Session.objects.filter(
        timetable=tt,
        scheduled_date=today
    ).first()
    
    if todays_session:
        print(f"    [TODAY'S SESSION] ID: {todays_session.id}, Active: {todays_session.is_active}")
    
    # Count sessions
    total_sessions = tt.sessions.count()
    active_sessions = tt.sessions.filter(is_active=True).count()
    print(f"    Sessions: {total_sessions} total, {active_sessions} active")

print("\n" + "=" * 80)




