#!/usr/bin/env python
"""
Test the /api/my-timetables/ endpoint to see what data it returns
Run this with: python manage.py shell < test_api_response.py
"""

import os
import django
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from core.models import User, Timetable
from core.serializers import TimetableSerializer
from django.utils import timezone

print("=" * 80)
print("API RESPONSE TEST")
print("=" * 80)

# Get all professors
professors = User.objects.filter(is_professor=True)

if professors.count() == 0:
    print("\n❌ No professors found in database!")
    print("   Create a professor user first.")
else:
    print(f"\n👨‍🏫 Testing for each professor:\n")
    
    for prof in professors:
        print(f"Professor: {prof.email} (ID: {prof.id})")
        print("-" * 80)
        
        # Simulate the API endpoint logic
        timetables = Timetable.objects.filter(
            course__professor=prof
        ).select_related('course').order_by('day_of_week', 'start_time')
        
        if timetables.count() == 0:
            print("  ⚠️  No timetables assigned to this professor")
        else:
            # Serialize the data (same as the API does)
            serializer = TimetableSerializer(timetables, many=True)
            
            # Format the response
            response_data = {
                'count': timetables.count(),
                'timetables': serializer.data
            }
            
            print(f"\n  API Response (formatted JSON):\n")
            print(json.dumps(response_data, indent=2, default=str))
            
            # Check for active sessions
            has_active = any(
                tt.get('active_session') is not None 
                for tt in response_data['timetables']
            )
            
            print(f"\n  Summary:")
            print(f"    Total timetables: {response_data['count']}")
            print(f"    Timetables with active sessions: {sum(1 for tt in response_data['timetables'] if tt.get('active_session'))}")
            
            if not has_active:
                print(f"\n  ⚠️  No active sessions found!")
                print(f"     This is why your frontend shows no active sessions.")
            else:
                print(f"\n  ✅ Active sessions found! Frontend should display them.")
        
        print("\n" + "=" * 80 + "\n")

print("\n📌 NEXT STEPS:")
print("=" * 80)
print("1. If no active sessions appear above, run: python manage.py shell < fix_sessions.py")
print("2. Check your frontend is calling the correct endpoint: /api/my-timetables/")
print("3. Verify your JWT token includes the correct professor user ID")
print("4. Check browser DevTools → Network tab for the actual API response")
print("=" * 80)

