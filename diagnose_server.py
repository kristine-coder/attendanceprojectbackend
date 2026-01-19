#!/usr/bin/env python
"""
Diagnose Django server configuration
"""

import os
import sys
import django

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_system.settings')
django.setup()

from django.conf import settings
from django.urls import get_resolver
from django.urls.resolvers import URLPattern, URLResolver

print("=" * 80)
print("DJANGO SERVER CONFIGURATION DIAGNOSTIC")
print("=" * 80)

print(f"\n[1] Django Settings:")
print(f"    Settings Module: {os.environ.get('DJANGO_SETTINGS_MODULE')}")
print(f"    Debug: {settings.DEBUG}")
print(f"    Root URLconf: {settings.ROOT_URLCONF}")

print(f"\n[2] Database Configuration:")
db = settings.DATABASES['default']
print(f"    Engine: {db['ENGINE']}")
print(f"    Name: {db['NAME']}")
print(f"    Host: {db['HOST']}")

print(f"\n[3] Installed Apps:")
for app in settings.INSTALLED_APPS:
    if 'core' in app or 'rest_framework' in app or 'jwt' in app:
        print(f"    - {app}")

print(f"\n[4] URL Patterns (first 30):")

def show_urls(urlpatterns, prefix=''):
    """Recursively show all URL patterns"""
    urls = []
    for pattern in urlpatterns:
        if isinstance(pattern, URLPattern):
            path = prefix + str(pattern.pattern)
            name = pattern.name or '(no name)'
            urls.append((path, name))
        elif isinstance(pattern, URLResolver):
            new_prefix = prefix + str(pattern.pattern)
            urls.extend(show_urls(pattern.url_patterns, new_prefix))
    return urls

resolver = get_resolver()
all_urls = show_urls(resolver.url_patterns)

# Show auth-related URLs
print(f"\n    Auth/Login related URLs:")
auth_urls = [url for url in all_urls if 'auth' in url[0].lower() or 'login' in url[0].lower() or 'token' in url[0].lower()]
for path, name in auth_urls[:15]:
    print(f"      {path:50} -> {name}")

# Show API URLs
print(f"\n    API URLs (first 15):")
api_urls = [url for url in all_urls if 'api' in url[0].lower()]
for path, name in api_urls[:15]:
    print(f"      {path:50} -> {name}")

print(f"\n    Total URLs registered: {len(all_urls)}")

print(f"\n[5] Testing URL Resolution:")
test_paths = [
    '/api/auth/login/',
    '/api/auth/me/',
    '/api/courses/',
    '/admin/',
]

from django.urls import resolve
from django.urls.exceptions import Resolver404

for path in test_paths:
    try:
        match = resolve(path)
        print(f"    {path:30} -> FOUND: {match.view_name}")
    except Resolver404:
        print(f"    {path:30} -> NOT FOUND (404)")

print("\n" + "=" * 80)
print("\nCONCLUSION:")
print("If auth URLs are listed above, the configuration is correct.")
print("If server returns 404, it might be:")
print("  1. Running a different Django instance (check manage.py location)")
print("  2. Need to restart the server after URL changes")
print("  3. Check which manage.py is being used to run the server")
print("=" * 80)



