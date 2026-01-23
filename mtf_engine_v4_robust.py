"""
MTF CRYPTO SCANNER v4.2 - TRULY ROBUST ENGINE
==============================================
VERSION: 4.2.1 (2026-01-22)

FIXES: Tokens were being skipped even with min_score=0 due to:
  1. Data fetch failures returning None
  2. Missing timeframe data returning None
  3. Exceptions during analysis returning None

CHANGES:
  - fetch_ticker_data: Returns partial data instead of None
  - analyze_ticker: NEVER returns None, always returns a score
  - All failures become heavy penalties, not skips
  - Better logging to see what's happening
  - Added S/R levels, Fibonacci, Order book walls
"""

ENGINE_VERSION = "4.2.4"

import time
import datetime
import pandas as pd
import numpy as np
import ccxt
import feedparser
import concurrent.futures
import logging
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from scipy.signal import argrelextrema
from termcolor import colored

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Log version on import
logger.info(f"🚀 MTF Engine v{ENGINE_VERSION} loaded")

# Import advanced backtesting module
try:
    from advanced_backtesting import run_advanced_backtest
except ImportError:
    def run_advanced_backtest(df, regime, direction, atr):
        return "SKIPPED", "Backtest module not available"

# Import time filter and trade journal
try:
    from time_filter import TradingTimeFilter, TradingHoursConfig, check_trading_time
    from trade_journal import TradeJournal, create_journal
except ImportError:
    pass

# ==============================================================================
# ⚙️ USER CONFIGURATION
# ==============================================================================
class UserConfig:
    EXCHANGE_ID = 'okx'
    WORKER_COUNT = 10
    MIN_SCORE = 0  # Accept ALL signals by default
    FIXED_RISK_USD = 100.0
    MAX_SPREAD_BPS = 15
    MAX_CORRELATION = 0.85
    MIN_IMBALANCE = 0.4
    BACKTEST_ENABLED = True  # NEW: Toggle backtest on/off
    
    # PENALTIES
    PENALTY_DATA_FETCH_FAILED = -50    # Couldn't fetch data at all
    PENALTY_PARTIAL_DATA = -20         # Missing some timeframes
    PENALTY_ORDERBOOK = -30
    PENALTY_NEUTRAL = -20
    PENALTY_SYSTEMIC_RISK = -40
    PENALTY_BACKTEST_FAILED = -35
    PENALTY_ANALYSIS_ERROR = -25       # Error during analysis

# ==============================================================================
# 🛠️ MODULE 1: ROBUST DATA LAYER
# ==============================================================================
class DataFetcher:
    def get_exchange(self):
        return getattr(ccxt, UserConfig.EXCHANGE_ID)({
            'enableRateLimit': True, 'options': {'defaultType': 'future'}
        })
    
    def fetch_market_context(self, exchange=None):
        ex = exchange if exchange else self.get_exchange()
        context_data = {}
        for t in ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']:
            try:
                ohlcv = ex.fetch_ohlcv(t, '1h', limit=50)
                if ohlcv:
                    df = pd.DataFrame(ohlcv, columns=['time', 'open', 'high', 'low', 'close', 'vol'])
                    context_data[t] = df
            except Exception as e:
                logger.debug(f"Could not fetch context for {t}: {e}")
        return context_data

    def fetch_ticker_data(self, ticker, exchange=None):
        """
        ROBUST VERSION: Returns partial data instead of None
        Returns: (dfs, ob, funding, issues) where issues is a list of problems
        """
        ex = exchange if exchange else self.get_exchange()
        issues = []
        dfs = {}
        ob = None
        funding = 0.0
        
        # Try to fetch each timeframe independently
        tfs = {'5m': '5m', '15m': '15m', '1h': '1h', '4h': '4h', '1d': '1d'}
        for k, v in tfs.items():
            try:
                ohlcv = ex.fetch_ohlcv(ticker, v, limit=500)
                if ohlcv and len(ohlcv) > 50:  # Need at least 50 bars
                    df = pd.DataFrame(ohlcv, columns=['time', 'open', 'high', 'low', 'close', 'vol'])
                    dfs[k] = df
                else:
                    issues.append(f"No data for {k}")
            except Exception as e:
                issues.append(f"{k} fetch failed: {str(e)[:50]}")
        
        # Try to fetch order book
        try:
            ob = ex.fetch_order_book(ticker, limit=50)
        except Exception as e:
            issues.append(f"Order book failed: {str(e)[:50]}")
            ob = {'bids': [], 'asks': []}  # Empty order book
        
        # Try to fetch funding rate
        try:
            funding = ex.fetch_funding_rate(ticker)['fundingRate']
        except:
            funding = 0.0
        
        # Return whatever we got (could be partial)
        return dfs, ob, funding, issues

# ==============================================================================
# 🧠 MODULE 2: ANALYTICAL ENGINES (with graceful degradation)
# ==============================================================================

