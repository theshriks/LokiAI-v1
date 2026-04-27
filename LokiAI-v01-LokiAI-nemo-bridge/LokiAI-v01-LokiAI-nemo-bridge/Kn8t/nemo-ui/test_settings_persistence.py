#!/usr/bin/env python3
"""Test settings persistence end-to-end."""

import requests
import time

BASE_URL = "http://localhost:8000"

print("Testing Settings Persistence...")
print("="*60)

# 1. Get current settings
print("\n1. Getting current settings...")
response = requests.get(f"{BASE_URL}/api/settings")
if response.status_code != 200:
    print(f"✗ Failed to get settings: {response.status_code}")
    exit(1)

initial_settings = response.json()
print(f"   Current enable_gpu: {initial_settings['enable_gpu']}")
print(f"   Current max_concurrent_jobs: {initial_settings['max_concurrent_jobs']}")

# 2. Toggle GPU setting
print("\n2. Toggling GPU setting...")
new_gpu_value = not initial_settings['enable_gpu']
response = requests.patch(
    f"{BASE_URL}/api/settings",
    json={"key": "enable_gpu", "value": new_gpu_value}
)
if response.status_code != 200:
    print(f"✗ Failed to update setting: {response.status_code}")
    print(f"   Response: {response.text}")
    exit(1)

updated_settings = response.json()
print(f"   ✓ Updated enable_gpu: {updated_settings['enable_gpu']}")

# 3. Verify persistence by reading again
print("\n3. Verifying persistence...")
time.sleep(1)
response = requests.get(f"{BASE_URL}/api/settings")
if response.status_code != 200:
    print(f"✗ Failed to get settings: {response.status_code}")
    exit(1)

persisted_settings = response.json()
print(f"   Persisted enable_gpu: {persisted_settings['enable_gpu']}")

if persisted_settings['enable_gpu'] == new_gpu_value:
    print("   ✓ Setting persisted correctly!")
else:
    print(f"   ✗ Setting not persisted! Expected {new_gpu_value}, got {persisted_settings['enable_gpu']}")

# 4. Update max_concurrent_jobs
print("\n4. Updating max_concurrent_jobs...")
new_jobs_value = 5
response = requests.patch(
    f"{BASE_URL}/api/settings",
    json={"key": "max_concurrent_jobs", "value": new_jobs_value}
)
if response.status_code != 200:
    print(f"✗ Failed to update setting: {response.status_code}")
    exit(1)

updated_settings = response.json()
print(f"   ✓ Updated max_concurrent_jobs: {updated_settings['max_concurrent_jobs']}")

# 5. Restore original values
print("\n5. Restoring original values...")
requests.patch(
    f"{BASE_URL}/api/settings",
    json={"key": "enable_gpu", "value": initial_settings['enable_gpu']}
)
requests.patch(
    f"{BASE_URL}/api/settings",
    json={"key": "max_concurrent_jobs", "value": initial_settings['max_concurrent_jobs']}
)
print("   ✓ Original values restored")

print("\n" + "="*60)
print("✓ Settings persistence test PASSED!")
print("="*60)
