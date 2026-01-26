# MTF Scanner v5.0 - User Guide

```
    ███╗   ███╗████████╗███████╗    ███████╗ ██████╗ █████╗ ███╗   ██╗███╗   ██╗███████╗██████╗ 
    ████╗ ████║╚══██╔══╝██╔════╝    ██╔════╝██╔════╝██╔══██╗████╗  ██║████╗  ██║██╔════╝██╔══██╗
    ██╔████╔██║   ██║   █████╗      ███████╗██║     ███████║██╔██╗ ██║██╔██╗ ██║█████╗  ██████╔╝
    ██║╚██╔╝██║   ██║   ██╔══╝      ╚════██║██║     ██╔══██║██║╚██╗██║██║╚██╗██║██╔══╝  ██╔══██╗
    ██║ ╚═╝ ██║   ██║   ██║         ███████║╚██████╗██║  ██║██║ ╚████║██║ ╚████║███████╗██║  ██║
    ╚═╝     ╚═╝   ╚═╝   ╚═╝         ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝
```

## Complete User Guide

---

## Table of Contents

1. [Getting Started](#1-getting-started)
2. [Interface Overview](#2-interface-overview)
3. [Running a Scan](#3-running-a-scan)
4. [Understanding Signals](#4-understanding-signals)
5. [Technical Analysis Screen](#5-technical-analysis-screen)
6. [AI Analysis](#6-ai-analysis)
7. [Custom Scoring Models](#7-custom-scoring-models)
8. [Trade Journal](#8-trade-journal)
9. [Settings & Themes](#9-settings--themes)
10. [Advanced Features](#10-advanced-features)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Getting Started

### Installation

#### Windows
1. Extract the zip file to your desired location
2. Double-click `install.bat` to install dependencies
3. Double-click `start_mtf.bat` to launch the scanner
4. Open http://localhost:5000 in your browser

#### Linux/macOS
```bash
# Make scripts executable
chmod +x install.sh start_mtf.sh stop_mtf.sh

# Install dependencies
./install.sh

# Start the scanner
./start_mtf.sh

# Stop the scanner
./stop_mtf.sh
```

### First Launch
When you first open the scanner:
1. The interface loads with default settings
2. Market data (BTC, ETH, SOL) updates automatically
3. Click **🔍 Start Scan** to begin scanning for opportunities

---

## 2. Interface Overview

### Sidebar (Left Panel)

#### Exchange Selection
- Choose from: OKX, Binance, Bybit, MEXC, Kraken, KuCoin
- Default: OKX (best liquidity for most pairs)

#### Scoring Model
- Select the analysis model to use
- Click **ℹ️ Info** for model details
- Click **✨ Create** to make custom models
- Click **🔑 Keys** to add API keys

#### Min Score
- Filter signals by minimum score (0-80)
- Higher = fewer but stronger signals

#### Workers
- Number of parallel analysis threads
- More workers = faster scans

#### Toggle Filters
- **Futures Only**: Show only perpetual contracts
- **Time Filter**: Filter by optimal trading hours
- **Backtest Mode**: Validate signals with historical data

### Header Bar

#### Market Ticker
- Live BTC, ETH, SOL prices
- Click any ticker for instant deep analysis

#### Search Box
- Enter any ticker (e.g., "DOGE" or "DOGE/USDT")
- Press Enter or click 🔍 to analyze

#### Buttons
- **📓 Journal**: Open trade journal
- **💜 Donate**: Support development
- **⚙️ Settings**: Configuration options

### Main Content Area

#### Direction Tabs
- **🟢 Long Opportunities**: Bullish signals
- **🔴 Short Opportunities**: Bearish signals

#### Timeframe Filters
- **⚡ Scalp**: Quick trades (minutes to hours)
- **📊 Day**: Intraday trades
- **📈 Swing**: Multi-day positions

#### Signal Table
Columns:
- **#**: Rank by score
- **Symbol**: Trading pair
- **Price**: Current price
- **24H**: 24-hour change percentage
- **Score**: Signal strength (0-100)
- **Type**: Trade timeframe
- **Entry**: Suggested entry price
- **SL**: Stop loss level
- **TP1/TP2**: Take profit targets
- **R:R**: Risk/Reward ratio
- **Actions**: Quick action buttons

---

## 3. Running a Scan

### Start a Scan
1. Configure your settings in the sidebar
2. Click **🔍 Start Scan**
3. Watch the progress bar fill
4. Signals appear in real-time as they're found

### Scan Progress
- Progress bar shows completion percentage
- Status text shows current action
- Signals populate the table as they're analyzed

### Stop a Scan
- Click **⏹️ Stop** to cancel mid-scan
- Already-found signals remain in the table

### Quick Analysis
- Click any market ticker (BTC, ETH, SOL) in the header
- Use the search box to analyze any specific pair
- The TA screen opens automatically with results

---

## 4. Understanding Signals

### Score (0-100)
| Range | Quality | Recommendation |
|-------|---------|----------------|
| 80-100 | Excellent | High conviction trade |
| 70-79 | Good | Standard position size |
| 60-69 | Moderate | Reduced size recommended |
| 50-59 | Weak | Small position or skip |
| <50 | Poor | Not recommended |

### Direction
- **LONG** 🟢: Expecting price to rise
- **SHORT** 🔴: Expecting price to fall

### Trade Type
- **SCALP ⚡**: Quick trades, tight stops
- **DAY 📊**: Intraday positions
- **SWING 📈**: Multi-day holds

### Risk/Reward (R:R)
- Shows potential reward vs risk
- 2:1 means $2 profit potential for every $1 risked
- Higher is better, aim for 2:1 minimum

---

## 5. Technical Analysis Screen

### Opening the TA Screen
- Click any row in the signal table
- Click the **📊 Chart** button
- Search for a ticker in the header

### TA Screen Sections

#### Header
- Symbol and price
- Direction and score
- Market structure (HH/HL or LH/LL)
- Quick links to exchanges

#### AI Trade Analysis
- Comprehensive AI-generated summary
- Supporting and opposing factors
- Critical warnings (red box)
- Confidence score with verdict

#### Indicator Dashboard
- All 18+ indicators with scores
- Color-coded: Green (bullish), Red (bearish)
- Click any indicator to expand details

#### Indicator Details (Expanded)
- Current value across all timeframes
- Educational information
- AI Analysis with actionable insights
- Historical probability statistics

#### Execution Panel
- Entry, Stop Loss, TP1, TP2 levels
- Risk calculator
- Leverage selector
- One-click copy for exchange

#### Backtest Results
- Historical win rate
- Profit factor
- Sample size and drawdown

---

## 6. AI Analysis

### AI Trade Summary
Located at the top of the TA screen, includes:

#### Supporting Factors (Green)
Indicators that support the trade direction:
- Lists each favorable indicator
- Shows indicator weight in the model
- Explains why it's bullish/bearish

#### Critical Warnings (Red Box)
High-risk conditions that oppose the trade:
- Extreme RSI (overbought/oversold against direction)
- Counter-trend structure (trading against HH/HL or LH/LL)
- Dangerous funding rates
- Low liquidity warnings

#### Caution Factors (Orange)
Minor concerns to be aware of:
- Mixed signals
- Low volume
- Sentiment divergence

#### Verdict
Final recommendation:
- ⛔ HIGH RISK - Multiple critical warnings
- ⚠️ ELEVATED RISK - Some concerns
- ✅ HIGH CONVICTION - Strong setup
- 🟢 FAVORABLE - Good setup
- 🟡 MODERATE - Mixed signals
- 🟠 WEAK - Limited support

### Individual Indicator AI
Each indicator has its own AI analysis when expanded:
- Context-aware interpretation
- Historical probability statistics
- Multi-timeframe alignment check
- Actionable recommendations

---

## 7. Custom Scoring Models

### Creating a Model
1. Click **✨ Create** in the sidebar
2. Enter a name for your model
3. Adjust indicator weights (0-100%)
4. Weights should sum to approximately 100%
5. Click **💾 Save Model**

### Indicator Categories

#### Trend Indicators
- EMA Alignment
- ADX (Trend Strength)
- Market Structure

#### Momentum Indicators
- RSI
- MACD
- Stochastic
- Williams %R
- CCI
- ROC

#### Volume Indicators
- Volume
- OBV
- MFI
- VWAP

#### Volatility Indicators
- Bollinger Bands
- ATR

#### External Data
- Sentiment
- Alpha (vs BTC)
- Order Flow
- Funding Rate
- Open Interest

### Using Custom Models
1. Select your model from the dropdown
2. Run a scan - signals use your weights
3. TA screen highlights weighted indicators

### Managing Models
- Models save to browser localStorage
- Sync to server for cross-device use
- Delete unused models from the model list

---

## 8. Trade Journal

### Accessing the Journal
Click **📓 Journal** in the header

### Recording Trades
1. From any TA screen, click **📝 Log Trade**
2. Fill in entry details
3. Update with exit when closing

### Journal Features
- Total trades count
- Win rate percentage
- Profit factor
- Total P&L
- Average win/loss
- Trade history table

### Analyzing Performance
- Filter by date range
- Sort by any column
- Identify patterns in wins/losses
- Track performance over time

---

## 9. Settings & Themes

### Accessing Settings
Click **⚙️ Settings** in the header

### Theme Selection
7 themes available:

**Dark Themes:**
- Cyber Neon (default) - Cyan/Magenta neon
- Midnight Blue - Professional blue
- Deep Purple - Purple aesthetic
- Forest Dark - Green nature theme

**Light Themes:**
- Clean White - Minimal white
- Soft Blue - Easy on eyes
- Warm Sand - Cream/brown tones

### General Settings
- Sound Alerts: Audio notifications
- Auto-refresh: Market data updates

### Trading Defaults
- Default Risk: $ per trade
- Default Leverage: 1x-20x
- TP/SL Method: ATR, Percentage, or Fibonacci

### API Keys
Optional keys for enhanced data:
- CoinGlass: Better funding/OI data
- CryptoPanic: News sentiment

---

## 10. Advanced Features

### Time Filter
Filters trades based on optimal trading hours:
- Avoids dead zones (2am-6am UTC)
- Optional weekend filtering
- Considers liquidity levels by session

### Backtest Mode
When enabled:
- Each signal runs historical backtest
- Shows win rate and profit factor
- Helps validate signal quality
- May slow down scans

### Multi-Exchange Scanning
- Different exchanges have different pairs
- OKX: Most comprehensive
- Binance: Most liquid
- Switch based on your trading platform

### Keyboard Shortcuts
- `Enter` in search: Analyze ticker
- `Escape`: Close modals
- Click table row: Open TA screen

---

## 11. Troubleshooting

### Scanner Won't Start

**Windows:**
```batch
# Check Python
python --version

# Should be 3.9+. If not, install Python 3.9+

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

**Linux:**
```bash
# Check if server is running
ps aux | grep scanner_server

# Check port availability
lsof -i :5000

# Kill existing process
./stop_mtf.sh
```

### No Signals Found
1. Lower minimum score threshold
2. Disable time filter
3. Try a different exchange
4. Check internet connection

### Slow Scans
1. Reduce number of workers
2. Disable backtest mode
3. Increase minimum score (fewer signals)
4. Use cached data when available

### Connection Errors
- Check internet connection
- Some exchanges block certain regions
- Try a VPN if exchange is restricted
- Switch to a different exchange

### Display Issues
- Clear browser cache
- Try a different browser
- Reset theme to default
- Check browser zoom level (100%)

### Data Seems Wrong
- Refresh market data
- Clear the scan and rescan
- Check if exchange is having issues
- Verify on TradingView for comparison

---

## Quick Tips

1. **Start with defaults** - The default model works well for most users
2. **Use higher scores** - 70+ scores have better success rates
3. **Check multiple timeframes** - Alignment increases probability
4. **Respect critical warnings** - Red box warnings are serious
5. **Journal your trades** - Track performance to improve
6. **Backtest new models** - Validate before using real money
7. **Don't overtrade** - Quality over quantity

---

## Support

For issues, feature requests, or questions, please contact the developer.

**© 2025 MTF Scanner. All Rights Reserved.**
