#!/usr/bin/env python
"""
Test the /api/scheduled-sessions/ endpoint to verify CALC303 is returned correctly.
"""

import os
import sys
import django
import json

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import Course, Session, User
from core.serializers import SessionSerializer
from datetime import date

def test_api_response():
    """Simulate the API response for scheduled-sessions endpoint"""
    
    print("=" * 80)
    print("  TESTING /api/scheduled-sessions/ ENDPOINT")
    print("=" * 80)
    
    # Get the professor
    professor = User.objects.filter(is_professor=True).first()
    if not professor:
        print("❌ No professor found!")
        return
    
    print(f"\n✅ Testing as professor: {professor.get_full_name()} ({professor.email})")
    
    # Simulate the query that happens in the API view (views.py line 1342-1343)
    # This is exactly what the scheduled_sessions view does for professors
    queryset = Session.objects.filter(
        timetable__course__professor=professor
    ).select_related('timetable', 'timetable__course').order_by('scheduled_date', 'timetable__start_time')
    
    print(f"\n📊 Total sessions for this professor: {queryset.count()}")
    
    # Filter for CALC303 specifically
    calc303_sessions = queryset.filter(timetable__course__code='CALC303')
    print(f"📊 CALC303 sessions: {calc303_sessions.count()}")
    
    if calc303_sessions.count() == 0:
        print("\n❌ No CALC303 sessions found in API response!")
        return
    
    # Serialize the data (exactly as the API does)
    serializer = SessionSerializer(calc303_sessions, many=True)
    
    # Create the response structure (matching the API)
    response_data = {
        'count': calc303_sessions.count(),
        'sessions': serializer.data
    }
    
    print("\n" + "=" * 80)
    print("  API RESPONSE (First 3 CALC303 sessions)")
    print("=" * 80)
    
    # Show first 3 sessions in the response format
    for i, session_data in enumerate(response_data['sessions'][:3], 1):
        print(f"\nSession {i}:")
        print(json.dumps(session_data, indent=2, default=str))
    
    # Verify the response format matches frontend expectations
    print("\n" + "=" * 80)
    print("  FORMAT VERIFICATION")
    print("=" * 80)
    
    sample = response_data['sessions'][0]
    checks = []
    
    # Check required fields
    checks.append(("✅" if 'id' in sample else "❌", "id field present"))
    checks.append(("✅" if 'timetable' in sample else "❌", "timetable field present"))
    checks.append(("✅" if 'scheduled_date' in sample else "❌", "scheduled_date field present"))
    checks.append(("✅" if 'qr_code' in sample else "❌", "qr_code field present"))
    checks.append(("✅" if 'is_active' in sample else "❌", "is_active field present"))
    checks.append(("✅" if 'is_started' in sample else "❌", "is_started field present"))
    checks.append(("✅" if 'expires_at' in sample else "❌", "expires_at field present"))
    checks.append(("✅" if 'started_at' in sample else "❌", "started_at field present"))
    checks.append(("✅" if 'timetable_info' in sample else "❌", "timetable_info field present"))
    checks.append(("✅" if 'course_info' in sample else "❌", "course_info field present"))
    checks.append(("✅" if 'attendance_count' in sample else "❌", "attendance_count field present"))
    
    # Check nested fields
    if 'timetable_info' in sample:
        ti = sample['timetable_info']
        checks.append(("✅" if 'id' in ti else "❌", "timetable_info.id present"))
        checks.append(("✅" if 'day_of_week' in ti else "❌", "timetable_info.day_of_week present"))
        checks.append(("✅" if 'day_of_week_display' in ti else "❌", "timetable_info.day_of_week_display present"))
        checks.append(("✅" if 'start_time' in ti else "❌", "timetable_info.start_time present"))
        checks.append(("✅" if 'end_time' in ti else "❌", "timetable_info.end_time present"))
        checks.append(("✅" if 'room' in ti else "❌", "timetable_info.room present"))
    
    if 'course_info' in sample:
        ci = sample['course_info']
        checks.append(("✅" if 'id' in ci else "❌", "course_info.id present"))
        checks.append(("✅" if 'name' in ci else "❌", "course_info.name present"))
        checks.append(("✅" if 'code' in ci else "❌", "course_info.code present"))
        checks.append(("✅" if ci.get('code') == 'CALC303' else "❌", "course_info.code is CALC303"))
    
    # Check date format
    scheduled_date = sample.get('scheduled_date', '')
    if isinstance(scheduled_date, str) and len(scheduled_date) == 10:
        checks.append(("✅", f"scheduled_date format is YYYY-MM-DD: {scheduled_date}"))
    else:
        checks.append(("❌", f"scheduled_date format incorrect: {scheduled_date}"))
    
    print()
    for status, check in checks:
        print(f"{status} {check}")
    
    # Check specific week (Dec 22-28, 2025)
    print("\n" + "=" * 80)
    print("  SESSIONS IN TARGET WEEK (Dec 22-28, 2025)")
    print("=" * 80)
    
    target_start = date(2025, 12, 22)
    target_end = date(2025, 12, 28)
    
    week_sessions = [s for s in response_data['sessions'] 
                     if s.get('scheduled_date') and 
                     target_start <= date.fromisoformat(s['scheduled_date']) <= target_end]
    
    print(f"\n📅 Found {len(week_sessions)} CALC303 session(s) in this week:")
    for session in week_sessions:
        print(f"\n   Session ID: {session['id']}")
        print(f"   Date: {session['scheduled_date']}")
        print(f"   Day: {session['timetable_info']['day_of_week_display']}")
        print(f"   Time: {session['timetable_info']['start_time']} - {session['timetable_info']['end_time']}")
        print(f"   Room: {session['timetable_info']['room']}")
        print(f"   Course: {session['course_info']['code']} - {session['course_info']['name']}")
    
    # Final summary
    print("\n" + "=" * 80)
    print("  SUMMARY")
    print("=" * 80)
    
    all_passed = all(check[0] == "✅" for check in checks)
    
    if all_passed and len(week_sessions) > 0:
        print("\n✅ ALL CHECKS PASSED!")
        print("   CALC303 sessions are properly formatted and ready for frontend.")
        print("   The issue was that CALC303 didn't exist - now it does!")
    elif all_passed:
        print("\n✅ Response format is correct!")
        print("   Note: No sessions in Dec 22-28 week")
        print("   Sessions exist in other weeks (Sep 2025 - Mar 2026)")
    else:
        print("\n⚠️  Some checks failed - review above")
    
    print("\n" + "=" * 80 + "\n")

if __name__ == "__main__":
    test_api_response()




