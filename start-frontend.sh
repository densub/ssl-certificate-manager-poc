#!/bin/bash

echo "Starting SSL Certificate Manager Frontend..."
echo ""

cd frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "node_modules not found. Installing dependencies..."
    npm install
fi

# Start the development server
echo ""
echo "Starting Vite development server..."
echo "Frontend will be available at http://localhost:5173"
echo "Press Ctrl+C to stop"
echo ""
npm run dev
