"""
MTF CRYPTO SCANNER v4.1 - SERVER (Fixed & Patched)
===================================================
- Fixes "Signals not showing" by stripping emojis from trade types
- Real-time signal updates enabled
- Shared Exchange Instance
- PATCHED: Security fixes, error handling, validation
"""

from flask import Flask, jsonify, request, send_file, Response
from flask_cors import CORS
import sys
import os
import re
import json
import logging
import atexit
from datetime import datetime, timezone
import ccxt
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import time
import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import MTF engine components - prefer robust version that never skips
try:
    from mtf_engine_v4_robust import analyze_ticker, DataFetcher, UserConfig
    from time_filter import TradingTimeFilter, TradingHoursConfig
    from trade_journal import TradeJournal
    logger.info("✅ Using ROBUST engine (mtf_engine_v4_robust.py) - Never skips tokens!")
except ImportError:
    try:
        from mtf_engine_v4_always_score import analyze_ticker, DataFetcher, UserConfig
        from time_filter import TradingTimeFilter, TradingHoursConfig
        from trade_journal import TradeJournal
        logger.info("⚠️ Using penalty-based engine (mtf_engine_v4_always_score.py)")
    except ImportError as e:
        try:
            from mtf_engine_v4 import analyze_ticker, DataFetcher, UserConfig
            from time_filter import TradingTimeFilter
            from trade_journal import TradeJournal
            logger.warning("⚠️ Using original engine - may skip tokens!")
        except ImportError as e2:
            logger.error(f"Error importing modules: {e2}")
            sys.exit(1)

# Initialize Flask app
app = Flask(__name__)
# SECURITY: Restrict CORS to localhost only
CORS(app, origins=[
    'http://localhost:8000',
    'http://127.0.0.1:8000',
    'http://localhost:3000',
])

# Global instances
time_filter = TradingTimeFilter()
journal = None
exchange_cache = {}

# Cleanup handler
def cleanup_resources():
    """Clean up resources on shutdown"""
    global journal, exchange_cache
    if journal:
        try:
            journal.close()
            logger.info("Database connection closed")
        except Exception as e:
            logger.error(f"Error closing database: {e}")
    exchange_cache.clear()
    logger.info("Resources cleaned up")

atexit.register(cleanup_resources)

# --- REAL-TIME STATE ---
scan_progress = {'current': 0, 'total': 0, 'scanning': False}
scan_results = [] # Stores signals as they are found
scan_lock = threading.Lock()

def get_journal():
    global journal
    if journal is None:
        journal = TradeJournal("mtf_journal.db")
    return journal

def get_exchange(exchange_id='okx'):
    if exchange_id not in exchange_cache:
        try:
            exchange_class = getattr(ccxt, exchange_id)
            exchange_cache[exchange_id] = exchange_class({'enableRateLimit': True})
            logger.info(f"Created exchange instance: {exchange_id}")
        except AttributeError:
            logger.warning(f"Unknown exchange {exchange_id}, falling back to OKX")
            exchange_cache[exchange_id] = ccxt.okx({'enableRateLimit': True})
        except Exception as e:
            logger.error(f"Error creating exchange {exchange_id}: {e}")
            exchange_cache[exchange_id] = ccxt.okx({'enableRateLimit': True})
    return exchange_cache[exchange_id]

def validate_symbol(symbol):
    """Validate and sanitize trading symbol"""
    if not symbol or len(symbol) > 30:
        return None
    symbol = symbol.strip().upper()
    # Remove exchange prefixes like "OKX:" or "BINANCE:"
    if ':' in symbol:
        symbol = symbol.split(':')[0]
    # Validate format (alphanumeric with optional /QUOTE pair)
    if not re.match(r'^[A-Z0-9]+(/[A-Z]+)?$', symbol):
        return None
    # Add /USDT if missing
    if '/' not in symbol:
        symbol = f"{symbol}/USDT"
    return symbol

def clean_trade_type(raw_type):
    """
    Strips emojis from trade type to ensure UI filters work.
    Input: "⚡ SCALP" -> Output: "SCALP"
    Input: "📊 DAY"   -> Output: "DAY"
    """
    if not raw_type: return "SWING"
    # Split by space and take the last part (usually the word)
    parts = raw_type.split(' ')
    if len(parts) > 1:
        return parts[-1]
    return raw_type

