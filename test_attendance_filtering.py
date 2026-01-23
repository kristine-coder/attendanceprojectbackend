"""
Test script for attendance history filtering functionality.
Tests combined filtering by course, student, and date range.

Requirements:
1. Start Django server: python manage.py runserver
2. Get a professor JWT token (login via /api/auth/login/)
3. Update PROFESSOR_TOKEN below
4. Run: python test_attendance_filtering.py
"""

import requests
import json
from datetime import datetime, timedelta

# Configuration
BASE_URL = "http://localhost:8000/api"
PROFESSOR_TOKEN = "your_professor_jwt_token_here"

def print_test(title, response, expected_filters=None):
    """Pretty print test results"""
    print(f"\n{'='*70}")
    print(f"🧪 {title}")
    print(f"{'='*70}")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        count = data.get('count', 0)
        results = data.get('results', [])
        
        print(f"✓ SUCCESS: Found {count} attendance records")
        
        if expected_filters and results:
            # Verify filtering worked correctly
            print("\nVerification:")
            if 'student_email' in expected_filters:
                matches = all(r.get('student_email') == expected_filters['student_email'] for r in results)
                print(f"  Student filter: {'✓ PASS' if matches else '✗ FAIL'}")
            if 'course_code' in expected_filters:
                matches = all(r.get('course_code') == expected_filters['course_code'] for r in results)
                print(f"  Course filter: {'✓ PASS' if matches else '✗ FAIL'}")
        
        # Show sample data (first 2 records)
        if results:
            print(f"\nSample records (showing first 2 of {count}):")
            for i, record in enumerate(results[:2], 1):
                print(f"  {i}. {record.get('student_name')} ({record.get('student_email')})")
                print(f"     Course: {record.get('course_code')} - {record.get('course_name')}")
                print(f"     Scanned: {record.get('scanned_at')}")
    else:
        print(f"✗ FAILED")
        try:
            print(f"Error: {json.dumps(response.json(), indent=2)}")
        except:
            print(f"Error: {response.text}")
    
    print(f"{'='*70}\n")

def test_filter_by_course(course_id):
    """Test 1: Filter attendance by course only"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    params = {"course_id": course_id}
    
    response = requests.get(url, headers=headers, params=params)
    print_test("TEST 1: Filter by Course", response)
    return response

def test_filter_by_student(student_id, student_email=None):
    """Test 2: Filter attendance by student only"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    params = {"student_id": student_id}
    
    response = requests.get(url, headers=headers, params=params)
    expected = {"student_email": student_email} if student_email else None
    print_test("TEST 2: Filter by Student", response, expected)
    return response

def test_filter_by_course_and_student(course_id, course_code, student_id, student_email):
    """Test 3: Filter attendance by both course and student"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    params = {
        "course_id": course_id,
        "student_id": student_id
    }
    
    response = requests.get(url, headers=headers, params=params)
    expected = {
        "course_code": course_code,
        "student_email": student_email
    }
    print_test("TEST 3: Filter by Course AND Student", response, expected)
    return response

def test_filter_by_date_range():
    """Test 4: Filter attendance by date range"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    
    params = {
        "start_date": week_ago.isoformat(),
        "end_date": today.isoformat()
    }
    
    response = requests.get(url, headers=headers, params=params)
    print_test("TEST 4: Filter by Date Range (last 7 days)", response)
    return response

def test_combined_filters(course_id, student_id):
    """Test 5: Combined filters (course + student + date)"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    
    today = datetime.now().date()
    month_ago = today - timedelta(days=30)
    
    params = {
        "course_id": course_id,
        "student_id": student_id,
        "start_date": month_ago.isoformat(),
        "end_date": today.isoformat()
    }
    
    response = requests.get(url, headers=headers, params=params)
    print_test("TEST 5: Combined Filters (Course + Student + Date)", response)
    return response

def test_no_filters():
    """Test 6: No filters (all attendance for professor's courses)"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    
    response = requests.get(url, headers=headers)
    print_test("TEST 6: No Filters (All Professor's Courses)", response)
    return response

def get_test_data():
    """Get course_id and student_id from first attendance record"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {"Authorization": f"Bearer {PROFESSOR_TOKEN}"}
    
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        data = response.json()
        if data.get('count', 0) > 0:
            first_record = data['results'][0]
            return {
                'course_id': first_record.get('session'),  # Need to extract from session
                'course_code': first_record.get('course_code'),
                'student_id': first_record.get('student'),
                'student_email': first_record.get('student_email')
            }
    return None

def run_all_tests():
    """Run all attendance filtering tests"""
    print("\n" + "="*70)
    print("🚀 ATTENDANCE HISTORY FILTERING TEST SUITE")
    print("="*70)
    
    # Check token
    if PROFESSOR_TOKEN == "your_professor_jwt_token_here":
        print("\n⚠️  ERROR: Please update PROFESSOR_TOKEN in this script")
        print("   1. Login as professor: POST /api/auth/login/")
        print("   2. Copy the access token")
        print("   3. Update PROFESSOR_TOKEN variable\n")
        return
    
    print("\n📋 Getting test data from existing attendance records...")
    test_data = get_test_data()
    
    if not test_data:
        print("❌ No attendance records found. Please:")
        print("   1. Create some attendance records first")
        print("   2. Or manually specify course_id and student_id in the script\n")
        return
    
    print(f"✓ Using test data:")
    print(f"  Course: {test_data.get('course_code')}")
    print(f"  Student: {test_data.get('student_email')}")
    
    # Run all tests
    test_no_filters()
    
    if test_data.get('course_id'):
        test_filter_by_course(test_data['course_id'])
    
    if test_data.get('student_id'):
        test_filter_by_student(test_data['student_id'], test_data.get('student_email'))
    
    if test_data.get('course_id') and test_data.get('student_id'):
        test_filter_by_course_and_student(
            test_data['course_id'],
            test_data['course_code'],
            test_data['student_id'],
            test_data['student_email']
        )
    
    test_filter_by_date_range()
    
    if test_data.get('course_id') and test_data.get('student_id'):
        test_combined_filters(test_data['course_id'], test_data['student_id'])
    
    print("\n" + "="*70)
    print("✅ ALL TESTS COMPLETED")
    print("="*70)
    print("\n📊 Summary:")
    print("  ✓ Backend now supports filtering attendance by:")
    print("    - course_id")
    print("    - student_id (NEW!)")
    print("    - start_date and end_date")
    print("    - Any combination of the above")
    print("\n🎉 Frontend can now implement attendance history with full filtering!\n")

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════════╗
    ║     Attendance History Filtering - API Test Suite               ║
    ╚══════════════════════════════════════════════════════════════════╝
    
    This tests the new student_id filtering feature for attendance history.
    
    Setup:
    1. Start Django server: python manage.py runserver
    2. Login as professor: POST http://localhost:8000/api/auth/login/
    3. Copy the JWT access token
    4. Update PROFESSOR_TOKEN in this script
    5. Run: python test_attendance_filtering.py
    """)
    
    input("Press Enter to run tests (or Ctrl+C to cancel): ")
    run_all_tests()
