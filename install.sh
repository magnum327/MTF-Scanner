#!/bin/bash
# ============================================================
# MTF Scanner v5.0 - Linux/macOS Installation Script
# ============================================================

set -e

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║          MTF SCANNER v5.0 - INSTALLATION                 ║"
echo "║     Multi-Timeframe Crypto Analysis Platform             ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check for Python 3
echo "[1/6] Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
    PIP_CMD="pip3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
    PIP_CMD="pip"
else
    echo "[ERROR] Python not found! Please install Python 3.8+"
    echo "        Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "        macOS: brew install python3"
    echo "        Fedora: sudo dnf install python3 python3-pip"
    exit 1
fi

# Check Python version
PYVER=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
echo "       Found Python $PYVER"

$PYTHON_CMD -c "import sys; exit(0 if sys.version_info >= (3,8) else 1)" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "[ERROR] Python 3.8 or higher required. You have $PYVER"
    exit 1
fi

# Upgrade pip
echo ""
echo "[2/6] Upgrading pip..."
$PYTHON_CMD -m pip install --upgrade pip --quiet 2>/dev/null || true

# Install dependencies
echo ""
echo "[3/6] Installing dependencies (this may take a few minutes)..."
$PYTHON_CMD -m pip install -r requirements.txt --quiet 2>/dev/null || {
    echo "[WARNING] Some packages may have failed. Trying individually..."
    $PYTHON_CMD -m pip install flask flask-cors ccxt pandas numpy requests --quiet 2>/dev/null || true
}

# Install optional packages
echo ""
echo "[4/6] Installing optional packages..."
$PYTHON_CMD -m pip install ta vaderSentiment feedparser termcolor colorama --quiet 2>/dev/null || true

# Make scripts executable
echo ""
echo "[5/6] Setting up scripts..."
chmod +x start_mtf.sh 2>/dev/null || true
chmod +x stop_mtf.sh 2>/dev/null || true

# Create desktop shortcut (Linux only)
if [ -d "$HOME/Desktop" ] && [ "$(uname)" != "Darwin" ]; then
    echo ""
    echo "[5b] Creating desktop shortcut..."
    
    cat > "$HOME/Desktop/MTF-Scanner.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=MTF Scanner
Comment=Multi-Timeframe Crypto Analysis Platform
Exec=$SCRIPT_DIR/start_mtf.sh
Icon=$SCRIPT_DIR/mtf_scanner.png
Terminal=true
Categories=Finance;Utility;
EOF
    chmod +x "$HOME/Desktop/MTF-Scanner.desktop" 2>/dev/null || true
    echo "       Desktop shortcut created!"
fi

# macOS: Create alias suggestion
if [ "$(uname)" == "Darwin" ]; then
    echo ""
    echo "[5b] macOS detected. To create a quick launcher, add this to ~/.zshrc:"
    echo "     alias mtf='cd $SCRIPT_DIR && ./start_mtf.sh'"
fi

# Verify installation
echo ""
echo "[6/6] Verifying installation..."
$PYTHON_CMD -c "import flask, ccxt, pandas, numpy, requests; print('       All core packages installed successfully!')" 2>/dev/null || {
    echo "[WARNING] Some packages may not be installed correctly."
    echo "          Try running: $PIP_CMD install -r requirements.txt"
}

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║              INSTALLATION COMPLETE!                      ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║                                                          ║"
echo "║  To start MTF Scanner:                                   ║"
echo "║    ./start_mtf.sh                                        ║"
echo "║                                                          ║"
echo "║  The scanner will open in your browser at:               ║"
echo "║    http://localhost:5000                                 ║"
echo "║                                                          ║"
echo "║  To stop the scanner:                                    ║"
echo "║    ./stop_mtf.sh  OR  Press Ctrl+C                       ║"
echo "║                                                          ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