class OrderBookAnalyzer:
    def analyze(self, ob):
        if not ob or not ob.get('bids') or not ob.get('asks'):
            return UserConfig.PENALTY_ORDERBOOK, 0.5, "NO DATA", None
        
        if len(ob['bids']) == 0 or len(ob['asks']) == 0:
            return UserConfig.PENALTY_ORDERBOOK, 0.5, "EMPTY ORDER BOOK", None
        
        bid, ask = ob['bids'][0][0], ob['asks'][0][0]
        spread = (ask - bid) / ask if ask > 0 else 0
        
        if spread > (UserConfig.MAX_SPREAD_BPS / 10000):
            return UserConfig.PENALTY_ORDERBOOK, 0.5, f"WIDE SPREAD ({spread*10000:.1f}bps)", None

        # Use index access - OKX returns [price, vol, liquidation_orders, order_count]
        bids_vol = sum([x[1] for x in ob['bids'][:20]])
        asks_vol = sum([x[1] for x in ob['asks'][:20]])
        
        total = bids_vol + asks_vol
        if total == 0:
            return UserConfig.PENALTY_ORDERBOOK, 0.5, "NO VOLUME", None
        
        imb_ratio = bids_vol / total
        
        # Detect walls - find price levels with significantly higher volume
        walls = {"buy_walls": [], "sell_walls": []}
        
        # Analyze bids for buy walls (use index access, not tuple unpacking)
        if len(ob['bids']) > 3:
            avg_bid_vol = sum([x[1] for x in ob['bids'][:10]]) / 10
            if avg_bid_vol > 0:
                for entry in ob['bids'][:20]:
                    price, vol = entry[0], entry[1]
                    if vol > avg_bid_vol * 3:  # Wall is 3x average
                        walls["buy_walls"].append({"price": price, "volume": vol, "strength": vol / avg_bid_vol})
        
        # Analyze asks for sell walls (use index access, not tuple unpacking)
        if len(ob['asks']) > 3:
            avg_ask_vol = sum([x[1] for x in ob['asks'][:10]]) / 10
            if avg_ask_vol > 0:
                for entry in ob['asks'][:20]:
                    price, vol = entry[0], entry[1]
                    if vol > avg_ask_vol * 3:  # Wall is 3x average
                        walls["sell_walls"].append({"price": price, "volume": vol, "strength": vol / avg_ask_vol})
        
        # Sort walls by volume
        walls["buy_walls"] = sorted(walls["buy_walls"], key=lambda x: x["volume"], reverse=True)[:3]
        walls["sell_walls"] = sorted(walls["sell_walls"], key=lambda x: x["volume"], reverse=True)[:3]
        
        if imb_ratio > 0.6:
            return 0, imb_ratio, "BUY WALL", walls
        elif imb_ratio < 0.4:
            return 0, imb_ratio, "SELL WALL", walls
        else:
            return 0, imb_ratio, "BALANCED", walls

class AlphaEngine:
    def analyze(self, df, ctx, ticker, direction):
        try:
            if df is None or len(df) < 20:
                return "NO DATA", 0, "N/A", False
                
            returns = df['close'].pct_change().dropna()
            
            if 'BTC/USDT' not in ctx or ctx['BTC/USDT'] is None:
                return "NO CTX", 0, "N/A", False

            btc_returns = ctx['BTC/USDT']['close'].pct_change().dropna()
            
            if len(returns) < 20 or len(btc_returns) < 20:
                return "INSUFFICIENT", 0, "N/A", False
            
            min_len = min(len(returns), len(btc_returns))
            returns = returns.iloc[-min_len:]
            btc_returns = btc_returns.iloc[-min_len:]
            
            corr = returns.corr(btc_returns)
            if pd.isna(corr):
                corr = 0.5
            
            ticker_ret = returns.mean() * 24
            btc_ret = btc_returns.mean() * 24
            alpha = ticker_ret - btc_ret
            alpha_score = alpha * 100
            
            is_danger = False
            if btc_ret < -0.05 and corr > UserConfig.MAX_CORRELATION:
                is_danger = True
            
            if alpha > 0.02:
                stat = "🚀 OUTPERFORMING"
            elif alpha < -0.02:
                stat = "🔻 UNDERPERFORMING"
            else:
                stat = "⚖️ INLINE"
            
            return stat, alpha_score, f"BTC Corr: {corr:.2f}", is_danger
            
        except Exception as e:
            logger.debug(f"Alpha analysis error: {e}")
            return "ERROR", 0, "Analysis failed", False

class MomentumEngine:
    def analyze(self, df):
        if df is None or len(df) < 20:
            return {"rsi": {"val": 50, "stat": "NO DATA"}, "macd": {"val": 0, "sig": 0, "stat": "NO DATA"}}
        
        try:
            close = df['close']
            rsi = self._rsi(close, 14)
            macd, signal = self._macd(close)
            
            rsi_val = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50
            if rsi_val > 70:
                rsi_stat = "🔥 OVERBOUGHT"
            elif rsi_val < 30:
                rsi_stat = "❄️ OVERSOLD"
            else:
                rsi_stat = "⚖️ NEUTRAL"
            
            macd_val = macd.iloc[-1] if not pd.isna(macd.iloc[-1]) else 0
            sig_val = signal.iloc[-1] if not pd.isna(signal.iloc[-1]) else 0
            macd_stat = "🟢 BULLISH CROSS" if macd_val > sig_val else "🔴 BEARISH CROSS"
            
            return {
                "rsi": {"val": rsi_val, "stat": rsi_stat},
                "macd": {"val": macd_val, "sig": sig_val, "stat": macd_stat}
            }
        except Exception as e:
            logger.debug(f"Momentum error: {e}")
            return {"rsi": {"val": 50, "stat": "ERROR"}, "macd": {"val": 0, "sig": 0, "stat": "ERROR"}}
    
    def _rsi(self, series, period=14):
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        loss = loss.replace(0, 0.0001)  # Prevent division by zero
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _macd(self, series):
        ema12 = series.ewm(span=12).mean()
        ema26 = series.ewm(span=26).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9).mean()
        return macd, signal

