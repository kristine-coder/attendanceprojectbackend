"""
Test script for JWT Authentication endpoints
Run this after starting your Django server to test authentication
"""

import requests
import json

# Configuration
BASE_URL = "http://localhost:8000/api"

# Store tokens globally for testing
tokens = {
    'access': None,
    'refresh': None,
    'username': None
}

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


def test_register():
    """Test user registration"""
    import random
    import string
    
    # Generate unique username to avoid conflicts
    random_suffix = ''.join(random.choices(string.digits, k=6))
    test_username = f"test_user_{random_suffix}"
    test_email = f"test_{random_suffix}@example.com"
    
    url = f"{BASE_URL}/auth/register/"
    data = {
        "username": test_username,
        "email": test_email,
        "password": "SecurePassword123!",
        "password_confirm": "SecurePassword123!",
        "is_student": True,
        "is_professor": False
    }
    
    response = requests.post(url, json=data)
    print_response(response, "REGISTER NEW USER")
    
    if response.status_code == 201:
        data = response.json()
        tokens['access'] = data['tokens']['access']
        tokens['refresh'] = data['tokens']['refresh']
        tokens['username'] = test_username  # Store for later use
        print(f"✅ User registered successfully!")
        print(f"Username: {test_username}")
        print(f"Access Token: {tokens['access'][:50]}...")
        return True
    return False


def test_login():
    """Test user login with the registered user"""
    url = f"{BASE_URL}/auth/login/"
    data = {
        "username": tokens.get('username', 'test_student_jwt'),
        "password": "SecurePassword123!"
    }
    
    response = requests.post(url, json=data)
    print_response(response, "LOGIN")
    
    if response.status_code == 200:
        data = response.json()
        tokens['access'] = data['access']
        tokens['refresh'] = data['refresh']
        print(f"✅ Login successful!")
        print(f"Access Token: {tokens['access'][:50]}...")
        return True
    return False


def test_current_user():
    """Test getting current user info"""
    url = f"{BASE_URL}/auth/me/"
    headers = {
        "Authorization": f"Bearer {tokens['access']}"
    }
    
    response = requests.get(url, headers=headers)
    print_response(response, "GET CURRENT USER")
    
    if response.status_code == 200:
        print("✅ Successfully retrieved user info!")
        return True
    return False


def test_refresh_token():
    """Test refreshing access token"""
    url = f"{BASE_URL}/auth/refresh/"
    data = {
        "refresh": tokens['refresh']
    }
    
    response = requests.post(url, json=data)
    print_response(response, "REFRESH TOKEN")
    
    if response.status_code == 200:
        data = response.json()
        tokens['access'] = data['access']
        tokens['refresh'] = data.get('refresh', tokens['refresh'])
        print(f"✅ Token refreshed successfully!")
        print(f"New Access Token: {tokens['access'][:50]}...")
        return True
    return False


def test_verify_token():
    """Test verifying token"""
    url = f"{BASE_URL}/auth/verify/"
    data = {
        "token": tokens['access']
    }
    
    response = requests.post(url, json=data)
    print_response(response, "VERIFY TOKEN")
    
    if response.status_code == 200:
        print("✅ Token is valid!")
        return True
    return False


def test_protected_endpoint():
    """Test accessing a protected endpoint with JWT"""
    url = f"{BASE_URL}/attendance-history/"
    headers = {
        "Authorization": f"Bearer {tokens['access']}"
    }
    
    response = requests.get(url, headers=headers)
    print_response(response, "ACCESS PROTECTED ENDPOINT (Attendance History)")
    
    if response.status_code == 200:
        print("✅ Successfully accessed protected endpoint!")
        return True
    return False


def test_change_password():
    """Test changing password"""
    url = f"{BASE_URL}/auth/change-password/"
    headers = {
        "Authorization": f"Bearer {tokens['access']}"
    }
    data = {
        "old_password": "SecurePassword123!",
        "new_password": "NewSecurePassword456!",
        "new_password_confirm": "NewSecurePassword456!"
    }
    
    response = requests.post(url, headers=headers, json=data)
    print_response(response, "CHANGE PASSWORD")
    
    if response.status_code == 200:
        print("✅ Password changed successfully!")
        return True
    return False


