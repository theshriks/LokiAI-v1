#!/usr/bin/env python3
"""Verify all configured API keys."""

import requests
import time

BASE_URL = "http://localhost:8000"

print("Verifying API Keys...")
print("="*60)

# Wait for backend
time.sleep(5)

# Get settings
response = requests.get(f"{BASE_URL}/api/settings")
if response.status_code != 200:
    print(f"✗ Failed to get settings: {response.status_code}")
    exit(1)

settings = response.json()

# Verify NGC
print("\n1. Verifying NGC API Key...")
response = requests.post(
    f"{BASE_URL}/api/settings/verify-api-key",
    json={"service": "ngc", "api_key": settings['ngc_api_key']}
)
if response.status_code == 200:
    result = response.json()
    if result['valid']:
        print(f"   ✓ NGC: {result['username']}")
    else:
        print(f"   ✗ NGC: {result['error_message']}")
else:
    print(f"   ✗ NGC verification failed: {response.status_code}")

# Verify HuggingFace
print("\n2. Verifying HuggingFace Token...")
response = requests.post(
    f"{BASE_URL}/api/settings/verify-api-key",
    json={"service": "huggingface", "api_key": settings['huggingface_token']}
)
if response.status_code == 200:
    result = response.json()
    if result['valid']:
        print(f"   ✓ HuggingFace: {result['username']}")
    else:
        print(f"   ✗ HuggingFace: {result['error_message']}")
else:
    print(f"   ✗ HuggingFace verification failed: {response.status_code}")

# Verify W&B
print("\n3. Verifying Weights & Biases API Key...")
response = requests.post(
    f"{BASE_URL}/api/settings/verify-api-key",
    json={"service": "wandb", "api_key": settings['wandb_api_key']}
)
if response.status_code == 200:
    result = response.json()
    if result['valid']:
        print(f"   ✓ W&B: {result['username']}")
    else:
        print(f"   ✗ W&B: {result['error_message']}")
else:
    print(f"   ✗ W&B verification failed: {response.status_code}")

print("\n" + "="*60)
print("API Key verification complete!")
print("="*60)
