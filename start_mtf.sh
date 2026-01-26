#!/bin/bash
# ============================================================================
# MTF Scanner v5.0 - Linux/macOS Startup Script
# Runs the server in background as a daemon
# ============================================================================

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# PID file location
PID_FILE="$SCRIPT_DIR/.mtf_scanner.pid"
LOG_FILE="$SCRIPT_DIR/mtf_scanner.log"

echo ""
echo -e "${CYAN}"
echo "  ███╗   ███╗████████╗███████╗    ███████╗ ██████╗ █████╗ ███╗   ██╗███╗   ██╗███████╗██████╗ "
echo "  ████╗ ████║╚══██╔══╝██╔════╝    ██╔════╝██╔════╝██╔══██╗████╗  ██║████╗  ██║██╔════╝██╔══██╗"
echo "  ██╔████╔██║   ██║   █████╗      ███████╗██║     ███████║██╔██╗ ██║██╔██╗ ██║█████╗  ██████╔╝"
echo "  ██║╚██╔╝██║   ██║   ██╔══╝      ╚════██║██║     ██╔══██║██║╚██╗██║██║╚██╗██║██╔══╝  ██╔══██╗"
echo "  ██║ ╚═╝ ██║   ██║   ██║         ███████║╚██████╗██║  ██║██║ ╚████║██║ ╚████║███████╗██║  ██║"
echo "  ╚═╝     ╚═╝   ╚═╝   ╚═╝         ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝"
echo -e "${NC}"
echo "                       Multi-Timeframe Cryptocurrency Scanner v5.0"
echo ""
echo "============================================================================"

# Check if already running
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo -e "${YELLOW}[WARNING]${NC} MTF Scanner is already running (PID: $OLD_PID)"
        echo ""
        read -p "Open browser anyway? [Y/n] " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
            # Open browser
            if command -v xdg-open &> /dev/null; then
                xdg-open http://localhost:5000 &
            elif command -v open &> /dev/null; then
                open http://localhost:5000
            else
                echo -e "${GREEN}[INFO]${NC} Open http://localhost:5000 in your browser"
            fi
        fi
        exit 0
    else
        # Stale PID file
        rm -f "$PID_FILE"
    fi
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo -e "${RED}[ERROR]${NC} Python is not installed"
        echo "Please install Python 3.9+ from https://www.python.org/"
        exit 1
    fi
    PYTHON_CMD="python"
else
    PYTHON_CMD="python3"
fi

# Check Python version
PYTHON_VERSION=$($PYTHON_CMD -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "${GREEN}[*]${NC} Python version: $PYTHON_VERSION"

# Check if port is available
if lsof -Pi :5000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo -e "${YELLOW}[WARNING]${NC} Port 5000 is already in use"
    echo "Another service may be running on this port"
    exit 1
fi

# Start server in background
echo -e "${GREEN}[*]${NC} Starting MTF Scanner server in background..."
echo ""

# Use nohup to run in background, redirect output to log file
nohup $PYTHON_CMD scanner_server_v5.py > "$LOG_FILE" 2>&1 &
SERVER_PID=$!

# Save PID
echo $SERVER_PID > "$PID_FILE"

# Wait for server to start
echo -e "${GREEN}[*]${NC} Waiting for server to start..."
sleep 3

# Check if server is running
if ps -p $SERVER_PID > /dev/null 2>&1; then
    echo ""
    echo -e "${GREEN}[SUCCESS]${NC} MTF Scanner is running!"
    echo -e "${GREEN}[*]${NC} PID: $SERVER_PID"
    echo -e "${GREEN}[*]${NC} Log file: $LOG_FILE"
    echo ""
    
    # Open browser
    echo -e "${GREEN}[*]${NC} Opening browser..."
    if command -v xdg-open &> /dev/null; then
        xdg-open http://localhost:5000 &
    elif command -v open &> /dev/null; then
        open http://localhost:5000
    else
        echo -e "${CYAN}[INFO]${NC} Open http://localhost:5000 in your browser"
    fi
    
    echo ""
    echo "============================================================================"
    echo -e " Server running at: ${CYAN}http://localhost:5000${NC}"
    echo -e " To stop server:    ${YELLOW}./stop_mtf.sh${NC}"
    echo -e " View logs:         ${YELLOW}tail -f $LOG_FILE${NC}"
    echo "============================================================================"
else
    echo -e "${RED}[ERROR]${NC} Server failed to start"
    echo "Check $LOG_FILE for errors"
    rm -f "$PID_FILE"
    exit 1
fi