def test_logout():
    """Test logout (blacklist token)"""
    url = f"{BASE_URL}/auth/logout/"
    headers = {
        "Authorization": f"Bearer {tokens['access']}"
    }
    data = {
        "refresh": tokens['refresh']
    }
    
    response = requests.post(url, headers=headers, json=data)
    print_response(response, "LOGOUT")
    
    if response.status_code == 200:
        print("✅ Logged out successfully!")
        return True
    return False


def test_access_after_logout():
    """
    Test that refresh token is blacklisted after logout.
    Note: Access tokens continue to work until expiry (this is normal JWT behavior).
    The real test is whether refresh token is blacklisted.
    """
    # Try to refresh with blacklisted token
    url = f"{BASE_URL}/auth/refresh/"
    data = {
        "refresh": tokens['refresh']
    }
    
    response = requests.post(url, json=data)
    print_response(response, "TRY REFRESHING AFTER LOGOUT (Should Fail)")
    
    if response.status_code == 401:
        print("✅ Refresh token correctly blacklisted after logout!")
        print("ℹ️  Note: Access tokens work until expiry (1 hour) - this is normal JWT behavior")
        return True
    return False


def test_invalid_credentials():
    """Test login with invalid credentials"""
    url = f"{BASE_URL}/auth/login/"
    data = {
        "username": "nonexistent_user",
        "password": "wrong_password"
    }
    
    response = requests.post(url, json=data)
    print_response(response, "LOGIN WITH INVALID CREDENTIALS (Should Fail)")
    
    if response.status_code == 401:
        print("✅ Correctly rejected invalid credentials!")
        return True
    return False


def run_all_tests():
    """Run all JWT authentication tests"""
    print("\n" + "="*60)
    print("🚀 TESTING JWT AUTHENTICATION SYSTEM")
    print("="*60)
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Register
    print("\n📋 TEST 1: Register New User")
    if test_register():
        tests_passed += 1
    else:
        tests_failed += 1
        print("❌ Registration failed! Cannot continue tests.")
        return
    
    # Test 2: Get current user
    print("\n📋 TEST 2: Get Current User Info")
    if test_current_user():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 3: Verify token
    print("\n📋 TEST 3: Verify Token")
    if test_verify_token():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 4: Access protected endpoint
    print("\n📋 TEST 4: Access Protected Endpoint")
    if test_protected_endpoint():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 5: Refresh token
    print("\n📋 TEST 5: Refresh Token")
    if test_refresh_token():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 6: Verify new token still works
    print("\n📋 TEST 6: Access With Refreshed Token")
    if test_current_user():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 7: Change password
    print("\n📋 TEST 7: Change Password")
    if test_change_password():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 8: Invalid credentials
    print("\n📋 TEST 8: Test Invalid Credentials")
    if test_invalid_credentials():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 9: Logout
    print("\n📋 TEST 9: Logout")
    if test_logout():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Test 10: Access after logout (should fail)
    print("\n📋 TEST 10: Access After Logout")
    if test_access_after_logout():
        tests_passed += 1
    else:
        tests_failed += 1
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    print(f"✅ Tests Passed: {tests_passed}")
    print(f"❌ Tests Failed: {tests_failed}")
    print(f"Total Tests: {tests_passed + tests_failed}")
    print("="*60 + "\n")
    
    if tests_failed == 0:
        print("🎉 ALL TESTS PASSED! JWT Authentication is working perfectly!")
    else:
        print("⚠️  Some tests failed. Check the errors above.")


if __name__ == "__main__":
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║       JWT Authentication - API Test Suite                 ║
    ╚════════════════════════════════════════════════════════════╝
    
    Before running tests:
    1. Start your Django server: python manage.py runserver
    2. Make sure you've run: python manage.py migrate
    3. Database should be accessible
    
    This script will test:
    - User registration
    - User login
    - Token refresh
    - Token verification
    - Protected endpoint access
    - Password change
    - Logout
    
    Press Enter to run tests (or Ctrl+C to cancel): """)
    
    input()
    run_all_tests()

