#!/usr/bin/env python
"""
Create CALC303 course with timetable and generate sessions.
"""

import os
import sys
import django
from datetime import date

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import Course, Timetable, Session, User
from core.utils import generate_recurring_sessions

def main():
    print("=" * 80)
    print("  CREATING CALC303 COURSE")
    print("=" * 80)
    
    # Get a professor user (using the same professor as other courses)
    professor = User.objects.filter(is_professor=True).first()
    
    if not professor:
        print("❌ No professor found in database!")
        print("   Please create a professor user first.")
        return
    
    print(f"\n✅ Using professor: {professor.get_full_name()} ({professor.email})")
    
    # Check if CALC303 already exists
    existing = Course.objects.filter(code='CALC303').first()
    if existing:
        print(f"\n⚠️  CALC303 already exists (ID: {existing.id})")
        print("   Skipping course creation...")
        course = existing
    else:
        # Create CALC303 course
        course = Course.objects.create(
            name='Calculus III',
            code='CALC303',
            professor=professor,
            semester_start_date=date(2025, 9, 15),  # Match other courses
            semester_end_date=date(2026, 3, 27)     # Match other courses
        )
        print(f"\n✅ Created CALC303 course (ID: {course.id})")
        print(f"   Name: {course.name}")
        print(f"   Code: {course.code}")
        print(f"   Semester: {course.semester_start_date} to {course.semester_end_date}")
    
    # Check if timetable already exists
    existing_tt = Timetable.objects.filter(course=course).first()
    if existing_tt:
        print(f"\n⚠️  Timetable already exists for CALC303 (ID: {existing_tt.id})")
        print(f"   Day: {existing_tt.get_day_of_week_display()}")
        print(f"   Time: {existing_tt.start_time} - {existing_tt.end_time}")
        print(f"   Room: {existing_tt.room}")
        timetable = existing_tt
    else:
        # Create timetable for CALC303 (Friday 9:00-10:30 in Room 304)
        timetable = Timetable.objects.create(
            course=course,
            day_of_week='FRI',
            start_time='09:00:00',
            end_time='10:30:00',
            room='304'
        )
        print(f"\n✅ Created timetable for CALC303 (ID: {timetable.id})")
        print(f"   Day: {timetable.get_day_of_week_display()}")
        print(f"   Time: {timetable.start_time} - {timetable.end_time}")
        print(f"   Room: {timetable.room}")
    
    # Check existing sessions
    existing_sessions = Session.objects.filter(timetable=timetable).count()
    
    if existing_sessions > 0:
        print(f"\n⚠️  {existing_sessions} sessions already exist for CALC303")
        print("   Skipping session generation...")
    else:
        # Generate recurring sessions
        print(f"\n📅 Generating recurring sessions...")
        created_sessions = generate_recurring_sessions(timetable)
        print(f"✅ Generated {len(created_sessions)} sessions for CALC303")
        
        # Show sample sessions
        if created_sessions:
            print(f"\nFirst 5 sessions:")
            for session in created_sessions[:5]:
                print(f"   - {session.scheduled_date} ({session.timetable.get_day_of_week_display()})")
            
            if len(created_sessions) > 5:
                print(f"   ... and {len(created_sessions) - 5} more")
    
    # Verify the setup
    print("\n" + "=" * 80)
    print("  VERIFICATION")
    print("=" * 80)
    
    total_sessions = Session.objects.filter(timetable__course=course).count()
    print(f"\n✅ CALC303 setup complete!")
    print(f"   Course ID: {course.id}")
    print(f"   Timetables: {Timetable.objects.filter(course=course).count()}")
    print(f"   Total Sessions: {total_sessions}")
    
    # Check sessions in the target week (Dec 22-28, 2025)
    target_start = date(2025, 12, 22)
    target_end = date(2025, 12, 28)
    
    sessions_in_week = Session.objects.filter(
        timetable__course=course,
        scheduled_date__gte=target_start,
        scheduled_date__lte=target_end
    )
    
    print(f"\n📅 Sessions in Dec 22-28, 2025: {sessions_in_week.count()}")
    for session in sessions_in_week:
        print(f"   - {session.scheduled_date} ({session.timetable.get_day_of_week_display()}) - Session ID: {session.id}")
    
    if sessions_in_week.count() == 0:
        print("\n⚠️  Note: No sessions in target week (Dec 22-28)")
        print("   Sessions are generated from Sept 2025 to March 2026")
        print("   Use frontend date navigation to view the correct week")
    
    print("\n" + "=" * 80)
    print("  NEXT STEPS")
    print("=" * 80)
    print("\n1. Refresh your frontend")
    print("2. Navigate to the week where CALC303 sessions exist")
    print("3. CALC303 should now appear in the schedule!")
    print("\nAPI Test Command:")
    print(f"   curl -X GET 'http://127.0.0.1:8000/api/scheduled-sessions/?upcoming=false' \\")
    print(f"        -H 'Authorization: Bearer YOUR_TOKEN' | grep -i 'CALC303'")
    print("\n" + "=" * 80 + "\n")

if __name__ == "__main__":
    main()

