#!/bin/bash

echo "Starting SSL Certificate Manager Backend..."
echo ""

cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Creating one..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies if needed
echo "Checking dependencies..."
pip install -q -r requirements.txt

# Start the Flask app
echo ""
echo "Starting Flask backend on http://localhost:5000"
echo "Press Ctrl+C to stop"
echo ""
python run.py
