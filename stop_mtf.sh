#!/bin/bash
# ============================================================
# MTF Scanner v5.0 - Stop Script (Linux/macOS)
# ============================================================

echo "Stopping MTF Scanner..."

# Find and kill Python processes running the scanner
pkill -f "scanner_server_v5.py" 2>/dev/null

# Also try to kill by port
if command -v lsof &> /dev/null; then
    PID=$(lsof -t -i:5000 2>/dev/null)
    if [ ! -z "$PID" ]; then
        kill $PID 2>/dev/null
        echo "Killed process on port 5000 (PID: $PID)"
    fi
fi

# Alternative method using fuser
if command -v fuser &> /dev/null; then
    fuser -k 5000/tcp 2>/dev/null
fi

echo "MTF Scanner stopped."
