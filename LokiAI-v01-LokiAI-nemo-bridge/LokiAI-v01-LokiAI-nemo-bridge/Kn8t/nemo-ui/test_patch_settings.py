#!/usr/bin/env python3
"""Test PATCH /api/settings endpoint"""

import requests
import json

BASE_URL = "http://localhost:8000"

# Test PATCH settings
response = requests.patch(
    f"{BASE_URL}/api/settings",
    json={"key": "max_concurrent_jobs", "value": 2},
    headers={"Content-Type": "application/json"}
)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.text}")

if response.status_code == 200:
    print("\n✓ PATCH /api/settings works correctly")
    print(f"Updated settings: {json.dumps(response.json(), indent=2)}")
else:
    print(f"\n✗ PATCH /api/settings failed")
    print(f"Error: {response.text}")
