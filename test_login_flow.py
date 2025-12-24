"""
Test script to verify Django backend login flow
"""
import requests
import json
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE_URL = "http://127.0.0.1:8000"

def test_login():
    """Test login endpoint"""
    print("=" * 60)
    print("TESTING LOGIN ENDPOINT")
    print("=" * 60)
    
    # Test with a known user (we'll need to set password first)
    login_url = f"{BASE_URL}/api/auth/login/"
    
    # Try with root user (assuming password is 'admin123' or similar)
    test_credentials = [
        {"email": "root@gmail.com", "password": "admin123"},
        {"email": "root@gmail.com", "password": "root"},
        {"email": "kristine@gmail.com", "password": "admin123"},
        {"email": "user@temporary.email", "password": "admin123"},
    ]
    
    for creds in test_credentials:
        print(f"\nTrying: {creds['email']}")
        try:
            response = requests.post(
                login_url,
                json=creds,
                headers={"Content-Type": "application/json"}
            )
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                print("\n✓ LOGIN SUCCESSFUL!")
                print(f"Access Token: {data.get('access', 'N/A')[:50]}...")
                print(f"User Info: {data.get('user', {})}")
                return data
        except Exception as e:
            print(f"Error: {e}")
    
    print("\n✗ All login attempts failed")
    return None

def test_profile(token):
    """Test profile endpoint with token"""
    print("\n" + "=" * 60)
    print("TESTING PROFILE ENDPOINT")
    print("=" * 60)
    
    profile_url = f"{BASE_URL}/api/auth/me/"
    
    try:
        response = requests.get(
            profile_url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("\n✓ PROFILE FETCH SUCCESSFUL!")
            return response.json()
    except Exception as e:
        print(f"Error: {e}")
    
    return None

def test_cors():
    """Test CORS headers"""
    print("\n" + "=" * 60)
    print("TESTING CORS CONFIGURATION")
    print("=" * 60)
    
    login_url = f"{BASE_URL}/api/auth/login/"
    
    try:
        # Make OPTIONS request to check CORS
        response = requests.options(
            login_url,
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        
        print(f"Status Code: {response.status_code}")
        print("\nCORS Headers:")
        for header, value in response.headers.items():
            if 'access-control' in header.lower() or 'cors' in header.lower():
                print(f"  {header}: {value}")
        
        if 'Access-Control-Allow-Origin' in response.headers:
            print("\n✓ CORS is configured!")
        else:
            print("\n✗ CORS headers not found")
    except Exception as e:
        print(f"Error: {e}")

def check_endpoints():
    """Check if all required endpoints exist"""
    print("\n" + "=" * 60)
    print("CHECKING ENDPOINT AVAILABILITY")
    print("=" * 60)
    
    endpoints = [
        ("POST", "/api/auth/login/", "Login"),
        ("GET", "/api/auth/me/", "Profile"),
        ("POST", "/api/scan-attendance/", "Scan Attendance"),
        ("GET", "/api/attendance-history/", "Attendance History"),
    ]
    
    for method, path, name in endpoints:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                response = requests.get(url)
            else:
                response = requests.post(url, json={})
            
            # 401 or 400 means endpoint exists but needs auth/data
            if response.status_code in [200, 400, 401, 403]:
                print(f"✓ {name:25} {method:6} {path:30} EXISTS")
            else:
                print(f"? {name:25} {method:6} {path:30} Status: {response.status_code}")
        except Exception as e:
            print(f"✗ {name:25} {method:6} {path:30} ERROR: {e}")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("DJANGO BACKEND DIAGNOSTIC TOOL")
    print("=" * 60)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/admin/")
        print(f"\n✓ Server is running at {BASE_URL}")
    except Exception as e:
        print(f"\n✗ Server is NOT running at {BASE_URL}")
        print(f"Error: {e}")
        exit(1)
    
    # Run tests
    check_endpoints()
    test_cors()
    
    # Test login
    login_data = test_login()
    
    if login_data and 'access' in login_data:
        # Test profile with token
        test_profile(login_data['access'])
    
    print("\n" + "=" * 60)
    print("DIAGNOSTIC COMPLETE")
    print("=" * 60)

