# MTF Scanner v5.0 - User Guide

## Table of Contents
1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Getting Started](#getting-started)
4. [Standard Mode](#standard-mode)
5. [Meme Coin Mode](#meme-coin-mode)
6. [Technical Analysis Screen](#technical-analysis-screen)
7. [Scoring Models](#scoring-models)
8. [Creating Custom Models](#creating-custom-models)
9. [Settings & Configuration](#settings--configuration)
10. [Troubleshooting](#troubleshooting)

---

## Introduction

MTF Scanner v5.0 is a professional multi-timeframe cryptocurrency analysis platform. It scans multiple exchanges and timeframes simultaneously to identify high-probability trading opportunities using technical indicators and AI-powered scoring.

### Key Features
- Real-time multi-timeframe analysis (5m, 15m, 1H, 4H, Daily)
- 28+ technical indicators
- Support for 8+ major exchanges
- Meme coin mode with DexScreener integration
- Customizable scoring models
- Deep technical analysis screen

---

## Installation

### System Requirements
- **Operating System**: Windows 10/11, macOS 10.14+, Linux
- **Python**: Version 3.8 or higher
- **RAM**: 4GB minimum (8GB recommended)
- **Internet**: Stable broadband connection
- **Browser**: Chrome, Firefox, Edge, or Safari (latest version)

### Windows Installation

1. **Extract Files**: Unzip the package to a folder (e.g., `C:\MTF-Scanner`)

2. **Run Installer**: Double-click `install.bat`
   - This will install all required Python packages
   - A desktop shortcut will be created automatically

3. **Verify Installation**: The installer will confirm all packages are installed

### Linux/macOS Installation

```bash
# Navigate to the extracted folder
cd mtf_patched

# Make scripts executable
chmod +x install.sh start_mtf.sh stop_mtf.sh

# Run installation
./install.sh
```

---

## Getting Started

### Starting the Scanner

**Windows:**
- Double-click the "MTF Scanner" desktop shortcut
- OR double-click `start_mtf.bat`

**Linux/macOS:**
```bash
./start_mtf.sh
```

The scanner will:
1. Start the backend server
2. Automatically open your browser to `http://localhost:5000`

### Interface Overview

```
┌─────────────────────────────────────────────────────────────────┐
│  [BTC $88,000]  [ETH $2,900]  [SOL $124]         [Settings]     │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  │                                                │
│  │ SCAN ALL │  │  [LONG (12)]  [SHORT (8)]    Scalp Day Swing   │
│  └──────────┘  │                                                │
│                │  ┌─────────────────────────────────────────┐   │
│  Exchange:     │  │ #  Symbol   Price    24H   Score  Type  │   │
│  [OKX     ▼]  │  │ 1  BTC/USDT $88,000  +2%   85    SWING │   │
│                │  │ 2  ETH/USDT $2,900   +1%   78    DAY   │   │
│  Model:        │  │ 3  SOL/USDT $124     +3%   72    SCALP │   │
│  [MTF v4  ▼]  │  └─────────────────────────────────────────┘   │
│                │                                                │
│  Min Score:    │                                                │
│  [60      ▼]  │                                                │
└─────────────────────────────────────────────────────────────────┘
```

---

## Standard Mode

Standard mode is designed for futures trading on major exchanges.

### Running a Scan

1. **Select Exchange**: Choose from OKX, Binance, Bybit, Gate.io, MEXC, KuCoin, Bitget, or HTX

2. **Choose Model**: Select a scoring model (MTF Engine v4 is recommended for beginners)

3. **Set Minimum Score**: 
   - 60 = More signals, lower quality
   - 70 = Balanced
   - 80 = Fewer signals, higher quality

4. **Click SCAN ALL**: The scanner will analyze all available trading pairs

5. **Review Results**: Signals appear in real-time, sorted by score

### Understanding Results

| Column | Description |
|--------|-------------|
| # | Rank by score |
| Symbol | Trading pair (e.g., BTC/USDT) |
| Price | Current price |
| 24H | 24-hour price change |
| Score | Signal quality (0-100) |
| Type | Trade type: SCALP, DAY, or SWING |
| Entry | Suggested entry price |
| Stop Loss | Suggested stop loss |
| TP1/TP2 | Take profit targets |
| Regime | Market condition |

### Filtering Results

- **Direction**: Click LONG or SHORT tab
- **Trade Type**: Click Scalp, Day, or Swing buttons
- **Sorting**: Click any column header to sort

---

## Meme Coin Mode

Meme Coin Mode is optimized for scanning volatile meme cryptocurrencies.

### Enabling Meme Mode

1. Toggle **Meme Coin Mode** ON in the left panel
2. The interface will show meme-specific options

### Data Sources

| Source | Description | Best For |
|--------|-------------|----------|
| DexScreener | Direct DEX pool data | New/trending memes |
| MEXC | CEX spot markets | Established memes |
| Gate.io | CEX spot markets | Alternative listing |

### Meme Mode Table Columns

| Column | Description |
|--------|-------------|
| Price | Current token price |
| MCap | Market capitalization (e.g., 1.5B, 250M, 45K) |
| 24H | 24-hour price change |
| Score | Signal quality |
| Type | Trade type |
| Liq | Pool liquidity |
| Vol 24H | 24-hour trading volume |
| Trend | Market trend/regime |

### Tips for Meme Trading

1. **Higher liquidity = Safer**: Look for Liq > $100K
2. **Volume matters**: High Vol 24H indicates active trading
3. **Check MCap**: Very low MCap (<$1M) = higher risk
4. **Use DexScreener link**: Click the DEX icon to verify on DexScreener

---

## Technical Analysis Screen

Click any signal row to open the detailed TA screen.

### Sections

#### AI Analysis Summary
- Trade rationale generated by AI
- Confidence level (%)
- Key factors supporting the signal
- Actionable insights

#### Technical Indicators
Each indicator shows:
- Current value
- Weight in the model (%)
- Signal (BULLISH/BEARISH/NEUTRAL)
- Multi-timeframe breakdown (5m, 15m, 1H, 4H, 1D)

**Available Indicators:**
- EMA Trend (9/21/55)
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- Bollinger Bands
- Stochastic Oscillator
- ADX (Average Directional Index)
- ATR (Average True Range)
- OBV (On-Balance Volume)
- MFI (Money Flow Index)
- Williams %R
- CCI (Commodity Channel Index)
- ROC (Rate of Change)
- And more...

#### Support & Resistance
- Key support levels
- Key resistance levels
- Current price position

#### Order Book Analysis
- Bid/Ask ratio
- Buy/Sell wall detection
- Order book imbalance

#### Fibonacci Levels
- Retracement levels (23.6%, 38.2%, 50%, 61.8%)
- Extension levels (127.2%, 161.8%)

#### Entry Levels
- Suggested Entry
- Stop Loss
- Take Profit 1
- Take Profit 2
- Risk/Reward ratio

---

## Scoring Models

### Built-in Models

| Model | Description | Best For |
|-------|-------------|----------|
| **MTF Engine v4** | Balanced multi-timeframe analysis | General trading |
| **Momentum Hunter** | RSI, MACD, Stochastic focused | Quick moves |
| **Trend Surfer** | EMA, ADX, trend indicators | Trend following |
| **Scalping Pro** | Short timeframe weighted | Scalping |
| **Structure Master** | S/R, Fibonacci focused | Breakout trading |
| **Meme Coin Hunter** | Volatility optimized | Meme coins |

### Model Weights

Each model assigns weights to indicators:
- Higher weight = More influence on final score
- Weights sum to 100%
- Unused indicators have 0% weight

---

## Creating Custom Models

### Steps to Create a Model

1. Click **Create** button in the Scoring Model section
2. Enter a model name
3. Adjust indicator weights using sliders
4. Click **Save Model**

### Weight Guidelines

| Focus | High Weight Indicators |
|-------|----------------------|
| Momentum | RSI, MACD, Stochastic |
| Trend | EMA, ADX, ROC |
| Volatility | ATR, Bollinger Bands |
| Volume | OBV, MFI, Volume |
| Reversal | RSI (oversold/bought), Stochastic |

---

## Settings & Configuration

### Accessing Settings
Click the ⚙️ **Settings** button in the top-right corner.

### Available Settings

| Setting | Options |
|---------|---------|
| Theme | Cyber Neon, Midnight Blue, Terminal Green, etc. |
| Default Exchange | Set your preferred exchange |
| API Keys | Configure keys for external models |
| Indicator Brightness | Adjust TA screen readability |

### API Keys

Some advanced models require API keys:
- **CoinGecko**: Market data
- **LunarCrush**: Social sentiment
- **Glassnode**: On-chain data

---

## Troubleshooting

### Common Issues

#### Scanner won't start
```
Error: Python not found
```
**Solution**: Install Python 3.8+ from python.org. On Windows, check "Add Python to PATH".

#### No signals found
**Solutions**:
1. Lower minimum score to 50-60
2. Check internet connection
3. Try a different exchange
4. Verify the exchange is not under maintenance

#### Browser doesn't open
**Solution**: Manually navigate to `http://localhost:5000`

#### Port 5000 in use
**Solution**: 
- Close other applications using port 5000
- OR edit `scanner_server_v5.py` and change `port=5000` to another port

#### Slow scanning
**Solutions**:
1. Reduce workers to 10
2. Use a faster exchange (OKX recommended)
3. Check your internet connection

#### Market cap not showing
**Explanation**: Some CEX-only tokens don't have DexScreener data. This is normal for newer or less popular tokens.

### Getting Help

1. Check this User Guide
2. Review QUICK_REFERENCE.md
3. Check the console for error messages
4. Restart the scanner

---

## Appendix: Indicator Reference

### RSI (Relative Strength Index)
- Range: 0-100
- Overbought: >70
- Oversold: <30
- Neutral: 30-70

### MACD
- Bullish: MACD > Signal line
- Bearish: MACD < Signal line
- Strong: Histogram increasing

### EMA Trend
- Bullish: Price > EMA9 > EMA21 > EMA55
- Bearish: Price < EMA9 < EMA21 < EMA55

### ADX
- Strong trend: >25
- Very strong: >50
- Weak/No trend: <20

### Bollinger Bands
- Upper band touch: Overbought
- Lower band touch: Oversold
- Squeeze: Low volatility, breakout incoming

---

**Happy Trading! 📈🚀**

*Remember: This tool is for analysis only. Always do your own research and manage risk appropriately.*
