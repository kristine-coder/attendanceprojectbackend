#!/usr/bin/env python
"""
Comprehensive diagnostic script for CALC303 session display issue.
Checks database, API response format, and filters.
"""

import os
import sys
import django
import json
from datetime import date, datetime

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import Course, Timetable, Session, User, Enrollment
from core.serializers import SessionSerializer
from django.utils import timezone

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def check_course():
    """Check if CALC303 course exists"""
    print_section("1. CHECKING CALC303 COURSE")
    
    calc303 = Course.objects.filter(code__icontains='CALC303').first()
    
    if not calc303:
        print("❌ CALC303 course NOT FOUND in database!")
        print("\nAvailable courses:")
        for course in Course.objects.all():
            print(f"  - {course.code}: {course.name}")
        return None
    
    print(f"✅ CALC303 course found: {calc303.name}")
    print(f"   ID: {calc303.id}")
    print(f"   Code: {calc303.code}")
    print(f"   Professor ID: {calc303.professor.id}")
    print(f"   Professor: {calc303.professor.get_full_name()} ({calc303.professor.email})")
    print(f"   Semester Start: {calc303.semester_start_date}")
    print(f"   Semester End: {calc303.semester_end_date}")
    
    return calc303

def check_timetables(course):
    """Check timetables for the course"""
    print_section("2. CHECKING CALC303 TIMETABLES")
    
    if not course:
        print("⚠️  Skipping (course not found)")
        return []
    
    timetables = Timetable.objects.filter(course=course)
    
    if not timetables.exists():
        print("❌ No timetables found for CALC303!")
        return []
    
    print(f"✅ Found {timetables.count()} timetable(s) for CALC303:\n")
    
    timetable_list = []
    for tt in timetables:
        print(f"   Timetable ID: {tt.id}")
        print(f"   Day: {tt.get_day_of_week_display()} ({tt.day_of_week})")
        print(f"   Time: {tt.start_time} - {tt.end_time}")
        print(f"   Room: {tt.room}")
        print()
        timetable_list.append(tt)
    
    return timetable_list

def check_sessions(course, timetables):
    """Check generated sessions for CALC303"""
    print_section("3. CHECKING CALC303 SESSIONS")
    
    if not course:
        print("⚠️  Skipping (course not found)")
        return []
    
    sessions = Session.objects.filter(timetable__course=course).order_by('scheduled_date')
    
    if not sessions.exists():
        print("❌ No sessions found for CALC303!")
        print("\nPossible causes:")
        print("  1. Sessions were never generated (check if timetable was created after semester dates)")
        print("  2. Semester dates not set on course")
        print("  3. Sessions were deleted")
        return []
    
    print(f"✅ Found {sessions.count()} session(s) for CALC303\n")
    
    # Show first 10 sessions
    print("First 10 sessions:")
    for i, session in enumerate(sessions[:10], 1):
        print(f"\n   Session {i}:")
        print(f"   ID: {session.id}")
        print(f"   Timetable: {session.timetable.get_day_of_week_display()}")
        print(f"   Scheduled Date: {session.scheduled_date} (type: {type(session.scheduled_date).__name__})")
        print(f"   Is Active: {session.is_active}")
        print(f"   Is Started: {session.is_started}")
        print(f"   QR Code: {session.qr_code[:30]}..." if session.qr_code else "   QR Code: None")
    
    if sessions.count() > 10:
        print(f"\n   ... and {sessions.count() - 10} more sessions")
    
    return list(sessions)

def check_date_format(sessions):
    """Check the date format of sessions"""
    print_section("4. CHECKING DATE FORMAT")
    
    if not sessions:
        print("⚠️  No sessions to check")
        return
    
    print("Checking scheduled_date format for CALC303 sessions:\n")
    
    sample_session = sessions[0] if sessions else None
    if sample_session:
        scheduled_date = sample_session.scheduled_date
        print(f"   Sample Session ID: {sample_session.id}")
        print(f"   scheduled_date value: {scheduled_date}")
        print(f"   scheduled_date type: {type(scheduled_date).__name__}")
        print(f"   scheduled_date string: '{str(scheduled_date)}'")
        
        # Check if it's a date object
        if isinstance(scheduled_date, date):
            print(f"   ✅ Format: YYYY-MM-DD (correct)")
            print(f"   ISO format: {scheduled_date.isoformat()}")
        elif isinstance(scheduled_date, datetime):
            print(f"   ❌ WARNING: scheduled_date is datetime, should be date!")
            print(f"   This will cause format issues in API response")
        else:
            print(f"   ❌ ERROR: Unexpected type!")

