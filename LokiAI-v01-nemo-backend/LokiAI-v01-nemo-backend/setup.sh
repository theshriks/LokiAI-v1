#!/bin/bash

# Setup script for NeMo Backend
# Makes scripts executable and creates necessary files

echo "Setting up NeMo Backend..."
echo ""

# Make scripts executable
echo "Making scripts executable..."
chmod +x run_tests.sh
chmod +x dev.sh
chmod +x verify_nemo.py

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ Created .env file (edit it to add your API keys)"
else
    echo "✓ .env file already exists"
fi

# Create directories
echo "Creating directories..."
mkdir -p checkpoints logs

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file to add your API keys (optional)"
echo "2. Run './run_tests.sh' to verify everything works"
echo "3. Run './dev.sh start' to start the backend"
echo ""
echo "For detailed instructions, see DOCKER_SETUP.md"