class VolumeProfileEngine:
    def analyze(self, df):
        if df is None or len(df) < 20:
            return "NO DATA", 0
        try:
            close = df['close']
            volume = df['vol']
            
            vwap = (close * volume).sum() / volume.sum() if volume.sum() > 0 else close.mean()
            current_price = close.iloc[-1]
            
            distance = (current_price - vwap) / vwap * 100 if vwap > 0 else 0
            
            if distance > 2:
                stat = f"🔼 ABOVE VWAP (+{distance:.1f}%)"
            elif distance < -2:
                stat = f"🔽 BELOW VWAP ({distance:.1f}%)"
            else:
                stat = "⚖️ AT VWAP"
            
            # Find POC
            price_range = close.max() - close.min()
            if price_range > 0:
                price_levels = np.linspace(close.min(), close.max(), 50)
                volume_at_price = []
                for price_level in price_levels:
                    mask = (close >= price_level - price_range / 100) & \
                           (close <= price_level + price_range / 100)
                    volume_at_price.append(volume[mask].sum())
                poc = price_levels[np.argmax(volume_at_price)]
            else:
                poc = current_price
            
            return stat, poc
            
        except Exception as e:
            logger.debug(f"Volume profile error: {e}")
            return "ERROR", 0

class SentimentEngine:
    def __init__(self):
        self.analyzer = SentimentIntensityAnalyzer()
    
    def analyze(self, ticker):
        try:
            symbol = ticker.split('/')[0]
            url = f"https://cryptopanic.com/api/v1/posts/?auth_token=free&currencies={symbol}&public=true"
            feed = feedparser.parse(url)
            
            if not feed.entries:
                return "NO NEWS", 0, "No recent news"
            
            scores = []
            headlines = []
            
            for entry in feed.entries[:10]:
                title = entry.get('title', '')
                sentiment = self.analyzer.polarity_scores(title)
                scores.append(sentiment['compound'])
                headlines.append(title)
            
            avg_score = np.mean(scores) if scores else 0
            
            if avg_score > 0.2:
                stat = "😃 POSITIVE"
            elif avg_score < -0.2:
                stat = "😰 NEGATIVE"
            else:
                stat = "😐 NEUTRAL"
            
            return stat, avg_score, headlines[0] if headlines else "No headlines"
            
        except:
            return "NO DATA", 0, "Error fetching news"

class TrendAlignmentEngine:
    def analyze(self, df):
        if df is None or len(df) < 200:
            return "⚖️ INSUFFICIENT DATA"
        try:
            close = df['close']
            ema20 = close.ewm(span=20).mean()
            ema50 = close.ewm(span=50).mean()
            ema200 = close.ewm(span=min(200, len(df)-1)).mean()
            
            current = close.iloc[-1]
            
            bullish = 0
            bearish = 0
            
            if current > ema20.iloc[-1]: bullish += 1
            else: bearish += 1
            
            if current > ema50.iloc[-1]: bullish += 1
            else: bearish += 1
            
            if current > ema200.iloc[-1]: bullish += 1
            else: bearish += 1
            
            if ema20.iloc[-1] > ema50.iloc[-1]: bullish += 1
            else: bearish += 1
            
            if ema50.iloc[-1] > ema200.iloc[-1]: bullish += 1
            else: bearish += 1
            
            if bullish >= 4:
                return "🟢 BULLISH"
            elif bearish >= 4:
                return "🔴 BEARISH"
            else:
                return "⚖️ MIXED"
        except:
            return "⚖️ ERROR"

class StructureEngine:
    def scan(self, df):
        if df is None or len(df) < 30:
            return "⚠️ INSUFFICIENT DATA"
        try:
            high = df['high'].values
            low = df['low'].values
            
            swing_highs = argrelextrema(high, np.greater, order=5)[0]
            swing_lows = argrelextrema(low, np.less, order=5)[0]
            
            if len(swing_highs) >= 2 and len(swing_lows) >= 2:
                recent_highs = high[swing_highs[-2:]]
                recent_lows = low[swing_lows[-2:]]
                
                hh = recent_highs[-1] > recent_highs[-2]
                hl = recent_lows[-1] > recent_lows[-2]
                
                if hh and hl:
                    return "🔼 HIGHER HIGHS & LOWS"
                elif not hh and not hl:
                    return "🔽 LOWER HIGHS & LOWS"
                else:
                    return "⚖️ MIXED STRUCTURE"
            
            return "⚠️ INSUFFICIENT SWINGS"
        except:
            return "ERROR"

