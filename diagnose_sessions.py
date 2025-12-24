#!/usr/bin/env python
"""
Diagnostic script to check why sessions aren't appearing in frontend
Run this with: python manage.py shell < diagnose_sessions.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import User, Timetable, Session, Course
from django.utils import timezone
from datetime import timedelta

print("=" * 80)
print("SESSION DIAGNOSTIC REPORT")
print("=" * 80)

# Get all professors
professors = User.objects.filter(is_professor=True)
print(f"\n📋 PROFESSORS FOUND: {professors.count()}")
for prof in professors:
    print(f"  - {prof.email} (ID: {prof.id})")

# Check timetables
print(f"\n📅 TIMETABLES:")
timetables = Timetable.objects.all().select_related('course', 'course__professor')
for tt in timetables:
    print(f"\n  Timetable ID {tt.id}:")
    print(f"    Course: {tt.course.code} - {tt.course.name}")
    print(f"    Professor: {tt.course.professor.email}")
    print(f"    Schedule: {tt.get_day_of_week_display()} {tt.start_time} - {tt.end_time}")
    print(f"    Room: {tt.room or 'N/A'}")

# Check all sessions
print(f"\n🎫 SESSIONS:")
sessions = Session.objects.all().select_related('timetable', 'timetable__course')
now = timezone.now()

if sessions.count() == 0:
    print("  ⚠️  NO SESSIONS FOUND IN DATABASE!")
else:
    for sess in sessions:
        is_expired = now > sess.expires_at
        time_diff = sess.expires_at - now
        
        print(f"\n  Session ID {sess.id}:")
        print(f"    Timetable: {sess.timetable.id} ({sess.timetable.course.code})")
        print(f"    Is Active (DB): {sess.is_active}")
        print(f"    Started At: {sess.started_at}")
        print(f"    Expires At: {sess.expires_at}")
        print(f"    Current Time: {now}")
        print(f"    Is Expired: {is_expired}")
        if not is_expired:
            print(f"    Time Remaining: {time_diff}")
        print(f"    QR Code (first 50 chars): {sess.qr_code[:50]}...")
        
        # Check if it should appear in API
        should_appear = sess.is_active and not is_expired
        print(f"    🔍 SHOULD APPEAR IN API: {should_appear}")
        
        if not sess.is_active:
            print(f"    ❌ Issue: is_active is False")
        if is_expired:
            print(f"    ❌ Issue: Session has expired")

# Check which professor owns which timetables with sessions
print(f"\n👨‍🏫 PROFESSOR → TIMETABLES → SESSIONS MAPPING:")
for prof in professors:
    prof_timetables = Timetable.objects.filter(course__professor=prof)
    print(f"\n  Professor: {prof.email}")
    print(f"  Timetables: {prof_timetables.count()}")
    
    for tt in prof_timetables:
        active_sessions = tt.sessions.filter(is_active=True, expires_at__gt=now)
        all_sessions = tt.sessions.all()
        
        print(f"    - {tt.course.code} ({tt.get_day_of_week_display()} {tt.start_time})")
        print(f"      Total Sessions: {all_sessions.count()}")
        print(f"      Active & Not Expired: {active_sessions.count()}")
        
        if active_sessions.count() > 0:
            for sess in active_sessions:
                print(f"        ✅ Session {sess.id} - Expires at {sess.expires_at}")

print("\n" + "=" * 80)
print("RECOMMENDATIONS:")
print("=" * 80)

# Recommendations
if sessions.count() == 0:
    print("\n❌ No sessions found. You need to:")
    print("   1. Go to Django Admin → Sessions → Add session")
    print("   2. Select a timetable")
    print("   3. Make sure 'Is active' is checked")
    print("   4. Set expires_at to a future time (or leave empty for auto-generate)")

expired_sessions = Session.objects.filter(expires_at__lt=now)
if expired_sessions.count() > 0:
    print(f"\n⏰ {expired_sessions.count()} session(s) have expired:")
    for sess in expired_sessions:
        print(f"   - Session {sess.id} expired {now - sess.expires_at} ago")
    print("   Fix: Create new sessions with future expiration times")

inactive_sessions = Session.objects.filter(is_active=False)
if inactive_sessions.count() > 0:
    print(f"\n🔴 {inactive_sessions.count()} session(s) are marked as inactive:")
    for sess in inactive_sessions:
        print(f"   - Session {sess.id}")
    print("   Fix: Edit these sessions and check the 'Is active' checkbox")

active_valid_sessions = Session.objects.filter(is_active=True, expires_at__gt=now)
if active_valid_sessions.count() > 0:
    print(f"\n✅ {active_valid_sessions.count()} session(s) are active and valid!")
    print("   These SHOULD appear in your frontend.")
    print("   If they don't, check:")
    print("   1. Are you logged in as the correct professor?")
    print("   2. Is the JWT token valid?")
    print("   3. Check browser console for API errors")

print("\n" + "=" * 80)

