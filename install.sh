#!/bin/bash
# ============================================================================
# MTF Scanner v5.0 - Linux/macOS Installation Script
# ============================================================================

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo -e "${CYAN}"
echo "  ███╗   ███╗████████╗███████╗    ███████╗ ██████╗ █████╗ ███╗   ██╗███╗   ██╗███████╗██████╗ "
echo "  ████╗ ████║╚══██╔══╝██╔════╝    ██╔════╝██╔════╝██╔══██╗████╗  ██║████╗  ██║██╔════╝██╔══██╗"
echo "  ██╔████╔██║   ██║   █████╗      ███████╗██║     ███████║██╔██╗ ██║██╔██╗ ██║█████╗  ██████╔╝"
echo "  ██║╚██╔╝██║   ██║   ██╔══╝      ╚════██║██║     ██╔══██║██║╚██╗██║██║╚██╗██║██╔══╝  ██╔══██╗"
echo "  ██║ ╚═╝ ██║   ██║   ██║         ███████║╚██████╗██║  ██║██║ ╚████║██║ ╚████║███████╗██║  ██║"
echo "  ╚═╝     ╚═╝   ╚═╝   ╚═╝         ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝"
echo -e "${NC}"
echo "                              Installation Script v5.0"
echo ""
echo "============================================================================"

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check Python
echo -e "${GREEN}[1/5]${NC} Checking Python installation..."

if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
    PIP_CMD="pip3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
    PIP_CMD="pip"
else
    echo -e "${RED}[ERROR]${NC} Python is not installed"
    echo ""
    echo "Please install Python 3.9+ from:"
    echo "  - https://www.python.org/downloads/"
    echo "  - Or use your package manager:"
    echo "    Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "    macOS: brew install python3"
    echo "    Fedora: sudo dnf install python3 python3-pip"
    exit 1
fi

# Check Python version
PYTHON_VERSION=$($PYTHON_CMD -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PYTHON_MAJOR=$($PYTHON_CMD -c 'import sys; print(sys.version_info.major)')
PYTHON_MINOR=$($PYTHON_CMD -c 'import sys; print(sys.version_info.minor)')

echo -e "${GREEN}[✓]${NC} Found Python $PYTHON_VERSION"

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    echo -e "${YELLOW}[WARNING]${NC} Python 3.9+ is recommended. You have $PYTHON_VERSION"
    echo "Some features may not work correctly."
fi

# Check pip
echo -e "${GREEN}[2/5]${NC} Checking pip installation..."

if ! command -v $PIP_CMD &> /dev/null; then
    echo -e "${YELLOW}[WARNING]${NC} pip not found, trying python -m pip..."
    PIP_CMD="$PYTHON_CMD -m pip"
fi

# Upgrade pip
echo -e "${GREEN}[*]${NC} Upgrading pip..."
$PIP_CMD install --upgrade pip --quiet

# Install dependencies
echo ""
echo -e "${GREEN}[3/5]${NC} Installing dependencies..."
echo "This may take a few minutes..."
echo ""

$PIP_CMD install -r requirements.txt --quiet

if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR]${NC} Failed to install some dependencies"
    echo "Trying with --user flag..."
    $PIP_CMD install -r requirements.txt --user
fi

# Make scripts executable
echo ""
echo -e "${GREEN}[4/5]${NC} Setting up scripts..."

chmod +x start_mtf.sh 2>/dev/null
chmod +x stop_mtf.sh 2>/dev/null
chmod +x install.sh 2>/dev/null

echo -e "${GREEN}[✓]${NC} Scripts are now executable"

# Create desktop shortcut
echo ""
echo -e "${GREEN}[5/5]${NC} Creating desktop shortcut..."

# Detect desktop environment
DESKTOP_DIR=""
if [ -d "$HOME/Desktop" ]; then
    DESKTOP_DIR="$HOME/Desktop"
elif [ -d "$HOME/Schreibtisch" ]; then
    DESKTOP_DIR="$HOME/Schreibtisch"  # German
elif [ -d "$HOME/Bureau" ]; then
    DESKTOP_DIR="$HOME/Bureau"  # French
elif [ -d "$HOME/Escritorio" ]; then
    DESKTOP_DIR="$HOME/Escritorio"  # Spanish
fi

# Also create in ~/.local/share/applications for app menu
APPLICATIONS_DIR="$HOME/.local/share/applications"
mkdir -p "$APPLICATIONS_DIR" 2>/dev/null

# Create .desktop file content
DESKTOP_CONTENT="[Desktop Entry]
Version=1.0
Type=Application
Name=MTF Scanner
Comment=Multi-Timeframe Cryptocurrency Analysis Platform
Exec=$SCRIPT_DIR/start_mtf.sh
Icon=$SCRIPT_DIR/mtf_scanner.png
Path=$SCRIPT_DIR
Terminal=false
Categories=Finance;Network;
StartupNotify=true
"

# Create desktop shortcut
if [ -n "$DESKTOP_DIR" ]; then
    echo "$DESKTOP_CONTENT" > "$DESKTOP_DIR/MTF-Scanner.desktop"
    chmod +x "$DESKTOP_DIR/MTF-Scanner.desktop" 2>/dev/null
    # Mark as trusted (for some desktop environments)
    gio set "$DESKTOP_DIR/MTF-Scanner.desktop" metadata::trusted true 2>/dev/null
    echo -e "${GREEN}[✓]${NC} Desktop shortcut created: MTF-Scanner"
else
    echo -e "${YELLOW}[WARNING]${NC} Could not find Desktop folder"
fi

# Create application menu entry
echo "$DESKTOP_CONTENT" > "$APPLICATIONS_DIR/mtf-scanner.desktop"
chmod +x "$APPLICATIONS_DIR/mtf-scanner.desktop" 2>/dev/null
echo -e "${GREEN}[✓]${NC} Application menu entry created"

# Update desktop database
update-desktop-database "$APPLICATIONS_DIR" 2>/dev/null

# Verify installation
echo ""
echo "============================================================================"
echo -e "${GREEN}[SUCCESS]${NC} Installation complete!"
echo "============================================================================"
echo ""
echo "Quick Start:"
echo -e "  ${CYAN}Click 'MTF Scanner' on your Desktop${NC}"
echo -e "  ${CYAN}Or run: ./start_mtf.sh${NC}"
echo ""
echo "Stop Server:"
echo -e "  ${CYAN}./stop_mtf.sh${NC}"
echo ""
echo "Access the scanner at:"
echo -e "  ${CYAN}http://localhost:5000${NC}"
echo ""
echo "============================================================================"
echo ""

read -p "Start MTF Scanner now? [Y/n] " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
    ./start_mtf.sh
fi