class DashboardEngine:
    def analyze(self, df):
        if df is None or len(df) < 50:
            return {"EMA": "NO DATA", "RSI": "NO DATA", "MACD": "NO DATA", "BB": "NO DATA"}
        try:
            close = df['close']
            
            ema20 = close.ewm(span=20).mean().iloc[-1]
            ema50 = close.ewm(span=50).mean().iloc[-1]
            current = close.iloc[-1]
            
            if current > ema20 > ema50:
                ema_stat = "BULLISH"
            elif current < ema20 < ema50:
                ema_stat = "BEARISH"
            else:
                ema_stat = "NEUTRAL"
            
            rsi = self._rsi(close, 14).iloc[-1]
            if pd.isna(rsi):
                rsi_stat = "NEUTRAL"
            elif rsi > 70:
                rsi_stat = "OVERBOUGHT"
            elif rsi < 30:
                rsi_stat = "OVERSOLD"
            else:
                rsi_stat = "NEUTRAL"
            
            macd, signal = self._macd(close)
            macd_stat = "BULLISH" if macd.iloc[-1] > signal.iloc[-1] else "BEARISH"
            
            ma = close.rolling(20).mean()
            std = close.rolling(20).std()
            upper = ma + (2 * std)
            lower = ma - (2 * std)
            
            if current > upper.iloc[-1]:
                bb_stat = "ABOVE UPPER"
            elif current < lower.iloc[-1]:
                bb_stat = "BELOW LOWER"
            else:
                bb_stat = "WITHIN BANDS"
            
            return {"EMA": ema_stat, "RSI": rsi_stat, "MACD": macd_stat, "BB": bb_stat}
        except:
            return {"EMA": "ERROR", "RSI": "ERROR", "MACD": "ERROR", "BB": "ERROR"}
    
    def aggregate(self, matrix):
        agg = {"EMA": "", "RSI": "", "MACD": "", "BB": ""}
        for key in agg.keys():
            bull_count = 0
            bear_count = 0
            for tf in ['5m', '15m', '1h', '4h', '1d']:
                if tf in matrix:
                    val = matrix[tf].get(key, "")
                    if "BULL" in val: bull_count += 1
                    elif "BEAR" in val: bear_count += 1
            
            if bull_count > bear_count:
                agg[key] = "BULLISH"
            elif bear_count > bull_count:
                agg[key] = "BEARISH"
            else:
                agg[key] = "NEUTRAL"
        return agg
    
    def _rsi(self, series, period=14):
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        loss = loss.replace(0, 0.0001)
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _macd(self, series):
        ema12 = series.ewm(span=12).mean()
        ema26 = series.ewm(span=26).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9).mean()
        return macd, signal

class TradeClassifier:
    def classify(self, entry, sl):
        if entry == 0:
            return "⚡ SCALP", "Unknown risk"
        risk_pct = abs(entry - sl) / entry * 100
        if risk_pct < 1:
            return "⚡ SCALP", "Quick in/out (< 1% risk)"
        elif risk_pct < 3:
            return "📊 DAY", "Intraday swing (1-3% risk)"
        else:
            return "🎯 SWING", "Multi-day hold (3%+ risk)"

