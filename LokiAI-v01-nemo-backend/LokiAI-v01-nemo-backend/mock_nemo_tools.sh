#!/bin/bash

# Script to create mock NeMo executables for testing
# These simulate the behavior of real NeMo tools

# Create mock nemo-curator
cat > /usr/local/bin/nemo-curator << 'EOF'
#!/bin/bash
echo "NeMo Curator v1.0.0"
echo "Starting data curation job..."
echo "Processing input: $@"
sleep 2
echo "Progress: 25%"
sleep 1
echo "Progress: 50%"
sleep 1
echo "Progress: 75%"
sleep 1
echo "Progress: 100%"
echo "Job completed successfully"
echo "Output files created: output.jsonl"
exit 0
EOF

# Create mock datadesigner
cat > /usr/local/bin/datadesigner << 'EOF'
#!/bin/bash
echo "DataDesigner v1.0.0"
echo "Starting data design job..."
echo "Processing input: $@"
sleep 2
echo "Progress: 30%"
sleep 1
echo "Progress: 60%"
sleep 1
echo "Progress: 90%"
sleep 1
echo "Progress: 100%"
echo "Job completed successfully"
echo "Output files created: design_output.json"
exit 0
EOF

# Make executables
chmod +x /usr/local/bin/nemo-curator
chmod +x /usr/local/bin/datadesigner

echo "Mock NeMo tools installed successfully"