def check_api_serialization(course, sessions):
    """Check how sessions are serialized by the API"""
    print_section("5. CHECKING API SERIALIZATION")
    
    if not sessions:
        print("⚠️  No sessions to serialize")
        return
    
    print("Simulating API response for CALC303 sessions:\n")
    
    # Take first session as sample
    sample_session = sessions[0]
    serializer = SessionSerializer(sample_session)
    data = serializer.data
    
    print("Sample session serialized data:")
    print(json.dumps(data, indent=2, default=str))
    
    # Check the scheduled_date field specifically
    print(f"\nScheduled Date Field:")
    print(f"  Value: {data.get('scheduled_date')}")
    print(f"  Type: {type(data.get('scheduled_date')).__name__}")
    
    # Check if it matches expected format
    expected_format = "YYYY-MM-DD"
    actual_value = str(data.get('scheduled_date', ''))
    
    if actual_value and len(actual_value) == 10 and actual_value[4] == '-' and actual_value[7] == '-':
        print(f"  ✅ Format matches {expected_format}")
    else:
        print(f"  ❌ Format does NOT match {expected_format}")
        print(f"  ⚠️  This is likely causing the frontend issue!")

def check_professor_filter(course):
    """Check if professor filter is working correctly"""
    print_section("6. CHECKING PROFESSOR FILTER")
    
    if not course:
        print("⚠️  Skipping (course not found)")
        return
    
    professor = course.professor
    print(f"Professor for CALC303: {professor.get_full_name()} (ID: {professor.id})")
    print(f"Email: {professor.email}")
    print(f"Is Professor: {professor.is_professor}")
    
    # Check what courses this professor teaches
    professor_courses = Course.objects.filter(professor=professor)
    print(f"\nAll courses taught by this professor:")
    for c in professor_courses:
        session_count = Session.objects.filter(timetable__course=c).count()
        print(f"  - {c.code}: {c.name} ({session_count} sessions)")
    
    # Simulate the filter used in the API
    print(f"\nSimulating API filter (timetable__course__professor={professor.id}):")
    filtered_sessions = Session.objects.filter(
        timetable__course__professor=professor
    ).select_related('timetable', 'timetable__course')
    
    calc303_sessions = filtered_sessions.filter(timetable__course=course)
    print(f"  Total sessions for this professor: {filtered_sessions.count()}")
    print(f"  CALC303 sessions in result: {calc303_sessions.count()}")
    
    if calc303_sessions.count() > 0:
        print(f"  ✅ Professor filter working correctly for CALC303")
    else:
        print(f"  ❌ Professor filter NOT returning CALC303 sessions!")

def check_date_range(sessions):
    """Check which week the sessions fall into"""
    print_section("7. CHECKING DATE RANGE (Dec 22-28, 2025)")
    
    if not sessions:
        print("⚠️  No sessions to check")
        return
    
    # Target date range from user's issue
    target_start = date(2025, 12, 22)
    target_end = date(2025, 12, 28)
    
    print(f"Looking for sessions between {target_start} and {target_end}:\n")
    
    sessions_in_range = [s for s in sessions if s.scheduled_date and target_start <= s.scheduled_date <= target_end]
    
    if sessions_in_range:
        print(f"✅ Found {len(sessions_in_range)} CALC303 session(s) in this week:")
        for session in sessions_in_range:
            print(f"  - {session.scheduled_date} ({session.timetable.get_day_of_week_display()}) - Session ID: {session.id}")
    else:
        print(f"❌ No CALC303 sessions found in this date range!")
        print(f"\nAll CALC303 sessions are scheduled for:")
        date_list = sorted(set(s.scheduled_date for s in sessions if s.scheduled_date))
        for d in date_list[:20]:  # Show first 20 dates
            weekday = d.strftime('%A')
            print(f"  - {d} ({weekday})")
        if len(date_list) > 20:
            print(f"  ... and {len(date_list) - 20} more dates")

def check_upcoming_parameter(sessions):
    """Check how upcoming parameter affects results"""
    print_section("8. CHECKING 'upcoming' PARAMETER")
    
    if not sessions:
        print("⚠️  No sessions to check")
        return
    
    today = timezone.now().date()
    print(f"Today's date: {today}\n")
    
    # Filter with upcoming=false (should show all)
    all_sessions = [s for s in sessions]
    print(f"With upcoming=false: {len(all_sessions)} sessions")
    
    # Filter with upcoming=true (should show only future)
    upcoming_sessions = [s for s in sessions if s.scheduled_date and s.scheduled_date >= today]
    print(f"With upcoming=true: {len(upcoming_sessions)} sessions")
    
    past_sessions = [s for s in sessions if s.scheduled_date and s.scheduled_date < today]
    print(f"Past sessions: {len(past_sessions)} sessions")
    
    print(f"\n✅ upcoming parameter logic is clear")

