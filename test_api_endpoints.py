"""
Test script for QR Attendance System API endpoints
Run this after starting your Django server to test the new endpoints
"""

import requests
import json
from datetime import datetime, timedelta

# Configuration
BASE_URL = "http://localhost:8000/api"
# Replace with actual tokens after login
PROFESSOR_TOKEN = "your_professor_jwt_token_here"
STUDENT_TOKEN = "your_student_jwt_token_here"


def print_response(response, title):
    """Pretty print API response"""
    print(f"\n{'='*60}")
    print(f"🧪 {title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    print(f"Response:")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)
    print(f"{'='*60}\n")


def test_start_session(timetable_id=1):
    """Test starting a new session (Professor)"""
    url = f"{BASE_URL}/start-session/"
    headers = {
        "Authorization": f"Bearer {PROFESSOR_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "timetable_id": timetable_id
    }
    
    response = requests.post(url, headers=headers, json=data)
    print_response(response, "START SESSION (Professor)")
    
    if response.status_code == 201:
        qr_code = response.json().get('qr_code')
        print(f"✅ QR Code Generated: {qr_code}")
        return qr_code
    return None


def test_scan_attendance(qr_code):
    """Test scanning QR code (Student)"""
    url = f"{BASE_URL}/scan-attendance/"
    headers = {
        "Authorization": f"Bearer {STUDENT_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "qr_code": qr_code
    }
    
    response = requests.post(url, headers=headers, json=data)
    print_response(response, "SCAN ATTENDANCE (Student)")
    
    if response.status_code == 201:
        print("✅ Attendance recorded successfully!")
    return response


def test_scan_invalid_qr():
    """Test scanning invalid QR code"""
    url = f"{BASE_URL}/scan-attendance/"
    headers = {
        "Authorization": f"Bearer {STUDENT_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "qr_code": "invalid:qr:code:signature"
    }
    
    response = requests.post(url, headers=headers, json=data)
    print_response(response, "SCAN INVALID QR (Should Fail)")


def test_scan_expired_qr():
    """Test scanning expired QR code"""
    # Create an expired QR code manually
    expired_timestamp = int((datetime.now() - timedelta(hours=3)).timestamp())
    url = f"{BASE_URL}/scan-attendance/"
    headers = {
        "Authorization": f"Bearer {STUDENT_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "qr_code": f"1:nonce123:{expired_timestamp}:fakesignature"
    }
    
    response = requests.post(url, headers=headers, json=data)
    print_response(response, "SCAN EXPIRED QR (Should Fail)")


def test_attendance_history():
    """Test getting attendance history (Student)"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {
        "Authorization": f"Bearer {STUDENT_TOKEN}"
    }
    
    response = requests.get(url, headers=headers)
    print_response(response, "ATTENDANCE HISTORY (Student)")
    
    if response.status_code == 200:
        count = response.json().get('count', 0)
        print(f"✅ Found {count} attendance records")


def test_attendance_history_with_filters(course_id=None, start_date=None):
    """Test attendance history with filters"""
    url = f"{BASE_URL}/attendance-history/"
    params = {}
    
    if course_id:
        params['course_id'] = course_id
    if start_date:
        params['start_date'] = start_date
    
    headers = {
        "Authorization": f"Bearer {STUDENT_TOKEN}"
    }
    
    response = requests.get(url, headers=headers, params=params)
    print_response(response, f"ATTENDANCE HISTORY (Filtered: {params})")


def test_duplicate_scan(qr_code):
    """Test scanning same QR code twice (should fail)"""
    url = f"{BASE_URL}/scan-attendance/"
    headers = {
        "Authorization": f"Bearer {STUDENT_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "qr_code": qr_code
    }
    
    # First scan
    response1 = requests.post(url, headers=headers, json=data)
    print_response(response1, "FIRST SCAN (Should Succeed)")
    
    # Second scan (duplicate)
    response2 = requests.post(url, headers=headers, json=data)
    print_response(response2, "DUPLICATE SCAN (Should Fail)")


def run_all_tests():
    """Run all test cases"""
    print("\n" + "="*60)
    print("🚀 TESTING QR ATTENDANCE API ENDPOINTS")
    print("="*60)
    
    # Check if tokens are set
    if PROFESSOR_TOKEN == "your_professor_jwt_token_here":
        print("\n⚠️  WARNING: Please update PROFESSOR_TOKEN and STUDENT_TOKEN")
        print("   in this script with actual JWT tokens from your system.\n")
        return
    
    # Test 1: Start a session (Professor)
    print("\n📋 TEST 1: Start Session")
    qr_code = test_start_session(timetable_id=1)
    
    if not qr_code:
        print("❌ Failed to start session. Check if timetable_id=1 exists.")
        return
    
    # Test 2: Scan valid QR code (Student)
    print("\n📋 TEST 2: Scan Valid QR Code")
    test_scan_attendance(qr_code)
    
    # Test 3: Scan duplicate (should fail)
    print("\n📋 TEST 3: Test Duplicate Prevention")
    test_duplicate_scan(qr_code)
    
    # Test 4: Scan invalid QR
    print("\n📋 TEST 4: Scan Invalid QR Code")
    test_scan_invalid_qr()
    
    # Test 5: Scan expired QR
    print("\n📋 TEST 5: Scan Expired QR Code")
    test_scan_expired_qr()
    
    # Test 6: Get attendance history
    print("\n📋 TEST 6: Get Attendance History")
    test_attendance_history()
    
    # Test 7: Get attendance history with filters
    print("\n📋 TEST 7: Get Attendance History (Filtered)")
    test_attendance_history_with_filters(course_id=1)
    
    print("\n" + "="*60)
    print("✅ ALL TESTS COMPLETED")
    print("="*60 + "\n")


if __name__ == "__main__":
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║         QR Attendance System - API Test Suite             ║
    ╚════════════════════════════════════════════════════════════╝
    
    Before running tests:
    1. Start your Django server: python manage.py runserver
    2. Get JWT tokens (professor and student)
    3. Update PROFESSOR_TOKEN and STUDENT_TOKEN in this script
    4. Ensure you have test data (courses, timetables, enrollments)
    
    Then run: python test_api_endpoints.py
    """)
    
    choice = input("Press Enter to run tests (or Ctrl+C to cancel): ")
    run_all_tests()

