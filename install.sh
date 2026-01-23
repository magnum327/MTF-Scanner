#!/bin/bash

# MTF CRYPTO SCANNER v4.1 - Installation Script
# ===============================================
# Installs all required dependencies for the scanner

echo "======================================================================"
echo "MTF CRYPTO SCANNER v4.1 - Installation"
echo "======================================================================"
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed!"
    echo "Please install Python 3.8 or higher and try again"
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"
echo ""

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed!"
    echo "Please install pip3 and try again"
    exit 1
fi

echo "✅ pip3 found: $(pip3 --version)"
echo ""

# Create virtual environment (optional but recommended)
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "✅ Virtual environment activated"
elif [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
    echo "✅ Virtual environment activated"
else
    echo "⚠️  Could not find virtual environment activation script"
    echo "Continuing with system Python..."
fi

echo ""
echo "📦 Installing required packages..."
echo ""

# Upgrade pip
pip install --upgrade pip

# Install core dependencies
echo "Installing Flask and Flask-CORS..."
pip install flask flask-cors

echo "Installing CCXT (crypto exchange library)..."
pip install ccxt

echo "Installing pandas and numpy..."
pip install pandas numpy

echo "Installing scipy (for signal processing)..."
pip install scipy

echo "Installing vaderSentiment (sentiment analysis)..."
pip install vaderSentiment

echo "Installing feedparser (RSS feeds)..."
pip install feedparser

echo "Installing termcolor (colored terminal output)..."
pip install termcolor

# Install optional but recommended packages
echo ""
echo "Installing optional packages..."
pip install requests python-dotenv

echo ""
echo "======================================================================"
echo "✅ Installation Complete!"
echo "======================================================================"
echo ""
echo "All dependencies have been installed successfully."
echo ""
echo "Next steps:"
echo "  1. Run './start_scanner.sh' to start the scanner"
echo "  2. Open your browser to http://localhost:8000"
echo ""
echo "======================================================================"
