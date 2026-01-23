#!/bin/bash

# MTF CRYPTO SCANNER v4.1 - Start Script
# =======================================
# Starts the scanner server and opens browser

echo "======================================================================"
echo "MTF CRYPTO SCANNER v4.1"
echo "======================================================================"
echo ""

# Activate virtual environment if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "✅ Virtual environment activated"
elif [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
    echo "✅ Virtual environment activated"
else
    echo "⚠️  No virtual environment found, using system Python"
fi

echo ""
echo "🚀 Starting MTF Scanner Server..."
echo ""
echo "Server will be available at: http://localhost:8000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""
echo "======================================================================"
echo ""

# Wait a moment for server to start, then open browser
(sleep 3 && python3 -m webbrowser http://localhost:8000) &

# Start the server
python3 scanner_server.py
