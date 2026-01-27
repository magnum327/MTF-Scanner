#!/bin/bash
# ============================================================
# MTF Scanner v5.0 - Linux/macOS Start Script
# ============================================================

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║              MTF SCANNER v5.0                            ║"
echo "║     Multi-Timeframe Crypto Analysis Platform             ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Determine Python command
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "[ERROR] Python not found! Please run install.sh first."
    exit 1
fi

# Check if server file exists
if [ ! -f "scanner_server_v5.py" ]; then
    echo "[ERROR] scanner_server_v5.py not found!"
    echo "        Make sure all files are extracted properly."
    exit 1
fi

echo "Starting MTF Scanner server..."
echo ""
echo "┌────────────────────────────────────────────────────────┐"
echo "│  Server URL:  http://localhost:5000                    │"
echo "│  Press Ctrl+C to stop the server                       │"
echo "└────────────────────────────────────────────────────────┘"
echo ""

# Open browser after a delay (background)
(sleep 2 && {
    if command -v xdg-open &> /dev/null; then
        xdg-open "http://localhost:5000" 2>/dev/null
    elif command -v open &> /dev/null; then
        open "http://localhost:5000" 2>/dev/null
    fi
}) &

# Start the server
$PYTHON_CMD scanner_server_v5.py

echo ""
echo "Server stopped."
