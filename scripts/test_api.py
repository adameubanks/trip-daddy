import sys
import os
import requests
import json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_URL = os.getenv("API_URL", "http://localhost:8000")

print("=" * 60)
print("API ENDPOINTS TEST")
print("=" * 60)
print()

print(f"Testing API at: {BASE_URL}")
print()

print("1. Testing GET /status...")
try:
    response = requests.get(f"{BASE_URL}/status")
    response.raise_for_status()
    data = response.json()
    print("   ✅ Status endpoint working")
    print(f"   Rate limits: {data['rate_limits']['daily_used']}/{data['rate_limits']['daily_limit']} daily, {data['rate_limits']['monthly_used']}/{data['rate_limits']['monthly_limit']} monthly")
except Exception as e:
    print(f"   ❌ Error: {e}")
    exit(1)

print()
print("2. Testing POST /scan...")
print("   (This will make actual API calls and send email - check rate limits first)")
try:
    response = requests.post(f"{BASE_URL}/scan")
    response.raise_for_status()
    data = response.json()
    print("   ✅ Scan endpoint working")
    print(f"   Deals found: {data['deals_found']}")
    print(f"   Deals sent via email: {data.get('deals_sent', 0)}")
    print(f"   Email sent: {data.get('email_sent', False)}")
    print(f"   Requests made: {data['requests_made']}")
except Exception as e:
    print(f"   ❌ Error: {e}")
    if hasattr(e, 'response') and e.response:
        print(f"   Response: {e.response.text}")

print()
print("=" * 60)
print("TEST COMPLETE")
print("=" * 60)
print()
print("To test with the API running locally:")
print("  uvicorn app.main:app --reload")
print()
print("Then run this script or use:")
print("  curl http://localhost:8000/status")
print("  curl -X POST http://localhost:8000/scan")

