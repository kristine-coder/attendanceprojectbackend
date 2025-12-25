#!/usr/bin/env python
"""
Diagnostic script to check why sessions aren't appearing in frontend
Run this with: python diagnose_sessions.py
"""

import os
import sys
import django

# Fix Windows encoding issues
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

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
print(f"\n[PROFESSORS] FOUND: {professors.count()}")
for prof in professors:
    print(f"  - {prof.email} (ID: {prof.id})")

# Check timetables
print(f"\n[TIMETABLES]:")
timetables = Timetable.objects.all().select_related('course', 'course__professor')
for tt in timetables:
    print(f"\n  Timetable ID {tt.id}:")
    print(f"    Course: {tt.course.code} - {tt.course.name}")
    print(f"    Professor: {tt.course.professor.email}")
    print(f"    Schedule: {tt.get_day_of_week_display()} {tt.start_time} - {tt.end_time}")
    print(f"    Room: {tt.room or 'N/A'}")

# Check all sessions
print(f"\n[SESSIONS]:")
sessions = Session.objects.all().select_related('timetable', 'timetable__course')
now = timezone.now()

if sessions.count() == 0:
    print("  [WARNING] NO SESSIONS FOUND IN DATABASE!")
else:
    for sess in sessions:
        is_expired = sess.expires_at is not None and now > sess.expires_at
        time_diff = (sess.expires_at - now) if sess.expires_at else None
        
        print(f"\n  Session ID {sess.id}:")
        print(f"    Timetable: {sess.timetable.id} ({sess.timetable.course.code})")
        print(f"    Scheduled Date: {sess.scheduled_date}")
        print(f"    Is Active (DB): {sess.is_active}")
        print(f"    Is Started: {sess.is_started}")
        print(f"    Started At: {sess.started_at}")
        print(f"    Expires At: {sess.expires_at if sess.expires_at else 'NOT SET'}")
        print(f"    Current Time: {now}")
        print(f"    Is Expired: {is_expired}")
        if time_diff and not is_expired:
            print(f"    Time Remaining: {time_diff}")
        qr_display = sess.qr_code[:50] if sess.qr_code else 'NOT SET'
        print(f"    QR Code (first 50 chars): {qr_display}...")
        
        # Check if it should appear in API
        should_appear = sess.is_active and not is_expired
        print(f"    [CHECK] SHOULD APPEAR IN API: {should_appear}")
        
        if not sess.is_active:
            print(f"    [X] Issue: is_active is False")
        if is_expired:
            print(f"    [X] Issue: Session has expired")

# Check which professor owns which timetables with sessions
print(f"\n[MAPPING] PROFESSOR -> TIMETABLES -> SESSIONS:")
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
                print(f"        [OK] Session {sess.id} - Expires at {sess.expires_at}")

print("\n" + "=" * 80)
print("RECOMMENDATIONS:")
print("=" * 80)

# Recommendations
if sessions.count() == 0:
    print("\n[ERROR] No sessions found. You need to:")
    print("   1. Go to Django Admin -> Sessions -> Add session")
    print("   2. Select a timetable")
    print("   3. Make sure 'Is active' is checked")
    print("   4. Set expires_at to a future time (or leave empty for auto-generate)")

expired_sessions = Session.objects.filter(expires_at__lt=now, expires_at__isnull=False)
if expired_sessions.count() > 0:
    print(f"\n[EXPIRED] {expired_sessions.count()} session(s) have expired:")
    for sess in expired_sessions:
        print(f"   - Session {sess.id} expired {now - sess.expires_at} ago")
    print("   Fix: Create new sessions with future expiration times")

# Check for sessions with no expires_at set
no_expiry_sessions = Session.objects.filter(expires_at__isnull=True)
if no_expiry_sessions.count() > 0:
    print(f"\n[NO EXPIRY] {no_expiry_sessions.count()} session(s) have no expires_at set:")
    for sess in no_expiry_sessions:
        print(f"   - Session {sess.id} (scheduled_date: {sess.scheduled_date}, is_active: {sess.is_active})")
    print("   Note: These are likely scheduled sessions that haven't been started yet.")
    print("   To start a session, use: POST /api/start-session/ with session_id")

inactive_sessions = Session.objects.filter(is_active=False)
if inactive_sessions.count() > 0:
    print(f"\n[INACTIVE] {inactive_sessions.count()} session(s) are marked as inactive:")
    for sess in inactive_sessions[:10]:  # Limit to first 10
        print(f"   - Session {sess.id} (scheduled_date: {sess.scheduled_date}, is_started: {sess.is_started})")
    if inactive_sessions.count() > 10:
        print(f"   ... and {inactive_sessions.count() - 10} more")
    print("   Note: Sessions need to be STARTED by the professor to become active.")
    print("   Use: POST /api/start-session/ with timetable_id and optionally session_id")

active_valid_sessions = Session.objects.filter(is_active=True, expires_at__gt=now)
active_no_expiry = Session.objects.filter(is_active=True, expires_at__isnull=True)
total_active = active_valid_sessions.count() + active_no_expiry.count()

if total_active > 0:
    print(f"\n[ACTIVE] {total_active} session(s) are currently active!")
    print("   These SHOULD appear in your frontend.")
    print("   If they don't, check:")
    print("   1. Are you logged in as the correct professor?")
    print("   2. Is the JWT token valid?")
    print("   3. Check browser console for API errors")

print("\n" + "=" * 80)

