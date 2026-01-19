#!/usr/bin/env python
"""
Simple login endpoint test
"""

import requests
import json
import sys

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Test different ports
PORTS = [8000, 8080, 3000, 5000]
EMAIL = "root@gmail.com"
PASSWORD = "1"

print("=" * 80)
print("DJANGO SERVER & LOGIN TEST")
print("=" * 80)

for port in PORTS:
    base_url = f"http://127.0.0.1:{port}"
    login_url = f"{base_url}/api/auth/login/"
    
    print(f"\n[Testing port {port}]")
    print(f"URL: {login_url}")
    
    try:
        response = requests.post(
            login_url,
            json={"email": EMAIL, "password": PASSWORD},
            headers={'Content-Type': 'application/json'},
            timeout=3
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print(f"SUCCESS! Login works on port {port}")
            data = response.json()
            print(f"\nResponse:")
            print(json.dumps(data, indent=2))
            break
        elif response.status_code == 404:
            print(f"404 - Endpoint not found (server might be running but wrong URL)")
        elif response.status_code == 400:
            print(f"400 - Bad request")
            print(f"Response: {response.text}")
        elif response.status_code == 401:
            print(f"401 - Unauthorized (wrong credentials)")
            print(f"Response: {response.text}")
        else:
            print(f"Unexpected status: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print(f"Connection refused - server not running on this port")
    except requests.exceptions.Timeout:
        print(f"Timeout - server not responding")
    except Exception as e:
        print(f"Error: {e}")

print("\n" + "=" * 80)
print("\nQUICK DIAGNOSIS:")
print("=" * 80)
print("\nIf all ports failed with 'Connection refused':")
print("  -> Django server is NOT running")
print("  -> Solution: python manage.py runserver")
print("\nIf you got 404:")
print("  -> Server is running but on different port or wrong URL")
print("\nIf you got 401:")
print("  -> Server works but credentials are wrong")
print("\nIf you got 200:")
print("  -> Everything works! You can log in successfully")
print("=" * 80)



