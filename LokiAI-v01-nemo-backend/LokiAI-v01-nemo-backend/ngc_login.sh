#!/bin/bash

# NGC Login Helper Script
# This script helps you log in to NVIDIA NGC Container Registry

echo "=========================================="
echo "NGC Container Registry Login"
echo "=========================================="
echo ""
echo "To access the official NeMo Docker image, you need an NGC API key."
echo ""
echo "Steps:"
echo "1. Go to https://ngc.nvidia.com/"
echo "2. Sign up or log in"
echo "3. Click your profile → Setup → Generate API Key"
echo "4. Copy your API key"
echo ""
echo "Now logging in to NGC..."
echo ""
echo "When prompted:"
echo "  Username: \$oauthtoken"
echo "  Password: <paste your NGC API key>"
echo ""

docker login nvcr.io

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Successfully logged in to NGC!"
    echo ""
    echo "You can now build the Docker image:"
    echo "  docker build -t nemo-backend ."
else
    echo ""
    echo "✗ Login failed. Please check your API key and try again."
    exit 1
fi