# ==============================================================================
# 🎯 MODULE 3: SCORING SYSTEM
# ==============================================================================
class ScoringSystem:
    def score_long(self, data):
        components = {}
        penalties = {}
        
        # 1. Alpha (20%)
        alpha_score = data.get('alpha_score', 0)
        alpha_weight = 0.20
        alpha_contribution = min(100, max(0, (alpha_score + 5) * 10)) * alpha_weight
        components['Alpha'] = alpha_contribution / alpha_weight if alpha_weight else 0
        
        # 2. Momentum (15%)
        rsi = data.get('rsi_val', 50)
        if 30 <= rsi <= 70:
            momentum_score = 100
        elif rsi > 70:
            momentum_score = 70
        else:
            momentum_score = max(0, rsi * 2)
        
        momentum_weight = 0.15
        components['Momentum'] = momentum_score
        
        # 3. Volume Profile (10%)
        vp_stat = data.get('vp_stat', '')
        if "ABOVE VWAP" in vp_stat:
            vp_score = 80
        elif "AT VWAP" in vp_stat:
            vp_score = 60
        else:
            vp_score = 40
        
        vp_weight = 0.10
        components['Volume Profile'] = vp_score
        
        # 4. Sentiment (10%)
        sent_score = data.get('sent_score', 0)
        sentiment_score = min(100, max(0, (sent_score + 1) * 50))
        sentiment_weight = 0.10
        components['Sentiment'] = sentiment_score
        
        # 5. Trend Alignment (15%)
        trend_stat = data.get('trend_stat', '')
        if "BULLISH" in trend_stat:
            trend_score = 100
        elif "MIXED" in trend_stat:
            trend_score = 50
        else:
            trend_score = 20
        
        trend_weight = 0.15
        components['Trend Alignment'] = trend_score
        
        # 6. Structure (10%)
        struct = data.get('structure', '')
        if "HIGHER HIGHS" in struct:
            struct_score = 100
        elif "MIXED" in struct:
            struct_score = 50
        else:
            struct_score = 30
        
        struct_weight = 0.10
        components['Structure'] = struct_score
        
        # 7. Order Flow (10%)
        ob_penalty = data.get('ob_penalty', 0)
        if ob_penalty < 0:
            penalties['Order Book'] = ob_penalty
            ob_score = 50
        else:
            ob_score = 80 if "BUY WALL" in data.get('imb_status', '') else 60
        
        ob_weight = 0.10
        components['Order Flow'] = ob_score
        
        # 8. Support/Resistance (10%)
        sr = data.get('sr', '')
        if "NEAR SUPPORT" in sr:
            sr_score = 90
        elif "NEAR RESISTANCE" in sr:
            sr_score = 40
        else:
            sr_score = 60
        
        sr_weight = 0.10
        components['Support'] = sr_score
        
        # Calculate weighted score
        final_score = (
            components['Alpha'] * alpha_weight +
            components['Momentum'] * momentum_weight +
            components['Volume Profile'] * vp_weight +
            components['Sentiment'] * sentiment_weight +
            components['Trend Alignment'] * trend_weight +
            components['Structure'] * struct_weight +
            components['Order Flow'] * ob_weight +
            components['Support'] * sr_weight
        )
        
        # Apply penalties
        total_penalty = sum(penalties.values())
        
        if data.get('data_issues'):
            issue_count = len(data['data_issues'])
            if issue_count >= 3:
                penalties['Data Quality'] = UserConfig.PENALTY_DATA_FETCH_FAILED
            elif issue_count > 0:
                penalties['Partial Data'] = UserConfig.PENALTY_PARTIAL_DATA
            total_penalty += penalties.get('Data Quality', 0) + penalties.get('Partial Data', 0)
        
        if data.get('systemic_risk'):
            penalties['Systemic Risk'] = UserConfig.PENALTY_SYSTEMIC_RISK
            total_penalty += UserConfig.PENALTY_SYSTEMIC_RISK
        
        # Only apply backtest penalty if backtest was run and failed (not if skipped)
        if data.get('backtest_failed') and not data.get('backtest_skipped'):
            penalties['Backtest Failed'] = UserConfig.PENALTY_BACKTEST_FAILED
            total_penalty += UserConfig.PENALTY_BACKTEST_FAILED
        
        if data.get('neutral_direction'):
            penalties['Neutral Direction'] = UserConfig.PENALTY_NEUTRAL
            total_penalty += UserConfig.PENALTY_NEUTRAL
        
        if data.get('analysis_error'):
            penalties['Analysis Error'] = UserConfig.PENALTY_ANALYSIS_ERROR
            total_penalty += UserConfig.PENALTY_ANALYSIS_ERROR
        
        final_score += total_penalty
        
        if penalties:
            components['Penalties'] = penalties
        
        return max(0, final_score), components
    
    def score_short(self, data):
        # Similar to score_long but inverted for shorts
        components = {}
        penalties = {}
        
        alpha_score = data.get('alpha_score', 0)
        alpha_weight = 0.20
        alpha_contribution = min(100, max(0, (-alpha_score + 5) * 10)) * alpha_weight
        components['Alpha'] = alpha_contribution / alpha_weight if alpha_weight else 0
        
        rsi = data.get('rsi_val', 50)
        if 30 <= rsi <= 70:
            momentum_score = 100
        elif rsi < 30:
            momentum_score = 70
        else:
            momentum_score = max(0, (100 - rsi) * 2)
        
        momentum_weight = 0.15
        components['Momentum'] = momentum_score
        
        vp_stat = data.get('vp_stat', '')
        if "BELOW VWAP" in vp_stat:
            vp_score = 80
        elif "AT VWAP" in vp_stat:
            vp_score = 60
        else:
            vp_score = 40
        
        vp_weight = 0.10
        components['Volume Profile'] = vp_score
        
        sent_score = data.get('sent_score', 0)
        sentiment_score = min(100, max(0, (-sent_score + 1) * 50))
        sentiment_weight = 0.10
        components['Sentiment'] = sentiment_score
        
        trend_stat = data.get('trend_stat', '')
        if "BEARISH" in trend_stat:
            trend_score = 100
        elif "MIXED" in trend_stat:
            trend_score = 50
        else:
            trend_score = 20
        
        trend_weight = 0.15
        components['Trend Alignment'] = trend_score
        
        struct = data.get('structure', '')
        if "LOWER HIGHS" in struct:
            struct_score = 100
        elif "MIXED" in struct:
            struct_score = 50
        else:
            struct_score = 30
        
        struct_weight = 0.10
        components['Structure'] = struct_score
        
        ob_penalty = data.get('ob_penalty', 0)
        if ob_penalty < 0:
            penalties['Order Book'] = ob_penalty
            ob_score = 50
        else:
            ob_score = 80 if "SELL WALL" in data.get('imb_status', '') else 60
        
        ob_weight = 0.10
        components['Order Flow'] = ob_score
        
        sr = data.get('sr', '')
        if "NEAR RESISTANCE" in sr:
            sr_score = 90
        elif "NEAR SUPPORT" in sr:
            sr_score = 40
        else:
            sr_score = 60
        
        sr_weight = 0.10
        components['Support'] = sr_score
        
        final_score = (
            components['Alpha'] * alpha_weight +
            components['Momentum'] * momentum_weight +
            components['Volume Profile'] * vp_weight +
            components['Sentiment'] * sentiment_weight +
            components['Trend Alignment'] * trend_weight +
            components['Structure'] * struct_weight +
            components['Order Flow'] * ob_weight +
            components['Support'] * sr_weight
        )
        
        total_penalty = sum(penalties.values())
        
        if data.get('data_issues'):
            issue_count = len(data['data_issues'])
            if issue_count >= 3:
                penalties['Data Quality'] = UserConfig.PENALTY_DATA_FETCH_FAILED
            elif issue_count > 0:
                penalties['Partial Data'] = UserConfig.PENALTY_PARTIAL_DATA
            total_penalty += penalties.get('Data Quality', 0) + penalties.get('Partial Data', 0)
        
        if data.get('systemic_risk'):
            penalties['Systemic Risk'] = UserConfig.PENALTY_SYSTEMIC_RISK
            total_penalty += UserConfig.PENALTY_SYSTEMIC_RISK
        
        # Only apply backtest penalty if backtest was run and failed (not if skipped)
        if data.get('backtest_failed') and not data.get('backtest_skipped'):
            penalties['Backtest Failed'] = UserConfig.PENALTY_BACKTEST_FAILED
            total_penalty += UserConfig.PENALTY_BACKTEST_FAILED
        
        if data.get('neutral_direction'):
            penalties['Neutral Direction'] = UserConfig.PENALTY_NEUTRAL
            total_penalty += UserConfig.PENALTY_NEUTRAL
        
        if data.get('analysis_error'):
            penalties['Analysis Error'] = UserConfig.PENALTY_ANALYSIS_ERROR
            total_penalty += UserConfig.PENALTY_ANALYSIS_ERROR
        
        final_score += total_penalty
        
        if penalties:
            components['Penalties'] = penalties
        
        return max(0, final_score), components