def generate_summary(signal):
    """Generate a dynamic, detailed AI summary."""
    ticker = signal['ticker']
    direction = signal['direction']
    score = signal['score']
    comps = signal['components']
    regime = signal['regime']
    
    if score >= 80:
        conviction = "HIGH CONVICTION"
        tone = "Strongly bullish" if direction == "LONG" else "Strongly bearish"
    elif score >= 60:
        conviction = "MODERATE CONVICTION"
        tone = "Bullish" if direction == "LONG" else "Bearish"
    else:
        conviction = "WEAK/SPECULATIVE"
        tone = "Leaning"

    strengths = []
    if comps.get('Alpha', 0) > 70: strengths.append("significant market outperformance")
    if comps.get('Momentum', 0) > 70: strengths.append("strong momentum velocity")
    if comps.get('Order Flow', 0) > 70: strengths.append("institutional pressure")
    if comps.get('Volume Profile', 0) > 70: strengths.append("strong price acceptance")
    
    risks = []
    if 'Penalties' in comps:
        for p, val in comps['Penalties'].items():
            risks.append(f"{p} ({val})")

    summary = f"**{conviction} {direction} SETUP**\n\n"
    summary += f"Rated **{score:.1f}/100**. {tone} technicals. "
    if strengths: summary += f"Drivers: **{', '.join(strengths[:2])}**. "
    summary += f"Regime: **{regime}**. "
    if risks: summary += f"\n\n⚠️ **RISKS:** {', '.join(risks)}."
    else: summary += "\n\n✅ **OUTLOOK:** Clean technical setup."

    return summary

# ==============================================================================
# ROUTES
# ==============================================================================

@app.route('/')
def home():
    return send_file('scanner_gui_v4.1.html')

@app.route('/time-check', methods=['GET'])
def time_check():
    try:
        can_trade, time_details = time_filter.should_trade_now()
        status_str = time_filter.get_status_string(time_details)
        return jsonify({'can_trade': can_trade, 'status_string': status_str, 'details': time_details})
    except:
        return jsonify({'can_trade': True, 'status_string': 'Time filter unavailable'})

@app.route('/market-data', methods=['GET'])
def market_data():
    try:
        exchange = get_exchange('okx')
        
        # Fetch all three tickers
        btc = exchange.fetch_ticker('BTC/USDT')
        eth = exchange.fetch_ticker('ETH/USDT')
        sol = exchange.fetch_ticker('SOL/USDT')
        
        return jsonify({
            'BTC': {
                'price': btc.get('last', 0), 
                'change': btc.get('percentage', 0) or 0
            }, 
            'ETH': {
                'price': eth.get('last', 0), 
                'change': eth.get('percentage', 0) or 0
            }, 
            'SOL': {
                'price': sol.get('last', 0), 
                'change': sol.get('percentage', 0) or 0
            }, 
            'BTC_DOM': 54.0  # TODO: Fetch from API if needed
        })
    except Exception as e:
        logger.error(f"Error fetching market data: {e}")
        return jsonify({
            'BTC': {'price': 0, 'change': 0}, 
            'ETH': {'price': 0, 'change': 0}, 
            'SOL': {'price': 0, 'change': 0}, 
            'BTC_DOM': 54.0
        })

@app.route('/scan-progress', methods=['GET'])
def get_scan_progress():
    with scan_lock:
        # RETURN SIGNALS ALONG WITH PROGRESS
        return jsonify({
            'current': scan_progress['current'],
            'total': scan_progress['total'],
            'scanning': scan_progress['scanning'],
            'signals': scan_results  # Send list of found signals
        })