def compare_with_other_courses():
    """Compare CALC303 with other working courses"""
    print_section("9. COMPARING WITH OTHER COURSES (STAT101, CS101, CALC101)")
    
    working_courses = ['STAT101', 'CS101', 'CALC101', 'CALC303']
    
    for code in working_courses:
        course = Course.objects.filter(code__iexact=code).first()
        if course:
            sessions = Session.objects.filter(timetable__course=course)
            timetables = Timetable.objects.filter(course=course)
            
            status = "✅" if sessions.exists() else "❌"
            print(f"\n{status} {code}:")
            print(f"   Course ID: {course.id}")
            print(f"   Professor: {course.professor.get_full_name()}")
            print(f"   Timetables: {timetables.count()}")
            print(f"   Sessions: {sessions.count()}")
            print(f"   Semester dates: {course.semester_start_date} to {course.semester_end_date}")
            
            if sessions.exists():
                sample = sessions.first()
                print(f"   Sample scheduled_date: {sample.scheduled_date} ({type(sample.scheduled_date).__name__})")
        else:
            print(f"\n⚠️  {code}: NOT FOUND")

def generate_fix_commands(course, timetables):
    """Generate commands to fix the issue"""
    print_section("10. RECOMMENDED FIX ACTIONS")
    
    if not course:
        print("Cannot generate fixes - CALC303 course not found")
        return
    
    print("Based on the diagnostic results:\n")
    
    # Check if timetables exist
    if not timetables:
        print("❌ ISSUE: No timetables exist for CALC303")
        print("\nFix: Create a timetable for CALC303")
        print("   curl -X POST http://127.0.0.1:8000/api/timetables/ \\")
        print("        -H 'Authorization: Bearer YOUR_TOKEN' \\")
        print("        -H 'Content-Type: application/json' \\")
        print("        -d '{")
        print(f'             "course": {course.id},')
        print('             "day_of_week": "FRI",')
        print('             "start_time": "09:00:00",')
        print('             "end_time": "10:30:00",')
        print('             "room": "304"')
        print("           }'")
        return
    
    # Check if sessions exist
    sessions = Session.objects.filter(timetable__course=course)
    if not sessions.exists():
        print("❌ ISSUE: No sessions generated for CALC303")
        print("\nFix Option 1: Regenerate sessions via API")
        print(f"   curl -X POST http://127.0.0.1:8000/api/regenerate-course-sessions/{course.id}/ \\")
        print("        -H 'Authorization: Bearer YOUR_TOKEN'")
        
        print("\nFix Option 2: Run Python script")
        print("   python generate_calc303_sessions.py")
    
    # Check semester dates
    if not course.semester_start_date or not course.semester_end_date:
        print("❌ ISSUE: Semester dates not set for CALC303")
        print("\nFix: Set semester dates")
        print(f"   curl -X PATCH http://127.0.0.1:8000/api/courses/{course.id}/ \\")
        print("        -H 'Authorization: Bearer YOUR_TOKEN' \\")
        print("        -H 'Content-Type: application/json' \\")
        print("        -d '{")
        print('             "semester_start_date": "2025-01-01",')
        print('             "semester_end_date": "2025-05-30"')
        print("           }'")

def main():
    """Run all diagnostic checks"""
    print("\n" + "╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "CALC303 SESSION DIAGNOSTIC TOOL" + " " * 27 + "║")
    print("╚" + "═" * 78 + "╝")
    
    # Run all checks
    course = check_course()
    timetables = check_timetables(course)
    sessions = check_sessions(course, timetables)
    check_date_format(sessions)
    check_api_serialization(course, sessions)
    check_professor_filter(course)
    check_date_range(sessions)
    check_upcoming_parameter(sessions)
    compare_with_other_courses()
    generate_fix_commands(course, timetables)
    
    # Final summary
    print_section("DIAGNOSTIC COMPLETE")
    
    if course and timetables and sessions:
        print("✅ CALC303 course, timetables, and sessions exist")
        print("\nIf sessions still not showing in frontend:")
        print("  1. Check frontend filter logic (date range, professor ID)")
        print("  2. Verify Authorization token is for correct professor")
        print("  3. Check browser console for API errors")
        print("  4. Test API directly with curl command above")
    else:
        print("❌ Issues found - see recommended fixes above")
    
    print("\n" + "=" * 80 + "\n")

if __name__ == "__main__":
    main()




