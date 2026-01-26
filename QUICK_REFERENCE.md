# MTF Scanner v5.0 - Quick Reference Card

```
╔══════════════════════════════════════════════════════════════════════════════╗
║                        MTF SCANNER QUICK REFERENCE                           ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

## 🚀 Quick Start

| Action | How |
|--------|-----|
| Start Server (Windows) | Double-click `start_mtf.bat` |
| Start Server (Linux) | `./start_mtf.sh` |
| Stop Server (Linux) | `./stop_mtf.sh` |
| Access Scanner | http://localhost:5000 |

---

## 📊 Score Interpretation

| Score | Quality | Action |
|-------|---------|--------|
| **80-100** | 🟢 Excellent | Full position |
| **70-79** | 🟢 Good | Standard position |
| **60-69** | 🟡 Moderate | Reduced position |
| **50-59** | 🟠 Weak | Small or skip |
| **<50** | 🔴 Poor | Skip |

---

## 🎯 Signal Types

| Type | Icon | Timeframe | Hold Time |
|------|------|-----------|-----------|
| Scalp | ⚡ | 5m-15m | Minutes-Hours |
| Day | 📊 | 1h-4h | Hours-1 Day |
| Swing | 📈 | 4h-1d | Days-Weeks |

---

## 📈 Key Indicators

### Momentum
| Indicator | Bullish | Bearish |
|-----------|---------|---------|
| RSI | < 30 (oversold) | > 70 (overbought) |
| MACD | Bullish cross | Bearish cross |
| Stochastic | < 20 | > 80 |

### Trend
| Indicator | Bullish | Bearish |
|-----------|---------|---------|
| EMA | Price above EMAs | Price below EMAs |
| ADX > 25 | Strong trend | Strong trend |
| Structure | HH + HL | LH + LL |

### Volume
| Indicator | Bullish | Bearish |
|-----------|---------|---------|
| Volume | Rising + Up | Rising + Down |
| OBV | Accumulation | Distribution |
| MFI | < 20 | > 80 |

---

## ⚠️ Warning Signals

| Warning | Meaning | Action |
|---------|---------|--------|
| 🚨 RSI Extreme | Overbought/Oversold against trade | Reduce size |
| 🚨 Counter-Trend | Trading against structure | Avoid or tight SL |
| 🚨 High Funding | Crowded trade | Wait for reset |
| ⚠️ Low Volume | Weak conviction | Smaller position |
| ⚠️ Low ADX | Choppy market | Avoid or scalp only |

---

## 🎨 Themes

### Dark
- `Cyber Neon` - Default cyan/magenta
- `Midnight Blue` - Professional
- `Deep Purple` - Purple aesthetic
- `Forest Dark` - Green nature

### Light
- `Clean White` - Minimal
- `Soft Blue` - Easy reading
- `Warm Sand` - Cream tones

---

## ⌨️ Quick Actions

| Action | Location |
|--------|----------|
| Search ticker | Header search box |
| Quick TA | Click market ticker (BTC/ETH/SOL) |
| Open TA | Click signal row |
| Start scan | 🔍 Start Scan button |
| Stop scan | ⏹️ Stop button |
| Journal | 📓 Journal button |
| Settings | ⚙️ Settings button |

---

## 🔧 Sidebar Controls

```
┌─────────────────────┐
│ Exchange: OKX ▼     │  ← Select exchange
├─────────────────────┤
│ Model: MTF v4 ▼     │  ← Scoring model
│ [Info][Create][Keys]│
├─────────────────────┤
│ Min Score: 60 ▼     │  ← Filter threshold
│ Workers: 15 ▼       │  ← Parallel threads
├─────────────────────┤
│ ○ Futures Only      │  ← Perps only
│ ○ Time Filter       │  ← Trading hours
│ ○ Backtest Mode     │  ← Historical check
├─────────────────────┤
│ [🔍 Start Scan]     │
└─────────────────────┘
```

---

## 📐 Risk Management

### Position Sizing Formula
```
Position Size = Risk Amount / (Entry - Stop Loss)
```

### Recommended R:R Ratios
| Trade Type | Minimum R:R |
|------------|-------------|
| Scalp | 1.5:1 |
| Day | 2:1 |
| Swing | 2.5:1 |

---

## 🔗 Exchange Chart Links

From TA screen, click any exchange button:
- 📈 TradingView
- 🟡 Binance
- 🔵 OKX
- ⬜ Bybit
- 🟢 MEXC

---

## 💡 Pro Tips

1. **Higher scores = better signals** (aim for 70+)
2. **Check critical warnings** before entering
3. **Multi-TF alignment** increases probability
4. **Journal every trade** to track performance
5. **Use backtest mode** to validate new models
6. **Respect stop losses** - they protect capital

---

## 🆘 Common Fixes

| Problem | Solution |
|---------|----------|
| No signals | Lower min score, disable time filter |
| Slow scan | Reduce workers, disable backtest |
| Won't start | Check Python 3.9+, reinstall deps |
| Connection error | Check internet, try different exchange |

---

## 📞 Quick Commands

### Windows
```batch
install.bat          # Install dependencies
start_mtf.bat        # Start server (background)
```

### Linux/macOS
```bash
./install.sh         # Install dependencies
./start_mtf.sh       # Start server (background)
./stop_mtf.sh        # Stop server
```

---

**© 2025 MTF Scanner. All Rights Reserved.**