# ==============================================================================
# 🎯 MODULE 4: MASTER ANALYZER - NEVER RETURNS NONE!
# ==============================================================================
def analyze_ticker(ticker, context_data=None, exchange=None, run_backtest=None):
    """
    ROBUST VERSION: NEVER returns None!
    Always returns a signal with a score (possibly very low with penalties)
    
    Args:
        ticker: Trading pair (e.g., 'BTC/USDT')
        context_data: Pre-fetched market context
        exchange: CCXT exchange instance
        run_backtest: Whether to run backtest (None = use UserConfig.BACKTEST_ENABLED)
    """
    import traceback
    
    # Determine if we should run backtest
    should_backtest = run_backtest if run_backtest is not None else getattr(UserConfig, 'BACKTEST_ENABLED', True)
    
    analysis_error = False
    data_issues = []
    
    try:
        # 1. Fetch Data (robust version)
        fetcher = DataFetcher()
        
        if context_data is None:
            context_data = fetcher.fetch_market_context(exchange=exchange)
        
        dfs, ob, funding, issues = fetcher.fetch_ticker_data(ticker, exchange=exchange)
        data_issues = issues
        
        # Check if we have minimum required data (at least 1h timeframe)
        if '1h' not in dfs or dfs['1h'] is None or len(dfs['1h']) < 50:
            # Create a minimal signal with heavy penalty
            logger.debug(f"{ticker}: Insufficient data - creating minimal signal")
            return create_minimal_signal(ticker, data_issues)
        
        price = dfs['1h']['close'].iloc[-1]
        
        # Calculate 24h change percentage
        change_pct = 0.0
        try:
            if '1d' in dfs and dfs['1d'] is not None and len(dfs['1d']) >= 2:
                prev_close = dfs['1d']['close'].iloc[-2]
                if prev_close and prev_close > 0:
                    change_pct = ((price - prev_close) / prev_close) * 100
            elif '1h' in dfs and len(dfs['1h']) >= 24:
                prev_close = dfs['1h']['close'].iloc[-24]
                if prev_close and prev_close > 0:
                    change_pct = ((price - prev_close) / prev_close) * 100
        except:
            change_pct = 0.0
        
        # 2. Initialize Engines
        ob_eng = OrderBookAnalyzer()
        alpha_eng = AlphaEngine()
        mom_eng = MomentumEngine()
        vp_eng = VolumeProfileEngine()
        sent_eng = SentimentEngine()
        trend_eng = TrendAlignmentEngine()
        struct_eng = StructureEngine()
        dash_eng = DashboardEngine()
        class_eng = TradeClassifier()
        scorer = ScoringSystem()
        
        # 3. Order Book Analysis (returns 4 values)
        ob_result = ob_eng.analyze(ob)
        if len(ob_result) == 4:
            ob_penalty, imb_ratio, imb_status, ob_walls = ob_result
        else:
            # Fallback for old code
            ob_penalty, imb_ratio, imb_status = ob_result[:3]
            ob_walls = {"buy_walls": [], "sell_walls": []}
        
        # 4. Build Matrix with available timeframes
        matrix = {}
        for tf in ['5m', '15m', '1h', '4h', '1d']:
            if tf in dfs and dfs[tf] is not None:
                matrix[tf] = dash_eng.analyze(dfs[tf])
            else:
                matrix[tf] = {"EMA": "NO DATA", "RSI": "NO DATA", "MACD": "NO DATA", "BB": "NO DATA"}
        matrix['Agg'] = dash_eng.aggregate(matrix)
        
        # 5. Calculate ADX for regime (use 4h if available, else 1h)
        regime_df = dfs.get('4h', dfs['1h'])
        try:
            high = regime_df['high']
            low = regime_df['low']
            close = regime_df['close']
            tr = pd.concat([high-low, abs(high-close.shift()), abs(low-close.shift())], axis=1).max(axis=1)
            dm_p = high.diff()
            dm_m = low.diff()
            denominator = dm_p + dm_m
            denominator = denominator.replace(0, 0.0001)  # Prevent div by zero
            dx = 100 * abs(dm_p - dm_m) / denominator
            adx = dx.rolling(14).mean().iloc[-1]
            if pd.isna(adx):
                adx = 20
        except:
            adx = 20
        
        regime = "🌊 TRENDING" if adx > 25 else "🦀 RANGING"
        
        # 6. Determine Direction
        bull_signals = 0
        bear_signals = 0
        neutral_direction = False
        
        for k in matrix['Agg'].keys():
            if "BULL" in matrix['Agg'][k]:
                bull_signals += 1
            if "BEAR" in matrix['Agg'][k]:
                bear_signals += 1
        
        if "BUY WALL" in imb_status:
            bull_signals += 1
        if "SELL WALL" in imb_status:
            bear_signals += 1
        
        if bull_signals > bear_signals:
            direction = "LONG"
        elif bear_signals > bull_signals:
            direction = "SHORT"
        else:
            neutral_direction = True
            direction = "LONG"  # Default
        
        # 7. Run Analysis Modules
        alpha_stat, alpha_score, corr_msg, is_danger = alpha_eng.analyze(dfs['1h'], context_data, ticker, direction)
        structure = struct_eng.scan(dfs['1h'])
        
        # ATR calculation (with safety)
        try:
            atr = (dfs['1h']['high'] - dfs['1h']['low']).mean()
            if pd.isna(atr) or atr == 0:
                atr = price * 0.02  # Default 2% ATR
        except:
            atr = price * 0.02
        
        # Backtest (only if enabled)
        backtest_failed = False
        backtest_skipped = False
        if should_backtest:
            try:
                bt_stat, bt_data = run_advanced_backtest(dfs['1h'], regime, direction, atr)
                backtest_failed = "FAILED" in bt_stat
            except:
                bt_stat, bt_data = "SKIPPED", "Backtest unavailable"
                backtest_failed = False
        else:
            bt_stat, bt_data = "DISABLED", "Backtest disabled by user"
            backtest_skipped = True
        
        # Other modules
        mom_data = mom_eng.analyze(dfs['1h'])
        vp_stat, poc = vp_eng.analyze(dfs.get('4h', dfs['1h']))
        sent_stat, sent_score_raw, headline = sent_eng.analyze(ticker)
        trend_stat = trend_eng.analyze(dfs['1h'])
        
        # Support/Resistance
        try:
            recent_highs = dfs['1h']['high'].rolling(20).max().iloc[-1]
            recent_lows = dfs['1h']['low'].rolling(20).min().iloc[-1]
            dist_to_support = (price - recent_lows) / price * 100 if price > 0 else 0
            dist_to_resistance = (recent_highs - price) / price * 100 if price > 0 else 0
            
            if dist_to_support < 2:
                sr = "🟢 NEAR SUPPORT"
            elif dist_to_resistance < 2:
                sr = "🔴 NEAR RESISTANCE"
            else:
                sr = "⚖️ MID-RANGE"
            
            sr_levels = {
                "support": recent_lows,
                "resistance": recent_highs,
                "status": sr,
                "dist_to_support_pct": dist_to_support,
                "dist_to_resistance_pct": dist_to_resistance
            }
        except:
            sr = "⚖️ UNKNOWN"
            sr_levels = {"support": 0, "resistance": 0, "status": sr, "dist_to_support_pct": 0, "dist_to_resistance_pct": 0}
        
        # Calculate Fibonacci Levels
        try:
            # Use recent swing high/low for fib calculation
            lookback = min(100, len(dfs['1h']))
            high_price = dfs['1h']['high'].iloc[-lookback:].max()
            low_price = dfs['1h']['low'].iloc[-lookback:].min()
            fib_range = high_price - low_price
            
            fib_levels = {
                "high": high_price,
                "low": low_price,
                "0.0": high_price,  # 0% retracement
                "0.236": high_price - (fib_range * 0.236),
                "0.382": high_price - (fib_range * 0.382),
                "0.5": high_price - (fib_range * 0.5),
                "0.618": high_price - (fib_range * 0.618),
                "0.786": high_price - (fib_range * 0.786),
                "1.0": low_price,  # 100% retracement
                "1.272": low_price - (fib_range * 0.272),  # Extension
                "1.618": low_price - (fib_range * 0.618),  # Extension
            }
        except:
            fib_levels = {"high": price, "low": price, "0.5": price}
        
        # 8. Prepare Score Data
        score_data = {
            'alpha_score': alpha_score,
            'rsi_val': mom_data['rsi']['val'],
            'vp_stat': vp_stat,
            'sent_score': sent_score_raw,
            'trend_stat': trend_stat,
            'structure': structure,
            'ob_penalty': ob_penalty,
            'imb_status': imb_status,
            'sr': sr,
            'systemic_risk': is_danger,
            'backtest_failed': backtest_failed,
            'backtest_skipped': backtest_skipped,  # NEW: Don't penalize if skipped
            'neutral_direction': neutral_direction,
            'data_issues': data_issues,
            'analysis_error': analysis_error
        }
        
        # 9. Score Based on Direction
        if direction == "LONG":
            final_score, components = scorer.score_long(score_data)
        else:
            final_score, components = scorer.score_short(score_data)
        
        # 10. Build Trade Setup
        if direction == "LONG":
            sl = price - (atr * 2)
            tp1 = price + ((price - sl) * 1.272)
            tp2 = price + ((price - sl) * 1.618)
            algo_tp = price + (atr * 4)
        else:
            sl = price + (atr * 2)
            tp1 = price - ((sl - price) * 1.272)
            tp2 = price - ((sl - price) * 1.618)
            algo_tp = price - (atr * 4)
        
        trade_type, trade_desc = class_eng.classify(price, sl)
        
        risk_per_unit = abs(price - sl)
        qty = UserConfig.FIXED_RISK_USD / risk_per_unit if risk_per_unit > 0 else 0
        
        # 11. Build Output - ALWAYS return something
        return {
            "ticker": ticker,
            "direction": direction,
            "score": final_score,
            "price": price,
            "change_pct": change_pct,
            "components": components,
            "matrix": matrix,
            "regime": f"{regime} (ADX {adx:.1f})",
            "alpha": {"status": alpha_stat, "corr": corr_msg},
            "ob": {"ratio": imb_ratio, "status": imb_status, "walls": ob_walls},
            "structure": structure,
            "momentum": mom_data,
            "vol_profile": {"status": vp_stat, "poc": poc},
            "sentiment": {"status": sent_stat, "score": sent_score_raw, "headline": headline},
            "classification": {"type": trade_type, "desc": trade_desc},
            "backtest": f"{bt_stat} | {bt_data}",
            "geo": sr,
            "sr_levels": sr_levels,
            "fib_levels": fib_levels,
            "exec": {
                "direction": direction,
                "risk": UserConfig.FIXED_RISK_USD,
                "lev": 5,
                "type": f"MARKET {direction}",
                "qty": qty,
                "val": qty * price,
                "margin": (qty * price) / 5,
                "entry": price,
                "sl": sl,
                "algo_tp": algo_tp
            },
            "fib": {
                "supp": price - atr if direction == "LONG" else price + atr,
                "tp1": tp1,
                "tp2": tp2
            },
            "data_issues": data_issues  # Include for debugging
        }
    
    except Exception as e:
        import traceback
        logger.error(f"Error analyzing {ticker}: {e}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        # STILL return a signal, just with heavy penalty
        return create_minimal_signal(ticker, data_issues + [str(e)])


def create_minimal_signal(ticker, issues):
    """Create a minimal signal when full analysis fails"""
    return {
        "ticker": ticker,
        "direction": "LONG",
        "score": 0,  # Will be very low due to penalties
        "price": 0,
        "change_pct": 0,
        "components": {
            "Alpha": 0,
            "Momentum": 50,
            "Volume Profile": 50,
            "Sentiment": 50,
            "Trend Alignment": 50,
            "Structure": 50,
            "Order Flow": 50,
            "Support": 50,
            "Penalties": {
                "Data Fetch Failed": UserConfig.PENALTY_DATA_FETCH_FAILED,
                "Issues": f"{len(issues)} problems"
            }
        },
        "matrix": {tf: {"EMA": "N/A", "RSI": "N/A", "MACD": "N/A", "BB": "N/A"} for tf in ['5m', '15m', '1h', '4h', '1d', 'Agg']},
        "regime": "🦀 UNKNOWN",
        "alpha": {"status": "NO DATA", "corr": "N/A"},
        "ob": {"ratio": 0.5, "status": "NO DATA", "walls": {"buy_walls": [], "sell_walls": []}},
        "structure": "NO DATA",
        "momentum": {"rsi": {"val": 50, "stat": "N/A"}, "macd": {"val": 0, "sig": 0, "stat": "N/A"}},
        "vol_profile": {"status": "NO DATA", "poc": 0},
        "sentiment": {"status": "NO DATA", "score": 0, "headline": ""},
        "classification": {"type": "⚠️ UNKNOWN", "desc": "Data unavailable"},
        "backtest": "SKIPPED | No data",
        "geo": "UNKNOWN",
        "sr_levels": {"support": 0, "resistance": 0, "status": "UNKNOWN", "dist_to_support_pct": 0, "dist_to_resistance_pct": 0},
        "fib_levels": {"high": 0, "low": 0, "0.0": 0, "0.236": 0, "0.382": 0, "0.5": 0, "0.618": 0, "0.786": 0, "1.0": 0, "1.272": 0, "1.618": 0},
        "exec": {
            "direction": "LONG",
            "risk": UserConfig.FIXED_RISK_USD,
            "lev": 1,
            "type": "MARKET LONG",
            "qty": 0,
            "val": 0,
            "margin": 0,
            "entry": 0,
            "sl": 0,
            "algo_tp": 0
        },
        "fib": {"supp": 0, "tp1": 0, "tp2": 0},
        "data_issues": issues
    }


# ==============================================================================
# 🖥️ MODULE 5: PRINTER
# ==============================================================================
def print_master_ticket(t):
    """Prints the complete analysis ticket"""
    print("\n" + "="*80)
    print(f"🎯 {t['ticker']} | {t['direction']} | Score: {t['score']:.1f}")
    print("="*80)
    
    if 'Penalties' in t['components']:
        print("\n⚠️  PENALTIES APPLIED:")
        for penalty_name, penalty_value in t['components']['Penalties'].items():
            print(f"   {penalty_name}: {penalty_value}")
    
    if t.get('data_issues'):
        print(f"\n📊 DATA ISSUES: {len(t['data_issues'])}")
        for issue in t['data_issues'][:3]:
            print(f"   • {issue}")
    
    print(f"\n📊 REGIME: {t['regime']}")
    print(f"📈 CLASSIFICATION: {t['classification']['type']} - {t['classification']['desc']}")
    
    if t['exec']['entry'] > 0:
        print(f"\n💼 EXECUTION:")
        print(f"   Entry: ${t['exec']['entry']:.4f}")
        print(f"   Stop Loss: ${t['exec']['sl']:.4f}")
        print(f"   TP1: ${t['fib']['tp1']:.4f}")
        print(f"   TP2: ${t['fib']['tp2']:.4f}")
    
    print("\n" + "="*80)


# ==============================================================================
# 🚀 MAIN
# ==============================================================================
if __name__ == "__main__":
    print("Testing MTF Engine v4.2 (Truly Robust - Never Skips)")
    print("="*80)
    
    UserConfig.MIN_SCORE = 0
    UserConfig.EXCHANGE_ID = 'okx'
    
    fetcher = DataFetcher()
    context = fetcher.fetch_market_context()
    
    test_tickers = ["BTC/USDT", "ETH/USDT", "DOGE/USDT", "SHIB/USDT", "PEPE/USDT"]
    
    for ticker in test_tickers:
        print(f"\nAnalyzing {ticker}...")
        signal = analyze_ticker(ticker, context)
        
        if signal:
            print(f"✅ Score: {signal['score']:.1f} | Direction: {signal['direction']}")
            if signal.get('data_issues'):
                print(f"   ⚠️ Issues: {len(signal['data_issues'])}")
        else:
            print("❌ STILL GOT NONE - THIS SHOULDN'T HAPPEN!")
