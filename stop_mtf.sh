#!/bin/bash
# ============================================================================
# MTF Scanner v5.0 - Linux/macOS Stop Script
# Stops the background server daemon
# ============================================================================

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PID_FILE="$SCRIPT_DIR/.mtf_scanner.pid"

echo ""
echo -e "${CYAN}MTF Scanner v5.0 - Stop Script${NC}"
echo "============================================================================"

# Check if PID file exists
if [ ! -f "$PID_FILE" ]; then
    echo -e "${YELLOW}[WARNING]${NC} No PID file found. Server may not be running."
    
    # Try to find and kill by process name
    echo -e "${GREEN}[*]${NC} Searching for running instances..."
    PIDS=$(pgrep -f "scanner_server_v5.py")
    
    if [ -z "$PIDS" ]; then
        echo -e "${GREEN}[INFO]${NC} No running instances found."
        exit 0
    else
        echo -e "${YELLOW}[FOUND]${NC} Found process(es): $PIDS"
        read -p "Kill these processes? [Y/n] " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
            for PID in $PIDS; do
                kill $PID 2>/dev/null && echo -e "${GREEN}[*]${NC} Killed process $PID"
            done
        fi
        exit 0
    fi
fi

# Read PID from file
PID=$(cat "$PID_FILE")
echo -e "${GREEN}[*]${NC} Found PID: $PID"

# Check if process is running
if ps -p "$PID" > /dev/null 2>&1; then
    echo -e "${GREEN}[*]${NC} Stopping MTF Scanner server..."
    
    # Try graceful shutdown first
    kill "$PID" 2>/dev/null
    
    # Wait a moment
    sleep 2
    
    # Check if still running
    if ps -p "$PID" > /dev/null 2>&1; then
        echo -e "${YELLOW}[WARNING]${NC} Process still running, forcing termination..."
        kill -9 "$PID" 2>/dev/null
        sleep 1
    fi
    
    # Verify stopped
    if ps -p "$PID" > /dev/null 2>&1; then
        echo -e "${RED}[ERROR]${NC} Failed to stop process"
        exit 1
    else
        echo -e "${GREEN}[SUCCESS]${NC} MTF Scanner stopped successfully"
    fi
else
    echo -e "${YELLOW}[WARNING]${NC} Process $PID is not running (stale PID file)"
fi

# Clean up PID file
rm -f "$PID_FILE"
echo -e "${GREEN}[*]${NC} Cleaned up PID file"

echo ""
echo "============================================================================"
echo -e "${GREEN}MTF Scanner has been stopped.${NC}"
echo "============================================================================"
