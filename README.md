# MTF Scanner v5.0

```
    ███╗   ███╗████████╗███████╗    ███████╗ ██████╗ █████╗ ███╗   ██╗███╗   ██╗███████╗██████╗ 
    ████╗ ████║╚══██╔══╝██╔════╝    ██╔════╝██╔════╝██╔══██╗████╗  ██║████╗  ██║██╔════╝██╔══██╗
    ██╔████╔██║   ██║   █████╗      ███████╗██║     ███████║██╔██╗ ██║██╔██╗ ██║█████╗  ██████╔╝
    ██║╚██╔╝██║   ██║   ██╔══╝      ╚════██║██║     ██╔══██║██║╚██╗██║██║╚██╗██║██╔══╝  ██╔══██╗
    ██║ ╚═╝ ██║   ██║   ██║         ███████║╚██████╗██║  ██║██║ ╚████║██║ ╚████║███████╗██║  ██║
    ╚═╝     ╚═╝   ╚═╝   ╚═╝         ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝
                            Multi-Timeframe Cryptocurrency Trading Scanner
```

![Version](https://img.shields.io/badge/Version-5.0-00f7ff) ![Python](https://img.shields.io/badge/Python-3.9+-blue) ![License](https://img.shields.io/badge/License-Proprietary-ff0055)

## 🚀 Professional Cryptocurrency Analysis Platform

MTF Scanner is a professional-grade cryptocurrency analysis platform that combines multi-timeframe technical analysis, sentiment analysis, order flow data, and AI-powered insights to identify high-probability trading opportunities.

---

## ✨ Features

### 📊 Technical Analysis
- **18+ Technical Indicators**: RSI, MACD, Bollinger Bands, Stochastic, ADX, OBV, VWAP, MFI, ATR, Williams %R, CCI, ROC, and more
- **Multi-Timeframe Analysis**: Simultaneous analysis across 5m, 15m, 1h, 4h, and 1d timeframes
- **Market Structure Detection**: Automatic HH/HL and LH/LL pattern recognition
- **Support/Resistance Levels**: Dynamic S/R calculation with Fibonacci extensions

### 🤖 AI-Powered Analysis
- **Smart Trade Summaries**: AI-generated analysis with confidence scoring
- **Critical Warning Detection**: Automatic identification of high-risk conditions
- **Direction-Aware Insights**: Context-sensitive recommendations for LONG/SHORT
- **Multi-TF Alignment Detection**: Confidence boosting when timeframes align

### 📈 Advanced Features
- **Real-Time Scanning**: SSE-powered live updates during scans
- **Custom Scoring Models**: Create and save your own indicator weightings
- **Trade Journal**: Track and analyze your trading performance
- **Backtesting Engine**: Historical performance validation
- **7 Color Themes**: 4 dark + 3 light themes

### 🔗 Exchange Support
- OKX (Default)
- Binance
- Bybit
- MEXC
- Kraken
- KuCoin

---

## 📦 Installation

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)
- Modern web browser (Chrome, Firefox, Edge, Safari)

### Quick Install

#### Windows
```batch
Double-click install.bat
```

#### Linux/macOS
```bash
chmod +x install.sh
./install.sh
```

### Manual Installation
```bash
pip install -r requirements.txt
```

---

## 🚀 Quick Start

### Windows
```batch
Double-click start_mtf.bat
```

### Linux/macOS
```bash
./start_mtf.sh
```

### Access the Scanner
Open your browser and navigate to:
```
http://localhost:5000
```

---

## 📁 File Structure

```
mtf_scanner_v5/
├── scanner_server_v5.py      # Main Flask server
├── mtf_scanner_v5.html       # Web interface
├── mtf_engine_v4.py          # Analysis engine
├── mtf_engine_v4_robust.py   # Robust analysis engine
├── advanced_backtesting.py   # Backtesting module
├── time_filter.py            # Trading hours filter
├── requirements.txt          # Python dependencies
├── install.bat / install.sh  # Installers
├── start_mtf.bat / .sh       # Startup scripts
├── stop_mtf.sh               # Stop script (Linux)
├── LICENSE                   # License agreement
├── README.md                 # This file
├── USER_GUIDE.md             # Detailed user guide
├── QUICK_REFERENCE.md        # Quick reference card
└── models/                   # Scoring model modules
```

---

## ⚙️ Configuration

### API Keys (Optional)
For enhanced data, add API keys in Settings:
- **CoinGlass**: Funding rates and Open Interest
- **CryptoPanic**: Enhanced news sentiment

---

## 🎨 Themes

| Dark Themes | Light Themes |
|-------------|--------------|
| Cyber Neon (Default) | Clean White |
| Midnight Blue | Soft Blue |
| Deep Purple | Warm Sand |
| Forest Dark | |

---

## ⚠️ Disclaimer

This software is for educational and informational purposes only. It is NOT financial advice. Trading cryptocurrencies involves substantial risk of loss. Always do your own research.

---

## 📄 License

**© 2025 MTF Scanner. All Rights Reserved.**

This software is proprietary. See [LICENSE](LICENSE) for details.
