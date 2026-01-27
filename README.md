# MTF Scanner v5.0

## Multi-Timeframe Cryptocurrency Analysis Platform

A professional-grade crypto trading scanner that analyzes multiple timeframes simultaneously to identify high-probability trading opportunities.

![MTF Scanner](mtf_scanner.png)

---

## 🚀 Features

### Core Analysis
- **Multi-Timeframe Analysis**: Scans 5m, 15m, 1H, 4H, and Daily timeframes
- **28+ Technical Indicators**: RSI, MACD, EMA, Bollinger Bands, Stochastic, ADX, and more
- **AI-Powered Scoring**: Weighted scoring system with customizable models
- **Real-Time Scanning**: SSE streaming for instant signal updates

### Trading Modes
- **Standard Mode**: Futures trading on major exchanges (OKX, Binance, Bybit, etc.)
- **🐸 Meme Coin Mode**: Specialized scanning for meme coins with:
  - Market Cap display
  - Liquidity tracking
  - 24H Volume
  - DexScreener integration
  - Support for 250+ meme coins

### Supported Exchanges
- OKX, Binance, Bybit, Gate.io, MEXC, KuCoin, Bitget, HTX

### Analysis Features
- Deep Technical Analysis (TA) screen
- Support & Resistance levels
- Fibonacci retracements
- Order book analysis
- Entry/Stop Loss/Take Profit calculations

---

## 📦 Installation

### Requirements
- Python 3.8 or higher
- Internet connection
- Modern web browser (Chrome, Firefox, Edge, Safari)

### Windows Installation
1. Extract all files to a folder (e.g., `C:\MTF-Scanner`)
2. Double-click `install.bat`
3. Wait for installation to complete
4. A desktop shortcut will be created automatically

### Linux/macOS Installation
```bash
# Extract files and navigate to folder
cd mtf_patched

# Make install script executable
chmod +x install.sh

# Run installation
./install.sh
```

---

## 🎮 Quick Start

### Starting the Scanner

**Windows:**
- Double-click the "MTF Scanner" desktop shortcut
- OR run `start_mtf.bat`

**Linux/macOS:**
```bash
./start_mtf.sh
```

The scanner will automatically open in your browser at `http://localhost:5000`

### Stopping the Scanner

**Windows:**
- Press `Ctrl+C` in the terminal window
- OR close the terminal window

**Linux/macOS:**
```bash
./stop_mtf.sh
# OR press Ctrl+C
```

---

## 📊 Using the Scanner

### Standard Scanning
1. Select an exchange from the dropdown
2. Choose a scoring model
3. Set minimum score threshold (60-80 recommended)
4. Click **⚡ SCAN ALL**
5. Click any signal to view detailed analysis

### Meme Coin Mode 🐸
1. Toggle **Meme Coin Mode** ON
2. Select **DexScreener (Direct DEX Data)** for DEX tokens
   - OR select a CEX (MEXC, Gate.io) for CEX-listed memes
3. Click **⚡ SCAN ALL**
4. View Market Cap, Liquidity, and Volume columns

### Quick Search
- Type any ticker (e.g., "BTC", "PEPE") in the search box
- Press Enter or click the search icon
- Instantly analyze any trading pair

---

## ⚙️ Configuration

### Scoring Models
- **MTF Engine v4**: Balanced multi-timeframe analysis
- **Momentum Hunter**: Focus on RSI/MACD signals
- **Trend Surfer**: EMA and trend-following
- **Meme Coin Hunter**: Optimized for volatile meme coins
- **Custom Models**: Create your own weighted combinations

### Settings
Click the ⚙️ Settings button to configure:
- Theme selection
- Default exchange
- API keys for external models
- Display preferences

---

## 📁 File Structure

```
mtf_patched/
├── scanner_server_v5.py    # Main server application
├── mtf_scanner_v5.html     # Web interface
├── mtf_engine_v4.py        # Analysis engine
├── models/                 # Scoring models
│   ├── registry.py
│   ├── base_model.py
│   └── ...
├── requirements.txt        # Python dependencies
├── install.bat/.sh         # Installation scripts
├── start_mtf.bat/.sh       # Start scripts
├── stop_mtf.sh             # Stop script (Linux/Mac)
└── README.md               # This file
```

---

## 🔧 Troubleshooting

### "Python not found"
- Install Python 3.8+ from [python.org](https://python.org)
- Windows: Check "Add Python to PATH" during installation

### "Module not found" errors
```bash
pip install -r requirements.txt
```

### Browser doesn't open automatically
- Manually navigate to `http://localhost:5000`

### Port 5000 already in use
- Close other applications using port 5000
- Or modify `scanner_server_v5.py` to use a different port

### Scan returns no results
- Lower the minimum score threshold
- Check your internet connection
- Verify the exchange is accessible

---

## 📄 License

This software is provided for educational and personal use. See LICENSE file for details.

---

## 🆘 Support

For issues or feature requests, please check the documentation or create an issue in the project repository.

---

**Happy Trading! 📈🚀**