@app.route('/scan', methods=['POST'])
def scan():
    global scan_progress, scan_results
    try:
        data = request.json
        source = data.get('source', 'okx')
        min_score = data.get('min_score', 60)
        backtest_enabled = data.get('backtest_enabled', True)  # NEW: Backtest toggle
        
        # Time Filter Check
        if data.get('time_filter_enabled', True):
            can_trade, details = time_filter.should_trade_now()
            if not can_trade:
                return jsonify({'success': False, 'message': f"Trading paused: {details['reasons'][0]}"})
        
        UserConfig.EXCHANGE_ID = source
        UserConfig.MIN_SCORE = min_score
        UserConfig.BACKTEST_ENABLED = backtest_enabled  # Store in config
        
        exchange = get_exchange(source)
        markets = exchange.load_markets()
        tickers = [s for s in markets if '/USDT' in s and (not data.get('futures_only', True) or markets[s].get('type') in ['swap', 'future'])]
        tickers.sort()
        
        # RESET STATE
        with scan_lock:
            scan_progress = {'current': 0, 'total': len(tickers), 'scanning': True}
            scan_results = [] # Clear previous results
        
        fetcher = DataFetcher()
        context = fetcher.fetch_market_context(exchange=exchange)
        
        results = []
        rejected = {'below_score': 0, 'no_signal': 0, 'error': 0, 'data_issues': 0}
        
        def scan_ticker(ticker):
            try:
                if ':' in ticker: ticker = ticker.split(':')[0]
                signal = analyze_ticker(ticker, context, exchange=exchange, run_backtest=backtest_enabled)
                
                if signal:
                    # Check for data issues (robust engine always returns, but may have issues)
                    has_issues = signal.get('data_issues', [])
                    
                    if signal['score'] >= min_score:
                        return {'status': 'PASS', 'data': signal, 'has_issues': bool(has_issues)}
                    else:
                        return {'status': 'REJECT', 'reason': 'score', 'score': signal['score']}
                else:
                    # This should rarely happen with robust engine
                    return {'status': 'REJECT', 'reason': 'no_signal'}
            except Exception as e:
                logger.error(f"Error scanning {ticker}: {e}")
                return {'status': 'ERROR', 'error': str(e)}

        with ThreadPoolExecutor(max_workers=data.get('max_workers', 10)) as executor:
            futures = {executor.submit(scan_ticker, t): t for t in tickers}
            for future in as_completed(futures):
                ticker_name = futures[future]
                with scan_lock: scan_progress['current'] += 1
                
                res = future.result()
                
                if res['status'] == 'PASS':
                    s = res['data']
                    issues_str = f" (⚠️ {len(s.get('data_issues', []))} issues)" if s.get('data_issues') else ""
                    logger.info(f"✅ {s['ticker']}: Score {s['score']:.1f}{issues_str}")
                    
                    j = get_journal()
                    sid = j.log_signal(s)
                    
                    # Get price and change from engine output
                    price = s.get('price', s['exec']['entry'])
                    change_pct = s.get('change_pct', 0)
                    
                    # Formatted result object
                    result_entry = {
                        'ticker': s['ticker'],
                        'score': s['score'],
                        'direction': s['direction'],
                        'price': price,
                        'change_pct': change_pct,
                        'summary': generate_summary(s),
                        'components': s['components'],
                        'entry': s['exec']['entry'],
                        'sl': s['exec']['sl'],
                        'tp1': s['fib']['tp1'],
                        'tp2': s['fib']['tp2'],
                        'risk': s['exec']['risk'],
                        'qty': s['exec']['qty'],
                        'leverage': s['exec']['lev'],
                        
                        # FIX: Clean the trade type so UI filters recognize it
                        'trade_type': clean_trade_type(s['classification']['type']),
                        
                        'regime': s['regime'],
                        'backtest': s['backtest'],
                        'matrix': s['matrix'],
                        'alpha': s['alpha'],
                        'ob': s['ob'],
                        'sentiment': s['sentiment'],
                        'structure': s['structure'],
                        'vol_profile': s['vol_profile'],
                        'sr_levels': s.get('sr_levels', {}),
                        'fib_levels': s.get('fib_levels', {}),
                        'journal_id': sid,
                        'data_issues': len(s.get('data_issues', []))  # Include issue count for UI
                    }
                    
                    results.append(result_entry)
                    
                    # UPDATE SHARED LIST FOR UI STREAMING
                    with scan_lock:
                        scan_results.append(result_entry)
                    
                    if res.get('has_issues'):
                        rejected['data_issues'] += 1
                        
                elif res['status'] == 'REJECT':
                    if res['reason'] == 'score':
                        rejected['below_score'] += 1
                        logger.debug(f"❌ {ticker_name}: Score {res.get('score', 0):.1f} < {min_score}")
                    else: 
                        rejected['no_signal'] += 1
                        logger.warning(f"⚠️ {ticker_name}: No signal returned")
                else:
                    rejected['error'] += 1
                    logger.error(f"💥 {ticker_name}: {res.get('error', 'Unknown error')}")

        with scan_lock: scan_progress['scanning'] = False
        
        # Log summary
        logger.info(f"Scan complete: {len(results)} signals found, {rejected['below_score']} below score, {rejected['no_signal']} no signal, {rejected['error']} errors")
        
        return jsonify({
            'success': True, 
            'signals': results, 
            'count': len(results), 
            'rejected': rejected,
            'total_scanned': len(tickers)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        with scan_lock: scan_progress['scanning'] = False
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/search-token', methods=['POST'])
def search_token():
    try:
        data = request.json
        symbol = validate_symbol(data.get('symbol', ''))
        
        if not symbol:
            return jsonify({'success': False, 'message': 'Invalid symbol format. Use format like BTC or BTC/USDT'}), 400
            
        exchange = get_exchange(UserConfig.EXCHANGE_ID)
        fetcher = DataFetcher()
        context = fetcher.fetch_market_context(exchange=exchange)
        signal = analyze_ticker(symbol, context, exchange=exchange)
        if signal:
            j = get_journal()
            sid = j.log_signal(signal)
            return jsonify({
                'success': True,
                'analysis': {
                    'ticker': signal['ticker'], 'score': signal['score'], 'direction': signal['direction'],
                    'summary': generate_summary(signal), 'components': signal['components'],
                    'matrix': signal['matrix'], 'regime': signal['regime'], 'backtest': signal['backtest'],
                    'alpha': signal['alpha'], 'ob': signal['ob'], 'sentiment': signal['sentiment'],
                    'structure': signal['structure'], 'vol_profile': signal['vol_profile'],
                    'entry': signal['exec']['entry'], 'sl': signal['exec']['sl'],
                    'tp1': signal['fib']['tp1'], 'tp2': signal['fib']['tp2'],
                    'risk': signal['exec']['risk'], 'qty': signal['exec']['qty'],
                    'leverage': signal['exec']['lev']
                },
                'journal_id': sid
            })
        else: 
            return jsonify({'success': False, 'message': 'No signal generated for this token.'})
    except Exception as e: 
        logger.error(f"Search token error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/analysis/<path:ticker>', methods=['GET'])
def get_analysis(ticker):
    try:
        if ':' in ticker: ticker = ticker.split(':')[0]
        ticker = ticker.upper()
        if '/' not in ticker: ticker = f"{ticker}/USDT"
        exchange = get_exchange(UserConfig.EXCHANGE_ID)
        fetcher = DataFetcher()
        context = fetcher.fetch_market_context(exchange=exchange)
        signal = analyze_ticker(ticker, context, exchange=exchange)
        if signal:
            return jsonify({
                'success': True,
                'ticker': signal['ticker'], 'score': signal['score'], 'direction': signal['direction'],
                'summary': generate_summary(signal), 'components': signal['components'],
                'matrix': signal['matrix'], 'regime': signal['regime'], 'backtest': signal['backtest'],
                'alpha': signal['alpha'], 'ob': signal['ob'], 'sentiment': signal['sentiment'],
                'structure': signal['structure'], 'vol_profile': signal['vol_profile'],
                'entry': signal['exec']['entry'], 'sl': signal['exec']['sl'],
                'tp1': signal['fib']['tp1'], 'tp2': signal['fib']['tp2'],
                'risk': signal['exec']['risk'], 'qty': signal['exec']['qty'],
                'leverage': signal['exec']['lev'],
                'momentum': signal.get('momentum', {}),
                'classification': signal.get('classification', {}),
                'geo': signal.get('geo', ''),
                'fib': signal.get('fib', {}),
                'exec': signal.get('exec', {})
            })
        else: return jsonify({'success': False, 'error': 'No signal generated'}), 404
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/deep-analysis/<path:ticker>', methods=['GET'])
def get_deep_analysis(ticker):
    """Comprehensive analysis with all indicator details for the deep scan modal"""
    import math
    
    def safe_num(val, default=0):
        if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
            return default
        return val
    
    try:
        if ':' in ticker: ticker = ticker.split(':')[0]
        ticker = ticker.upper()
        if '/' not in ticker: ticker = f"{ticker}/USDT"
        
        exchange = get_exchange(UserConfig.EXCHANGE_ID)
        fetcher = DataFetcher()
        context = fetcher.fetch_market_context(exchange=exchange)
        
        # Fetch raw data for detailed analysis
        result = fetcher.fetch_ticker_data(ticker, exchange=exchange)
        if not result:
            return jsonify({'success': False, 'error': 'Could not fetch data'}), 400
        
        if len(result) == 4:
            dfs, ob, funding, issues = result
        else:
            dfs, ob, funding = result
            issues = []
        
        # Get main signal
        signal = analyze_ticker(ticker, context, exchange=exchange)
        if not signal:
            return jsonify({'success': False, 'error': 'Analysis failed'}), 400
        
        # Calculate detailed indicators for each timeframe
        import pandas as pd
        import math
        
        def calc_indicators(df, tf_name):
            """Calculate all indicators for a timeframe"""
            if df is None or len(df) < 50:
                return None
            
            try:
                close = df['close']
                high = df['high']
                low = df['low']
                volume = df['vol']  # Column is 'vol' not 'volume'
                current_price = close.iloc[-1]
                
                # EMAs
                ema9 = close.ewm(span=9).mean()
                ema20 = close.ewm(span=20).mean()
                ema50 = close.ewm(span=50).mean()
                ema200 = close.ewm(span=200).mean() if len(close) >= 200 else close.ewm(span=len(close)).mean()
                
                # RSI
                delta = close.diff()
                gain = (delta.where(delta > 0, 0)).rolling(14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
                loss = loss.replace(0, 0.0001)
                rsi = 100 - (100 / (1 + gain/loss))
                
                # MACD
                ema12 = close.ewm(span=12).mean()
                ema26 = close.ewm(span=26).mean()
                macd_line = ema12 - ema26
                macd_signal = macd_line.ewm(span=9).mean()
                macd_hist = macd_line - macd_signal
                
                # Bollinger Bands
                bb_ma = close.rolling(20).mean()
                bb_std = close.rolling(20).std()
                bb_upper = bb_ma + (2 * bb_std)
                bb_lower = bb_ma - (2 * bb_std)
                bb_width = ((bb_upper - bb_lower) / (bb_ma + 0.0001) * 100)
                bb_denom = (bb_upper - bb_lower).replace(0, 0.0001)
                bb_pct = (close - bb_lower) / bb_denom * 100
                
                # ATR
                tr = pd.concat([high-low, abs(high-close.shift()), abs(low-close.shift())], axis=1).max(axis=1)
                atr = tr.rolling(14).mean()
                atr_pct = (atr / (close + 0.0001) * 100)
                
                # Stochastic
                lowest_low = low.rolling(14).min()
                highest_high = high.rolling(14).max()
                stoch_denom = (highest_high - lowest_low).replace(0, 0.0001)
                stoch_k = ((close - lowest_low) / stoch_denom * 100)
                stoch_d = stoch_k.rolling(3).mean()
                
                # ADX
                dm_plus = high.diff()
                dm_minus = -low.diff()
                dm_plus = dm_plus.where((dm_plus > dm_minus) & (dm_plus > 0), 0)
                dm_minus = dm_minus.where((dm_minus > dm_plus) & (dm_minus > 0), 0)
                atr_14 = tr.rolling(14).mean().replace(0, 0.0001)
                di_plus = 100 * (dm_plus.rolling(14).mean() / atr_14)
                di_minus = 100 * (dm_minus.rolling(14).mean() / atr_14)
                dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus + 0.0001)
                adx = dx.rolling(14).mean()
                
                # OBV
                obv = (volume * ((close > close.shift()).astype(int) - (close < close.shift()).astype(int))).cumsum()
                obv_sma = obv.rolling(20).mean()
                
                # VWAP (intraday proxy) - prevent division by zero
                vol_cumsum = volume.cumsum().replace(0, 0.0001)
                vwap = (volume * (high + low + close) / 3).cumsum() / vol_cumsum
                
                # MFI
                typical_price = (high + low + close) / 3
                money_flow = typical_price * volume
                positive_flow = money_flow.where(typical_price > typical_price.shift(), 0).rolling(14).sum()
                negative_flow = money_flow.where(typical_price < typical_price.shift(), 0).rolling(14).sum()
                mfi = 100 - (100 / (1 + positive_flow / (negative_flow + 0.0001)))
                
                # Williams %R - prevent division by zero
                wr_denom = (highest_high - lowest_low).replace(0, 0.0001)
                williams_r = ((highest_high - close) / wr_denom * -100)
                
                # CCI - prevent division by zero
                tp = (high + low + close) / 3
                tp_std = tp.rolling(20).std().replace(0, 0.0001)
                cci = (tp - tp.rolling(20).mean()) / (0.015 * tp_std)
                
                # ROC - prevent division by zero
                close_shift = close.shift(12).replace(0, 0.0001)
                roc = ((close - close.shift(12)) / close_shift * 100)
                
                # Volume analysis - prevent division by zero
                vol_sma = volume.rolling(20).mean()
                vol_sma_safe = vol_sma.replace(0, 0.0001)
                vol_ratio = volume / vol_sma_safe
                
                # Safe accessor for last values
                def safe_last(series, default=0):
                    try:
                        val = series.iloc[-1]
                        if pd.isna(val) or (isinstance(val, float) and (math.isinf(val) or math.isnan(val))):
                            return default
                        return val
                    except:
                        return default
                
                # Get safe values for comparisons
                rsi_val = safe_last(rsi, 50)
                vol_ratio_val = safe_last(vol_ratio, 1.0)
                cci_val = safe_last(cci, 0)
                roc_val = safe_last(roc, 0)
                stoch_k_val = safe_last(stoch_k, 50)
                williams_r_val = safe_last(williams_r, -50)
                mfi_val = safe_last(mfi, 50)
                adx_val = safe_last(adx, 20)
                
                return {
                    'price': safe_num(current_price),
                    'change_pct': safe_num((current_price - close.iloc[-2]) / close.iloc[-2] * 100 if len(close) > 1 else 0),
                    'ema': {
                        'ema9': safe_num(ema9.iloc[-1]),
                        'ema20': safe_num(ema20.iloc[-1]),
                        'ema50': safe_num(ema50.iloc[-1]),
                        'ema200': safe_num(ema200.iloc[-1]),
                        'trend': 'BULLISH' if current_price > safe_last(ema20) > safe_last(ema50) else ('BEARISH' if current_price < safe_last(ema20) < safe_last(ema50) else 'NEUTRAL'),
                        'score': 100 if current_price > safe_last(ema9) > safe_last(ema20) > safe_last(ema50) else (0 if current_price < safe_last(ema9) < safe_last(ema20) < safe_last(ema50) else 50)
                    },
                    'rsi': {
                        'value': safe_num(rsi_val),
                        'prev': safe_num(rsi.iloc[-2] if len(rsi) > 1 else 50),
                        'status': 'OVERBOUGHT' if rsi_val > 70 else ('OVERSOLD' if rsi_val < 30 else 'NEUTRAL'),
                        'score': max(0, min(100, 100 - abs(50 - rsi_val) * 2)) if 30 <= rsi_val <= 70 else (80 if rsi_val < 30 else 20)
                    },
                    'macd': {
                        'line': safe_num(macd_line.iloc[-1]),
                        'signal': safe_num(macd_signal.iloc[-1]),
                        'histogram': safe_num(macd_hist.iloc[-1]),
                        'prev_hist': safe_num(macd_hist.iloc[-2]) if len(macd_hist) > 1 else 0,
                        'cross': 'BULLISH' if safe_last(macd_line) > safe_last(macd_signal) else 'BEARISH',
                        'momentum': 'INCREASING' if len(macd_hist) > 1 and safe_last(macd_hist) > macd_hist.iloc[-2] else 'DECREASING',
                        'score': 75 if safe_last(macd_line) > safe_last(macd_signal) else 25
                    },
                    'bb': {
                        'upper': safe_num(bb_upper.iloc[-1]),
                        'middle': safe_num(bb_ma.iloc[-1]),
                        'lower': safe_num(bb_lower.iloc[-1]),
                        'width': safe_num(bb_width.iloc[-1]),
                        'pct_b': safe_num(bb_pct.iloc[-1]),
                        'status': 'ABOVE' if current_price > safe_last(bb_upper) else ('BELOW' if current_price < safe_last(bb_lower) else 'WITHIN'),
                        'score': 30 if current_price > safe_last(bb_upper) else (70 if current_price < safe_last(bb_lower) else 50)
                    },
                    'stoch': {
                        'k': safe_num(stoch_k_val),
                        'd': safe_num(safe_last(stoch_d, 50)),
                        'status': 'OVERBOUGHT' if stoch_k_val > 80 else ('OVERSOLD' if stoch_k_val < 20 else 'NEUTRAL'),
                        'cross': 'BULLISH' if stoch_k_val > safe_last(stoch_d, 50) else 'BEARISH',
                        'score': 80 if stoch_k_val < 20 else (20 if stoch_k_val > 80 else 50)
                    },
                    'adx': {
                        'value': safe_num(adx_val),
                        'di_plus': safe_num(safe_last(di_plus, 25)),
                        'di_minus': safe_num(safe_last(di_minus, 25)),
                        'trend_strength': 'STRONG' if adx_val > 25 else 'WEAK',
                        'direction': 'BULLISH' if safe_last(di_plus, 25) > safe_last(di_minus, 25) else 'BEARISH',
                        'score': min(100, adx_val * 2) if safe_last(di_plus, 25) > safe_last(di_minus, 25) else max(0, 100 - adx_val * 2)
                    },
                    'atr': {
                        'value': safe_num(atr.iloc[-1]),
                        'pct': safe_num(atr_pct.iloc[-1]),
                        'volatility': 'HIGH' if safe_last(atr_pct, 2) > 3 else ('LOW' if safe_last(atr_pct, 2) < 1 else 'NORMAL')
                    },
                    'obv': {
                        'value': safe_num(obv.iloc[-1]),
                        'sma': safe_num(obv_sma.iloc[-1]),
                        'trend': 'BULLISH' if safe_last(obv) > safe_last(obv_sma) else 'BEARISH',
                        'score': 70 if safe_last(obv) > safe_last(obv_sma) else 30
                    },
                    'vwap': {
                        'value': safe_num(vwap.iloc[-1]),
                        'position': 'ABOVE' if current_price > safe_last(vwap) else 'BELOW',
                        'score': 70 if current_price > safe_last(vwap) else 30
                    },
                    'mfi': {
                        'value': safe_num(mfi_val),
                        'status': 'OVERBOUGHT' if mfi_val > 80 else ('OVERSOLD' if mfi_val < 20 else 'NEUTRAL'),
                        'score': 80 if mfi_val < 20 else (20 if mfi_val > 80 else 50)
                    },
                    'williams_r': {
                        'value': safe_num(williams_r_val),
                        'status': 'OVERBOUGHT' if williams_r_val > -20 else ('OVERSOLD' if williams_r_val < -80 else 'NEUTRAL'),
                        'score': 80 if williams_r_val < -80 else (20 if williams_r_val > -20 else 50)
                    },
                    'cci': {
                        'value': safe_num(cci_val),
                        'status': 'OVERBOUGHT' if cci_val > 100 else ('OVERSOLD' if cci_val < -100 else 'NEUTRAL'),
                        'score': 70 if cci_val < -100 else (30 if cci_val > 100 else 50)
                    },
                    'roc': {
                        'value': safe_num(roc_val),
                        'momentum': 'BULLISH' if roc_val > 0 else 'BEARISH',
                        'score': min(100, max(0, 50 + roc_val * 5))
                    },
                    'volume': {
                        'current': safe_num(volume.iloc[-1]),
                        'avg': safe_num(vol_sma.iloc[-1]),
                        'ratio': safe_num(vol_ratio_val),
                        'status': 'HIGH' if vol_ratio_val > 1.5 else ('LOW' if vol_ratio_val < 0.5 else 'NORMAL'),
                        'score': min(100, vol_ratio_val * 50) if vol_ratio_val > 1 else vol_ratio_val * 50
                    }
                }
            except Exception as e:
                logger.error(f"Error calculating indicators for {tf_name}: {e}")
                return None
        
        # Calculate for each timeframe
        timeframe_data = {}
        for tf in ['5m', '15m', '1h', '4h', '1d']:
            if tf in dfs and dfs[tf] is not None:
                timeframe_data[tf] = calc_indicators(dfs[tf], tf)
            else:
                timeframe_data[tf] = None
        
        # Calculate aggregate scores
        def aggregate_indicator(indicator_name, sub_key='score'):
            scores = []
            for tf in ['5m', '15m', '1h', '4h', '1d']:
                if timeframe_data.get(tf) and timeframe_data[tf].get(indicator_name):
                    scores.append(timeframe_data[tf][indicator_name].get(sub_key, 50))
            return sum(scores) / len(scores) if scores else 50
        
        aggregate = {
            'ema': aggregate_indicator('ema'),
            'rsi': aggregate_indicator('rsi'),
            'macd': aggregate_indicator('macd'),
            'bb': aggregate_indicator('bb'),
            'stoch': aggregate_indicator('stoch'),
            'adx': aggregate_indicator('adx'),
            'obv': aggregate_indicator('obv'),
            'vwap': aggregate_indicator('vwap'),
            'mfi': aggregate_indicator('mfi'),
            'williams_r': aggregate_indicator('williams_r'),
            'cci': aggregate_indicator('cci'),
            'roc': aggregate_indicator('roc'),
            'volume': aggregate_indicator('volume')
        }
        
        overall_score = sum(aggregate.values()) / len(aggregate)
        
        return jsonify({
            'success': True,
            'ticker': ticker,
            'signal': {
                'direction': signal['direction'],
                'score': signal['score'],
                'components': signal['components'],
                'regime': signal['regime'],
                'structure': signal['structure'],
                'alpha': signal['alpha'],
                'ob': signal['ob'],
                'sentiment': signal['sentiment'],
                'vol_profile': signal['vol_profile'],
                'classification': signal.get('classification', {}),
                'geo': signal.get('geo', ''),
                'backtest': signal['backtest'],
                'sr_levels': signal.get('sr_levels', {}),
                'fib_levels': signal.get('fib_levels', {})
            },
            'execution': {
                'entry': signal['exec']['entry'],
                'sl': signal['exec']['sl'],
                'tp1': signal['fib']['tp1'],
                'tp2': signal['fib']['tp2'],
                'risk': signal['exec']['risk'],
                'qty': signal['exec']['qty'],
                'leverage': signal['exec']['lev']
            },
            'timeframes': timeframe_data,
            'aggregate': aggregate,
            'overall_score': overall_score,
            'summary': generate_summary(signal),
            'funding_rate': safe_num(funding) if funding else None,
            'data_issues': issues
        })
        
    except Exception as e:
        logger.error(f"Deep analysis error for {ticker}: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/backtest/<path:ticker>', methods=['POST'])
def run_individual_backtest(ticker):
    """Run backtest for a single token - useful when backtest is disabled globally"""
    
    def safe_float(val, default=0):
        """Convert float to JSON-safe value (handle Infinity/NaN)"""
        import math
        if val is None or (isinstance(val, float) and (math.isinf(val) or math.isnan(val))):
            return default
        return round(val, 2)
    
    try:
        if ':' in ticker: ticker = ticker.split(':')[0]
        ticker = ticker.upper()
        if '/' not in ticker: ticker = f"{ticker}/USDT"
        
        data = request.json or {}
        direction = data.get('direction', 'LONG')
        
        exchange = get_exchange(UserConfig.EXCHANGE_ID)
        fetcher = DataFetcher()
        
        # Fetch data for this ticker
        result = fetcher.fetch_ticker_data(ticker, exchange=exchange)
        if not result or (isinstance(result, tuple) and not result[0]):
            return jsonify({'success': False, 'error': 'Could not fetch data for ticker'}), 400
        
        # Handle both old (3 values) and new (4 values with issues) return format
        if len(result) == 4:
            dfs, ob, funding, issues = result
        else:
            dfs, ob, funding = result
            issues = []
        
        if '1h' not in dfs:
            return jsonify({'success': False, 'error': 'Missing 1h timeframe data'}), 400
        
        df = dfs['1h']
        
        # Calculate ATR
        atr = (df['high'] - df['low']).mean()
        
        # Determine regime
        try:
            high = df['high']
            low = df['low']
            close = df['close']
            import pandas as pd
            tr = pd.concat([high-low, abs(high-close.shift()), abs(low-close.shift())], axis=1).max(axis=1)
            dm_p = high.diff()
            dm_m = low.diff()
            denominator = dm_p + dm_m
            denominator = denominator.replace(0, 0.0001)
            dx = 100 * abs(dm_p - dm_m) / denominator
            adx = dx.rolling(14).mean().iloc[-1]
            regime = "TRENDING" if adx > 25 else "RANGING"
        except:
            regime = "RANGING"
            adx = 20
        
        # Run backtest
        try:
            from advanced_backtesting import run_advanced_backtest, AdvancedBacktester
            
            backtester = AdvancedBacktester()
            results = backtester.run_backtest(df, regime, direction)
            strategy_type = backtester.select_strategy(regime)
            summary = backtester.get_summary_string(results, strategy_type)
            
            return jsonify({
                'success': True,
                'ticker': ticker,
                'direction': direction,
                'regime': f"{regime} (ADX {safe_float(adx, 20):.1f})",
                'backtest': {
                    'status': results.status,
                    'summary': summary,
                    'metrics': {
                        'total_trades': results.total_trades,
                        'win_rate': safe_float(results.win_rate * 100, 0),
                        'profit_factor': safe_float(results.profit_factor, 0),
                        'sharpe_ratio': safe_float(results.sharpe_ratio, 0),
                        'max_drawdown_pct': safe_float(results.max_drawdown_pct * 100, 0),
                        'expectancy': safe_float(results.expectancy, 0),
                        'avg_win': safe_float(results.avg_win, 0),
                        'avg_loss': safe_float(results.avg_loss, 0)
                    },
                    'fail_reason': results.fail_reason if results.status == 'FAILED' else None
                }
            })
        except ImportError:
            return jsonify({'success': False, 'error': 'Backtest module not available'}), 500
        except Exception as e:
            logger.error(f"Backtest error for {ticker}: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
            
    except Exception as e:
        logger.error(f"Individual backtest error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring"""
    try:
        db_status = "connected" if journal else "not initialized"
        exchange_status = "ok" if exchange_cache else "no connections"
        
        return jsonify({
            'status': 'healthy',
            'database': db_status,
            'exchanges': exchange_status,
            'cached_exchanges': list(exchange_cache.keys()),
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

if __name__ == '__main__':
    print("="*70)
    print("MTF CRYPTO SCANNER v4.1 - SERVER STARTED (PATCHED)")
    print("✅ Real-Time Streaming & UI Filters Fixed")
    print("✅ Security patches applied")
    print("✅ Error handling improved")
    print("🚀 Server running at: http://localhost:8000")
    print("🏥 Health check at: http://localhost:8000/health")
    print("="*70)
    
    # Use environment variable for debug mode (default: False for security)
    DEBUG = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    if DEBUG:
        logger.warning("⚠️ Running in DEBUG mode - not for production!")
    
    app.run(host='0.0.0.0', port=8000, debug=DEBUG, use_reloader=False)