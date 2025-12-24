#!/usr/bin/env python
"""
Quick fix script to create or update sessions
Run this with: python manage.py shell < fix_sessions.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import User, Timetable, Session
from django.utils import timezone
from datetime import timedelta
import secrets
import hmac
import hashlib
import uuid

def create_test_session(timetable_id):
    """Create a test session for a timetable"""
    try:
        timetable = Timetable.objects.get(id=timetable_id)
    except Timetable.DoesNotExist:
        print(f"❌ Timetable with ID {timetable_id} not found!")
        return None
    
    # Check for existing active sessions
    existing = Session.objects.filter(timetable=timetable, is_active=True)
    if existing.exists():
        print(f"⚠️  Timetable {timetable_id} already has an active session (ID: {existing.first().id})")
        return existing.first()
    
    # Generate session data
    now = timezone.now()
    expires_at = now + timedelta(hours=2)
    qr_secret = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    temp_qr_code = f"temp_{uuid.uuid4().hex}"
    
    # Create session
    session = Session.objects.create(
        timetable=timetable,
        qr_code=temp_qr_code,
        qr_secret=qr_secret,
        nonce=nonce,
        is_active=True,
        expires_at=expires_at
    )
    
    # Generate HMAC signature
    expires_timestamp = str(int(expires_at.timestamp()))
    data = f"{session.id}:{nonce}:{expires_timestamp}"
    signature = hmac.new(
        qr_secret.encode('utf-8'),
        data.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    # Update QR code
    qr_code = f"{session.id}:{nonce}:{expires_timestamp}:{signature}"
    session.qr_code = qr_code
    session.save(update_fields=['qr_code'])
    
    print(f"✅ Created session {session.id} for {timetable.course.code}")
    print(f"   Expires at: {expires_at}")
    
    return session

print("=" * 80)
print("SESSION FIX SCRIPT")
print("=" * 80)

# List all timetables
timetables = Timetable.objects.all().select_related('course', 'course__professor')
print(f"\n📅 Available Timetables:")
for tt in timetables:
    active_sessions = Session.objects.filter(timetable=tt, is_active=True, expires_at__gt=timezone.now())
    print(f"  {tt.id}. {tt.course.code} - {tt.get_day_of_week_display()} {tt.start_time}")
    print(f"      Professor: {tt.course.professor.email}")
    print(f"      Active sessions: {active_sessions.count()}")

print("\n" + "=" * 80)
print("ACTIONS:")
print("=" * 80)

# Option 1: Fix expired sessions by extending their time
expired_sessions = Session.objects.filter(is_active=True, expires_at__lt=timezone.now())
if expired_sessions.count() > 0:
    print(f"\n1️⃣ Extending {expired_sessions.count()} expired session(s):")
    for sess in expired_sessions:
        old_expires = sess.expires_at
        sess.expires_at = timezone.now() + timedelta(hours=2)
        sess.save(update_fields=['expires_at'])
        print(f"   ✅ Session {sess.id}: Extended from {old_expires} to {sess.expires_at}")

# Option 2: Activate inactive sessions if they haven't expired
inactive_sessions = Session.objects.filter(is_active=False, expires_at__gt=timezone.now())
if inactive_sessions.count() > 0:
    print(f"\n2️⃣ Activating {inactive_sessions.count()} inactive session(s):")
    for sess in inactive_sessions:
        sess.is_active = True
        sess.save(update_fields=['is_active'])
        print(f"   ✅ Session {sess.id}: Activated")

# Option 3: Create sessions for timetables without active ones
print("\n3️⃣ Creating sessions for timetables without active sessions:")
for tt in timetables:
    active_count = Session.objects.filter(
        timetable=tt,
        is_active=True,
        expires_at__gt=timezone.now()
    ).count()
    
    if active_count == 0:
        create_test_session(tt.id)

print("\n" + "=" * 80)
print("✅ DONE! Run the diagnostic script again to verify:")
print("   python manage.py shell < diagnose_sessions.py")
print("=" * 80)

