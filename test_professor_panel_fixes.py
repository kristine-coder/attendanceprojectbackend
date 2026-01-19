"""
Test script to verify all professor panel backend fixes
Run this after starting the Django server: python manage.py runserver
"""
import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"

def print_result(title, response):
    """Pretty print test results"""
    print(f"\n{'='*60}")
    print(f"TEST: {title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response:\n{json.dumps(response.json(), indent=2)}")
    except:
        print(f"Response: {response.text}")
    print(f"{'='*60}\n")

def test_professor_panel():
    """Test all professor panel endpoints"""
    
    # Step 1: Login as professor
    print("\n🔐 STEP 1: Login as professor...")
    login_response = requests.post(
        f"{BASE_URL}/auth/login/",
        json={
            "email": "random@gmail.com",
            "password": "123"  # Update with actual password
        }
    )
    
    if login_response.status_code != 200:
        print("❌ Login failed! Update the password in the script.")
        print_result("Login Failed", login_response)
        return
    
    token = login_response.json()['access']
    headers = {"Authorization": f"Bearer {token}"}
    print(f"✅ Login successful! Token: {token[:20]}...")
    
    # Step 2: Get professor's timetables
    print("\n📅 STEP 2: Get professor's timetables...")
    timetables_response = requests.get(
        f"{BASE_URL}/my-timetables/",
        headers=headers
    )
    print_result("GET /my-timetables/", timetables_response)
    
    if timetables_response.status_code != 200 or timetables_response.json()['count'] == 0:
        print("❌ No timetables found!")
        return
    
    timetable_id = timetables_response.json()['timetables'][0]['id']
    print(f"✅ Found timetable ID: {timetable_id}")
    
    # Step 3: Get single timetable (NEW - should work for professors)
    print(f"\n🔍 STEP 3: Get single timetable (ID: {timetable_id})...")
    single_timetable_response = requests.get(
        f"{BASE_URL}/timetables/{timetable_id}/",
        headers=headers
    )
    print_result(f"GET /timetables/{timetable_id}/", single_timetable_response)
    
    # Verify professor info is included
    if single_timetable_response.status_code == 200:
        data = single_timetable_response.json()
        if 'professor_id' in data and 'professor_name' in data:
            print(f"✅ Professor info included: {data['professor_name']} (ID: {data['professor_id']})")
        else:
            print("⚠️  WARNING: Professor info missing in response!")
    
    # Step 4: Start session (NEW RESTful URL)
    print(f"\n🚀 STEP 4: Start session using NEW URL format...")
    start_session_response = requests.post(
        f"{BASE_URL}/timetables/{timetable_id}/start-session/",
        headers=headers,
        json={
            "duration_minutes": 90,
            "qr_refresh_interval": 30
        }
    )
    print_result(f"POST /timetables/{timetable_id}/start-session/", start_session_response)
    
    if start_session_response.status_code in [200, 201, 400]:
        if start_session_response.status_code == 400:
            # Session already exists, get it from the error response
            session_id = start_session_response.json().get('active_session', {}).get('id')
            if not session_id:
                print("⚠️  Active session exists but couldn't get session ID")
                return
            print(f"✅ Active session already exists with ID: {session_id}")
        else:
            session_id = start_session_response.json()['id']
            print(f"✅ Session started successfully with ID: {session_id}")
    else:
        print("❌ Failed to start session!")
        return
    
    # Step 5: Get session attendance (NEW RESTful URL)
    print(f"\n👥 STEP 5: Get session attendance using NEW URL format...")
    attendance_response = requests.get(
        f"{BASE_URL}/sessions/{session_id}/attendance/",
        headers=headers
    )
    print_result(f"GET /sessions/{session_id}/attendance/", attendance_response)
    
    # Step 6: Refresh QR code (NEW endpoint)
    print(f"\n🔄 STEP 6: Refresh QR code (NEW endpoint)...")
    refresh_qr_response = requests.post(
        f"{BASE_URL}/sessions/{session_id}/refresh-qr/",
        headers=headers
    )
    print_result(f"POST /sessions/{session_id}/refresh-qr/", refresh_qr_response)
    
    # Step 7: End session (NEW RESTful URL)
    print(f"\n🛑 STEP 7: End session using NEW URL format...")
    end_session_response = requests.post(
        f"{BASE_URL}/sessions/{session_id}/end/",
        headers=headers
    )
    print_result(f"POST /sessions/{session_id}/end/", end_session_response)
    
    # Step 8: Test backward compatibility (OLD URL format)
    print("\n🔙 STEP 8: Test backward compatibility...")
    
    # Old format should still work
    old_start_response = requests.post(
        f"{BASE_URL}/start-session/",
        headers=headers,
        json={"timetable_id": timetable_id}
    )
    print_result(f"POST /start-session/ (OLD FORMAT)", old_start_response)
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"✅ Login: OK")
    print(f"✅ Get timetables: OK")
    print(f"{'✅' if single_timetable_response.status_code == 200 else '❌'} Get single timetable: {'OK' if single_timetable_response.status_code == 200 else 'FAILED'}")
    print(f"{'✅' if start_session_response.status_code in [200, 201, 400] else '❌'} Start session (NEW URL): {'OK' if start_session_response.status_code in [200, 201, 400] else 'FAILED'}")
    print(f"{'✅' if attendance_response.status_code == 200 else '❌'} Get attendance (NEW URL): {'OK' if attendance_response.status_code == 200 else 'FAILED'}")
    print(f"{'✅' if refresh_qr_response.status_code == 200 else '❌'} Refresh QR (NEW): {'OK' if refresh_qr_response.status_code == 200 else 'FAILED'}")
    print(f"{'✅' if end_session_response.status_code == 200 else '❌'} End session (NEW URL): {'OK' if end_session_response.status_code == 200 else 'FAILED'}")
    print(f"{'✅' if old_start_response.status_code in [200, 201, 400] else '❌'} Backward compatibility: {'OK' if old_start_response.status_code in [200, 201, 400] else 'FAILED'}")
    print("="*60)

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║  Professor Panel Backend Fixes - Test Suite             ║
    ║  Testing all new and updated endpoints                  ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    try:
        test_professor_panel()
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to Django server!")
        print("Please make sure the server is running:")
        print("  python manage.py runserver")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()





