#!/bin/bash
# Startup script for SSL Certificate Manager Backend

echo "Starting SSL Certificate Manager Backend..."
echo "=========================================="

# Activate virtual environment
source venv/bin/activate

# Check if all dependencies are installed
echo "Checking dependencies..."
pip install -q -r requirements.txt

# Start the Flask server
echo "Starting Flask server..."
python run.py
