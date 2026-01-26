"""
MTF CRYPTO SCANNER v5.0 - SERVER
=================================
Upgraded server with full v5 UI support and comprehensive API endpoints.

Features:
- Modular scoring model system with hot-swappable models
- Real-time signal streaming via SSE
- User preset management for custom models
- Deep analysis with all technical indicators
- Derivatives data integration (Funding Rate, Open Interest)
- Backtest integration
- Sentiment analysis endpoint
- Time filter status
- Market data ticker

Performance Optimizations:
- OHLCV data caching with TTL
- Parallel timeframe fetching
- Indicator result caching
- Connection pooling for exchanges
"""

from flask import Flask, jsonify, request, send_file, Response, make_response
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
import requests
import math
from functools import lru_cache
from collections import OrderedDict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==============================================================================
# PERFORMANCE: CACHING INFRASTRUCTURE
# ==============================================================================

class TTLCache:
    """Thread-safe cache with time-to-live expiration"""
    def __init__(self, maxsize=500, ttl_seconds=30):
        self.maxsize = maxsize
        self.ttl = ttl_seconds
        self._cache = OrderedDict()
        self._timestamps = {}
        self._lock = threading.Lock()
        self._hits = 0
        self._misses = 0
    
    def get(self, key):
        with self._lock:
            if key in self._cache:
                # Check if expired
                if time.time() - self._timestamps[key] < self.ttl:
                    # Move to end (LRU)
                    self._cache.move_to_end(key)
                    self._hits += 1
                    return self._cache[key]
                else:
                    # Expired, remove
                    del self._cache[key]
                    del self._timestamps[key]
            self._misses += 1
            return None
    
    def set(self, key, value):
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
            self._cache[key] = value
            self._timestamps[key] = time.time()
            # Evict oldest if over size
            while len(self._cache) > self.maxsize:
                oldest = next(iter(self._cache))
                del self._cache[oldest]
                del self._timestamps[oldest]
    
    def clear(self):
        with self._lock:
            self._cache.clear()
            self._timestamps.clear()
    
    def stats(self):
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0
        return {'hits': self._hits, 'misses': self._misses, 'hit_rate': f'{hit_rate:.1f}%', 'size': len(self._cache)}

# Initialize caches
ohlcv_cache = TTLCache(maxsize=200, ttl_seconds=15)  # 15 second TTL for OHLCV
indicator_cache = TTLCache(maxsize=100, ttl_seconds=30)  # 30 second TTL for indicators
analysis_cache = TTLCache(maxsize=50, ttl_seconds=20)  # 20 second TTL for full analysis

# Thread pool for parallel fetching
fetch_executor = ThreadPoolExecutor(max_workers=10)

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ==============================================================================
# MODELS PACKAGE IMPORT
# ==============================================================================

# Try to import the models package
try:
    from models import (
        get_registry, set_active_model, get_active_model,
        register_all_models, ModelCategory
    )
    MODELS_PACKAGE_AVAILABLE = True
    logger.info("✅ Models package loaded successfully")
except ImportError as e:
    MODELS_PACKAGE_AVAILABLE = False
    logger.warning(f"⚠️ Models package not available: {e}")

# ==============================================================================
# MODULE IMPORTS
# ==============================================================================

# Import MTF Engine
try:
    from mtf_engine_v4_robust import analyze_ticker, DataFetcher, UserConfig
    logger.info("✅ Using ROBUST engine (mtf_engine_v4_robust.py)")
    ENGINE_AVAILABLE = True
except ImportError:
    try:
        from mtf_engine_v4 import analyze_ticker, DataFetcher, UserConfig
        logger.warning("⚠️ Using original engine (mtf_engine_v4.py)")
        ENGINE_AVAILABLE = True
    except ImportError as e:
        logger.error(f"❌ No engine available: {e}")
        ENGINE_AVAILABLE = False
        
        # Minimal fallback
        class UserConfig:
            EXCHANGE_ID = 'okx'
            WORKER_COUNT = 10
            BACKTEST_ENABLED = False
            FIXED_RISK_USD = 100.0
        
        class DataFetcher:
            def __init__(self): pass
            def fetch_market_context(self, exchange=None): return {}
        
        def analyze_ticker(ticker, context=None, exchange=None, run_backtest=False):
            return None

# Import time filter
try:
    from time_filter import TradingTimeFilter, TradingHoursConfig
    TIME_FILTER_AVAILABLE = True
except ImportError:
    TIME_FILTER_AVAILABLE = False
    TradingTimeFilter = None

# Import trade journal
try:
    from trade_journal import TradeJournal
    JOURNAL_AVAILABLE = True
except ImportError:
    JOURNAL_AVAILABLE = False
    TradeJournal = None

# Import derivatives data
try:
    from derivatives_data import get_derivatives_data
    DERIVATIVES_AVAILABLE = True
except ImportError:
    DERIVATIVES_AVAILABLE = False
    def get_derivatives_data(symbol):
        return {'funding_rate': None, 'oi_value': None, 'oi_change': 0}

# ==============================================================================
# FLASK APP INITIALIZATION
# ==============================================================================

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# ==============================================================================
# GLOBAL STATE
# ==============================================================================

# Exchange cache
exchange_cache = {}

# Time filter instance
time_filter = TradingTimeFilter() if TIME_FILTER_AVAILABLE else None

# Trade journal
journal = None

# Scan state
scan_progress = {'current': 0, 'total': 0, 'scanning': False}
scan_results = []
scan_lock = threading.Lock()

# Active model (simplified - in production, use the full modular system)
active_model = {
    'id': 'mtf_engine_v4',
    'name': 'MTF Engine v4',
    'description': 'Original multi-timeframe technical analysis engine',
    'category': 'technical',
    'version': '4.2.4',
    'requires_api_key': False,
    'data_sources': ['CCXT Exchange Data', 'CryptoPanic RSS', 'Order Book']
}

# User presets storage
user_presets = {}

# ==============================================================================
# UTILITY FUNCTIONS
# ==============================================================================

def get_exchange(exchange_id='okx'):
    """Get or create exchange instance with optimized connection pool"""
    if exchange_id not in exchange_cache:
        try:
            exchange_class = getattr(ccxt, exchange_id)
            # Create exchange with larger connection pool for parallel scanning
            exchange_cache[exchange_id] = exchange_class({
                'enableRateLimit': True,
                'options': {
                    'defaultType': 'future',
                    # Increase connection pool for parallel requests
                    'warnOnFetchOpenOrdersWithoutSymbol': False,
                },
                # Increase timeout for busy periods
                'timeout': 30000,
            })
            
            # Configure requests session with larger connection pool
            import requests
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            
            session = requests.Session()
            # Increase pool connections and size significantly
            adapter = HTTPAdapter(
                pool_connections=50,  # Number of connection pools
                pool_maxsize=50,      # Connections per pool
                max_retries=Retry(total=2, backoff_factor=0.1)
            )
            session.mount('http://', adapter)
            session.mount('https://', adapter)
            exchange_cache[exchange_id].session = session
            
            logger.info(f"Created exchange instance: {exchange_id} (pool_size=50)")
        except Exception as e:
            logger.warning(f"Failed to create {exchange_id}, using OKX: {e}")
            exchange_cache[exchange_id] = ccxt.okx({'enableRateLimit': True})
    return exchange_cache[exchange_id]


def fetch_ohlcv_cached(exchange, ticker, timeframe, limit=100):
    """Fetch OHLCV data with caching"""
    cache_key = f"{exchange.id}:{ticker}:{timeframe}:{limit}"
    
    # Check cache first
    cached = ohlcv_cache.get(cache_key)
    if cached is not None:
        return cached
    
    # Fetch from exchange
    try:
        ohlcv = exchange.fetch_ohlcv(ticker, timeframe, limit=limit)
        if ohlcv and len(ohlcv) > 0:
            ohlcv_cache.set(cache_key, ohlcv)
            return ohlcv
    except Exception as e:
        logger.debug(f"OHLCV fetch error {ticker}/{timeframe}: {e}")
    
    return None


def fetch_all_timeframes_parallel(exchange, ticker, timeframes_config):
    """
    Fetch OHLCV data for multiple timeframes in parallel.
    
    Args:
        exchange: CCXT exchange instance
        ticker: Trading pair symbol
        timeframes_config: Dict of {timeframe: limit} e.g. {'5m': 100, '1h': 100}
    
    Returns:
        Dict of {timeframe: DataFrame or None}
    """
    results = {}
    
    def fetch_single(tf, limit):
        ohlcv = fetch_ohlcv_cached(exchange, ticker, tf, limit)
        if ohlcv and len(ohlcv) >= 30:
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            return tf, df
        return tf, None
    
    # Submit all fetches in parallel
    futures = []
    for tf, limit in timeframes_config.items():
        future = fetch_executor.submit(fetch_single, tf, limit)
        futures.append(future)
    
    # Collect results
    for future in as_completed(futures, timeout=10):
        try:
            tf, df = future.result()
            results[tf] = df
        except Exception as e:
            logger.debug(f"Parallel fetch error: {e}")
    
    return results

def validate_symbol(symbol):
    """Validate and sanitize trading symbol"""
    if not symbol or len(symbol) > 30:
        return None
    symbol = symbol.strip().upper()
    if ':' in symbol:
        symbol = symbol.split(':')[0]
    if not re.match(r'^[A-Z0-9]+(/[A-Z]+)?$', symbol):
        return None
    if '/' not in symbol:
        symbol = f"{symbol}/USDT"
    return symbol

def clean_trade_type(raw_type):
    """Clean trade type string (remove emojis)"""
    if not raw_type:
        return "SWING"
    # Remove emojis and extra characters
    cleaned = re.sub(r'[^\w\s]', '', str(raw_type)).strip().upper()
    return cleaned if cleaned else "SWING"

def safe_float(val, default=0):
    """Safely convert to float"""
    if val is None:
        return default
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (TypeError, ValueError):
        return default

def cleanup_resources():
    """Cleanup on shutdown"""
    global journal, exchange_cache
    if journal:
        try:
            journal.close()
        except:
            pass
    exchange_cache.clear()
    logger.info("Resources cleaned up")

atexit.register(cleanup_resources)

# ==============================================================================
# HTML ROUTES
# ==============================================================================

@app.route('/')
def home():
    """Serve the v5 scanner UI"""
    response = make_response(send_file('mtf_scanner_v5.html'))
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    return response

@app.route('/v5')
def v5_page():
    """Explicit v5 route"""
    return home()

@app.route('/legacy')
def legacy_page():
    """Serve legacy v4.2 UI if available"""
    try:
        return send_file('scanner_v42_fresh.html')
    except:
        return home()

# ==============================================================================
# MARKET DATA ROUTES
# ==============================================================================

@app.route('/market-data', methods=['GET'])
def market_data():
    """Get BTC, ETH, SOL prices and BTC dominance"""
    try:
        exchange = get_exchange('okx')
        
        result = {}
        
        # Fetch major coins
        for symbol, key in [('BTC/USDT', 'BTC'), ('ETH/USDT', 'ETH'), ('SOL/USDT', 'SOL')]:
            try:
                ticker = exchange.fetch_ticker(symbol)
                result[key] = {
                    'price': safe_float(ticker.get('last', 0)),
                    'change': safe_float(ticker.get('percentage', 0))
                }
            except Exception as e:
                logger.debug(f"Error fetching {symbol}: {e}")
                result[key] = {'price': 0, 'change': 0}
        
        # Fetch BTC dominance from CoinGecko
        try:
            cg_response = requests.get(
                'https://api.coingecko.com/api/v3/global',
                timeout=5
            )
            if cg_response.status_code == 200:
                cg_data = cg_response.json()
                result['BTC_DOM'] = safe_float(
                    cg_data.get('data', {}).get('market_cap_percentage', {}).get('btc', 58.0),
                    58.0
                )
            else:
                result['BTC_DOM'] = 58.0
        except Exception as e:
            logger.debug(f"Error fetching BTC dominance: {e}")
            result['BTC_DOM'] = 58.0
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Market data error: {e}")
        return jsonify({
            'BTC': {'price': 0, 'change': 0},
            'ETH': {'price': 0, 'change': 0},
            'SOL': {'price': 0, 'change': 0},
            'BTC_DOM': 58.0,
            'error': str(e)
        })

@app.route('/time-check', methods=['GET'])
def time_check():
    """Check if current time is good for trading"""
    if time_filter:
        try:
            can_trade, details = time_filter.should_trade_now()
            status_str = time_filter.get_status_string(details)
            return jsonify({
                'can_trade': can_trade,
                'status_string': status_str,
                'details': details
            })
        except Exception as e:
            logger.error(f"Time check error: {e}")
    
    return jsonify({
        'can_trade': True,
        'status_string': 'Time filter not available',
        'details': {}
    })

# ==============================================================================
# MODEL ROUTES
# ==============================================================================

@app.route('/models', methods=['GET'])
def list_models():
    """List available scoring models - uses models package if available"""
    
    # If models package is available, use it
    if MODELS_PACKAGE_AVAILABLE:
        try:
            registry = get_registry()
            registered_models = registry.list_models()
            
            return jsonify({
                'success': True,
                'active_model': registry.get_active_id() or active_model['id'],
                'models': registered_models
            })
        except Exception as e:
            logger.error(f"Error listing models from registry: {e}")
            # Fall through to static list
    
    # Fallback to static model list
    models = [
        # ===== INTERNAL TECHNICAL MODELS =====
        {
            'id': 'mtf_engine_v4',
            'name': 'MTF Engine v4',
            'description': 'Original multi-timeframe technical analysis engine with EMA, RSI, MACD, Volume, Order Flow, and Sentiment scoring',
            'category': 'technical',
            'version': '4.2.4',
            'requires_api_key': False,
            'data_sources': ['CCXT Exchange', 'Order Book', 'CryptoPanic RSS'],
            'is_active': active_model['id'] == 'mtf_engine_v4'
        },
        {
            'id': 'momentum_hunter',
            'name': 'Momentum Hunter',
            'description': 'Optimized for catching momentum moves with higher RSI and MACD weights',
            'category': 'technical',
            'version': '1.0.0',
            'requires_api_key': False,
            'data_sources': ['CCXT Exchange'],
            'is_active': active_model['id'] == 'momentum_hunter'
        },
        {
            'id': 'mean_reversion',
            'name': 'Mean Reversion',
            'description': 'Looks for oversold/overbought conditions for reversal trades',
            'category': 'technical',
            'version': '1.0.0',
            'requires_api_key': False,
            'data_sources': ['CCXT Exchange'],
            'is_active': active_model['id'] == 'mean_reversion'
        },
        
        # ===== EXTERNAL DATA PROVIDERS =====
        {
            'id': 'tradingview_ratings',
            'name': 'TradingView Ratings',
            'description': 'Aggregates TradingView technical ratings, oscillators, and moving averages consensus',
            'category': 'external',
            'version': '1.0.0',
            'requires_api_key': False,
            'data_sources': ['TradingView Widget API', 'Technical Ratings'],
            'is_active': active_model['id'] == 'tradingview_ratings'
        },
        {
            'id': 'token_metrics',
            'name': 'Token Metrics',
            'description': 'AI & Machine Learning driven analysis with price predictions and quant grades',
            'category': 'ai_analytics',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'TOKEN_METRICS_API_KEY',
            'data_sources': ['Token Metrics AI', 'ML Price Predictions', 'Quant Grades'],
            'is_active': active_model['id'] == 'token_metrics'
        },
        {
            'id': 'lunarcrush',
            'name': 'LunarCrush',
            'description': 'Social intelligence with Galaxy Score, AltRank, social engagement, and influencer tracking',
            'category': 'sentiment',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'LUNARCRUSH_API_KEY',
            'data_sources': ['LunarCrush API', 'Social Metrics', 'Galaxy Score'],
            'is_active': active_model['id'] == 'lunarcrush'
        },
        {
            'id': 'intotheblock',
            'name': 'IntoTheBlock',
            'description': 'On-chain analytics with holder composition, network health, and transaction analysis',
            'category': 'on_chain',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'ITB_API_KEY',
            'data_sources': ['IntoTheBlock API', 'On-Chain Metrics', 'Holder Analytics'],
            'is_active': active_model['id'] == 'intotheblock'
        },
        {
            'id': 'fear_greed',
            'name': 'Fear & Greed Index',
            'description': 'Crypto Fear & Greed Index combining volatility, momentum, social media, and market dominance',
            'category': 'sentiment',
            'version': '1.0.0',
            'requires_api_key': False,
            'data_sources': ['Alternative.me API', 'Market Sentiment'],
            'is_active': active_model['id'] == 'fear_greed'
        },
        {
            'id': 'glassnode_mvrv',
            'name': 'Glassnode MVRV',
            'description': 'MVRV Z-Score for detecting overvalued/undervalued market conditions based on on-chain data',
            'category': 'on_chain',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'GLASSNODE_API_KEY',
            'data_sources': ['Glassnode API', 'MVRV Z-Score', 'On-Chain Metrics'],
            'is_active': active_model['id'] == 'glassnode_mvrv'
        },
        {
            'id': 'fcas',
            'name': 'FCAS Score',
            'description': 'Fundamental Crypto Asset Score measuring developer activity, user activity, and market maturity',
            'category': 'fundamental',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'FCAS_API_KEY',
            'data_sources': ['Flipside Crypto', 'Developer Metrics', 'User Activity'],
            'is_active': active_model['id'] == 'fcas'
        },
        {
            'id': 'certik',
            'name': 'CertiK Security',
            'description': 'Security scoring based on smart contract audits, code quality, and vulnerability assessments',
            'category': 'security',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'CERTIK_API_KEY',
            'data_sources': ['CertiK Skynet', 'Audit Reports', 'Security Score'],
            'is_active': active_model['id'] == 'certik'
        },
        {
            'id': 'weiss_ratings',
            'name': 'Weiss Ratings',
            'description': 'Independent crypto ratings combining technology, adoption, and risk assessment',
            'category': 'fundamental',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'WEISS_API_KEY',
            'data_sources': ['Weiss Crypto Ratings', 'Technology Grade', 'Risk Grade'],
            'is_active': active_model['id'] == 'weiss_ratings'
        },
        {
            'id': 'baserank',
            'name': 'Baserank',
            'description': 'Aggregated analyst consensus and expert ratings from multiple research sources',
            'category': 'aggregator',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'BASERANK_API_KEY',
            'data_sources': ['Analyst Ratings', 'Expert Reviews', 'Aggregated Scores'],
            'is_active': active_model['id'] == 'baserank'
        },
        
        # ===== EXTERNAL AI MODELS =====
        {
            'id': 'gpt4_analyst',
            'name': 'GPT-4 Market Analyst',
            'description': 'OpenAI GPT-4 powered analysis combining technical indicators with AI reasoning',
            'category': 'ai',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'OPENAI_API_KEY',
            'data_sources': ['CCXT Exchange', 'GPT-4 API'],
            'is_active': active_model['id'] == 'gpt4_analyst'
        },
        {
            'id': 'claude_analyst',
            'name': 'Claude Market Analyst',
            'description': 'Anthropic Claude powered analysis with detailed reasoning chains and risk assessment',
            'category': 'ai',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'ANTHROPIC_API_KEY',
            'data_sources': ['CCXT Exchange', 'Claude API'],
            'is_active': active_model['id'] == 'claude_analyst'
        },
        {
            'id': 'deepseek_analyst',
            'name': 'DeepSeek Analyst',
            'description': 'DeepSeek AI model optimized for quantitative analysis and pattern recognition',
            'category': 'ai',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'DEEPSEEK_API_KEY',
            'data_sources': ['CCXT Exchange', 'DeepSeek API'],
            'is_active': active_model['id'] == 'deepseek_analyst'
        },
        {
            'id': 'gemini_analyst',
            'name': 'Gemini Pro Analyst',
            'description': 'Google Gemini Pro powered multi-modal analysis for charts and technical data',
            'category': 'ai',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'GOOGLE_API_KEY',
            'data_sources': ['CCXT Exchange', 'Gemini API'],
            'is_active': active_model['id'] == 'gemini_analyst'
        },
        {
            'id': 'grok_analyst',
            'name': 'Grok Market Analyst',
            'description': 'xAI Grok model with real-time market awareness and unconventional perspectives',
            'category': 'ai',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'XAI_API_KEY',
            'data_sources': ['CCXT Exchange', 'Grok API'],
            'is_active': active_model['id'] == 'grok_analyst'
        },
        
        # ===== HYBRID MODELS =====
        {
            'id': 'ensemble_consensus',
            'name': 'AI Ensemble Consensus',
            'description': 'Combines signals from multiple AI models to generate consensus scores',
            'category': 'hybrid',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'Multiple keys required',
            'data_sources': ['CCXT Exchange', 'Multiple AI APIs'],
            'is_active': active_model['id'] == 'ensemble_consensus'
        },
        {
            'id': 'full_spectrum',
            'name': 'Full Spectrum Analysis',
            'description': 'Ultimate model combining technical, on-chain, social, derivatives, and AI analysis',
            'category': 'hybrid',
            'version': '1.0.0',
            'requires_api_key': True,
            'api_key_name': 'Multiple keys required',
            'data_sources': ['All Available Sources'],
            'is_active': active_model['id'] == 'full_spectrum'
        }
    ]
    
    # Add user-saved custom models (from user_models_store)
    for model_id, model_data in user_models_store.items():
        models.append({
            'id': model_id,
            'name': model_data.get('name', 'Custom Model'),
            'description': model_data.get('description', 'Custom user-configured scoring model'),
            'category': 'custom',
            'version': '1.0.0',
            'requires_api_key': False,
            'data_sources': ['CCXT Exchange'],
            'is_user_model': True,
            'is_active': active_model['id'] == model_id
        })
    
    return jsonify({
        'success': True,
        'active_model': active_model['id'],
        'models': models
    })

@app.route('/models/<model_id>', methods=['GET'])
def get_model_info(model_id):
    """Get detailed model information"""
    
    # Try registry first
    if MODELS_PACKAGE_AVAILABLE:
        try:
            registry = get_registry()
            info = registry.get_model_info(model_id)
            if info:
                return jsonify({'success': True, 'model': info})
        except Exception as e:
            logger.debug(f"Registry lookup failed: {e}")
    
    # Fallback static info
    models_info = {
        'mtf_engine_v4': active_model,
        'momentum_hunter': {
            'id': 'momentum_hunter',
            'name': 'Momentum Hunter',
            'description': 'Optimized for catching momentum moves',
            'category': 'technical',
            'version': '1.0.0',
            'requires_api_key': False
        },
        'mean_reversion': {
            'id': 'mean_reversion',
            'name': 'Mean Reversion',
            'description': 'Reversal strategy model',
            'category': 'technical',
            'version': '1.0.0',
            'requires_api_key': False
        }
    }
    
    if model_id in models_info:
        return jsonify({'success': True, 'model': models_info[model_id]})
    
    return jsonify({'success': False, 'error': 'Model not found'}), 404

@app.route('/models/<model_id>/activate', methods=['POST'])
def activate_model(model_id):
    """Activate a scoring model"""
    global active_model
    
    # Try registry first
    if MODELS_PACKAGE_AVAILABLE:
        try:
            registry = get_registry()
            if registry.set_active(model_id):
                active_model['id'] = model_id
                active_model['name'] = registry.get_active_name() or model_id.replace('_', ' ').title()
                logger.info(f"Activated model via registry: {model_id}")
                return jsonify({
                    'success': True,
                    'message': f'Model {model_id} activated',
                    'active_model': model_id
                })
        except Exception as e:
            logger.debug(f"Registry activation failed: {e}")
    
    # Fallback activation
    active_model['id'] = model_id
    active_model['name'] = model_id.replace('_', ' ').title()
    
    logger.info(f"Activated model: {model_id}")
    
    return jsonify({
        'success': True,
        'message': f'Model {model_id} activated',
        'active_model': model_id
    })

# ==============================================================================
# PRESET ROUTES
# ==============================================================================

@app.route('/presets/indicators', methods=['GET'])
def get_indicators():
    """Get available indicators for custom presets"""
    indicators = {
        'ema_trend': {'name': 'EMA Trend', 'category': 'trend', 'default_weight': 15, 'description': 'Exponential Moving Average alignment'},
        'rsi': {'name': 'RSI', 'category': 'momentum', 'default_weight': 12, 'description': 'Relative Strength Index'},
        'macd': {'name': 'MACD', 'category': 'momentum', 'default_weight': 10, 'description': 'Moving Average Convergence Divergence'},
        'adx': {'name': 'ADX', 'category': 'trend', 'default_weight': 8, 'description': 'Average Directional Index'},
        'volume_profile': {'name': 'Volume Profile', 'category': 'volume', 'default_weight': 10, 'description': 'Volume analysis vs average'},
        'order_flow': {'name': 'Order Flow', 'category': 'volume', 'default_weight': 10, 'description': 'Order book imbalance'},
        'obv': {'name': 'OBV', 'category': 'volume', 'default_weight': 0, 'description': 'On-Balance Volume'},
        'vwap': {'name': 'VWAP', 'category': 'volume', 'default_weight': 5, 'description': 'Volume Weighted Average Price'},
        'alpha': {'name': 'Alpha', 'category': 'market', 'default_weight': 8, 'description': 'Performance vs BTC'},
        'sentiment': {'name': 'Sentiment', 'category': 'market', 'default_weight': 8, 'description': 'News sentiment analysis'},
        'funding_rate': {'name': 'Funding Rate', 'category': 'derivatives', 'default_weight': 0, 'description': 'Perpetual funding rate'},
        'open_interest': {'name': 'Open Interest', 'category': 'derivatives', 'default_weight': 0, 'description': 'Outstanding futures contracts'}
    }
    
    categories = {
        'trend': {'name': 'Trend & Momentum', 'color': '#22c55e'},
        'momentum': {'name': 'Momentum', 'color': '#3b82f6'},
        'volume': {'name': 'Volume & Flow', 'color': '#a855f7'},
        'market': {'name': 'Sentiment & Market', 'color': '#eab308'},
        'derivatives': {'name': 'Derivatives', 'color': '#06b6d4'}
    }
    
    return jsonify({
        'success': True,
        'indicators': indicators,
        'categories': categories
    })

@app.route('/presets', methods=['GET'])
def get_presets():
    """Get all user presets"""
    presets = {}
    for i in range(1, 4):
        key = f'preset_{i}'
        if key in user_presets:
            presets[key] = user_presets[key]
        else:
            presets[key] = {
                'preset_id': i,
                'name': f'User Preset {i}',
                'weights': {},
                'enabled_indicators': [],
                'configured': False
            }
    
    return jsonify({'success': True, 'presets': presets})

@app.route('/presets/<int:preset_id>', methods=['GET', 'POST'])
def handle_preset(preset_id):
    """Get or save a user preset"""
    key = f'preset_{preset_id}'
    
    if request.method == 'GET':
        if key in user_presets:
            return jsonify({'success': True, 'preset': user_presets[key]})
        return jsonify({
            'success': True,
            'preset': {
                'preset_id': preset_id,
                'name': f'User Preset {preset_id}',
                'weights': {},
                'configured': False
            }
        })
    
    # POST - save preset
    data = request.json or {}
    name = data.get('name', f'User Preset {preset_id}')
    weights = data.get('weights', {})
    
    if not weights:
        return jsonify({'success': False, 'error': 'No weights provided'}), 400
    
    total_weight = sum(w for w in weights.values() if w > 0)
    if total_weight < 10:
        return jsonify({'success': False, 'error': 'Total weight must be at least 10'}), 400
    
    user_presets[key] = {
        'preset_id': preset_id,
        'name': name,
        'weights': weights,
        'enabled_indicators': [k for k, v in weights.items() if v > 0],
        'configured': True,
        'updated_at': datetime.now(timezone.utc).isoformat()
    }
    
    logger.info(f"Saved preset {preset_id}: {name}")
    
    return jsonify({
        'success': True,
        'message': f'Preset {preset_id} saved',
        'preset': user_presets[key]
    })

# ==============================================================================
# API KEY ROUTES
# ==============================================================================

# Store API keys in memory (in production, use secure storage)
api_keys_store = {}

@app.route('/api-keys', methods=['GET'])
def list_api_keys():
    """List configured API keys (names only, not values)"""
    return jsonify({
        'success': True,
        'keys': list(api_keys_store.keys())
    })

@app.route('/api-keys', methods=['POST'])
def save_api_key():
    """Save an API key"""
    data = request.json or {}
    key_name = data.get('key_name')
    api_key = data.get('api_key')
    
    if not key_name or not api_key:
        return jsonify({'success': False, 'error': 'key_name and api_key required'}), 400
    
    api_keys_store[key_name] = api_key
    
    # Also set as environment variable for external models
    os.environ[key_name] = api_key
    
    logger.info(f"API key saved: {key_name}")
    
    return jsonify({
        'success': True,
        'message': f'API key {key_name} saved'
    })

@app.route('/api-keys/<key_name>', methods=['DELETE'])
def delete_api_key(key_name):
    """Delete an API key"""
    if key_name in api_keys_store:
        del api_keys_store[key_name]
    
    # Remove from environment
    if key_name in os.environ:
        del os.environ[key_name]
    
    logger.info(f"API key deleted: {key_name}")
    
    return jsonify({
        'success': True,
        'message': f'API key {key_name} deleted'
    })

# ==============================================================================
# USER MODEL ROUTES
# ==============================================================================

# Store user-created models
user_models_store = {}

@app.route('/user-models', methods=['GET'])
def list_user_models():
    """List all user-created models"""
    return jsonify({
        'success': True,
        'models': list(user_models_store.values())
    })

@app.route('/user-models', methods=['POST'])
def save_user_model():
    """Save a user-created model"""
    data = request.json or {}
    
    model_id = data.get('id')
    if not model_id:
        model_id = f'user_model_{int(datetime.now(timezone.utc).timestamp())}'
        data['id'] = model_id
    
    # Ensure required fields
    data['is_user_model'] = True
    data['category'] = 'custom'
    
    user_models_store[model_id] = data
    
    logger.info(f"User model saved: {data.get('name', model_id)}")
    
    return jsonify({
        'success': True,
        'message': f'Model saved',
        'model': data
    })

@app.route('/user-models/<model_id>', methods=['GET'])
def get_user_model(model_id):
    """Get a user model by ID"""
    if model_id in user_models_store:
        return jsonify({
            'success': True,
            'model': user_models_store[model_id]
        })
    return jsonify({'success': False, 'error': 'Model not found'}), 404

@app.route('/user-models/<model_id>', methods=['DELETE'])
def delete_user_model(model_id):
    """Delete a user model"""
    if model_id in user_models_store:
        name = user_models_store[model_id].get('name', model_id)
        del user_models_store[model_id]
        logger.info(f"User model deleted: {name}")
        return jsonify({
            'success': True,
            'message': f'Model {name} deleted'
        })
    return jsonify({'success': False, 'error': 'Model not found'}), 404

# ==============================================================================
# SCAN ROUTES
# ==============================================================================

@app.route('/scan', methods=['POST'])
def scan():
    """Start full market scan"""
    global scan_progress, scan_results
    
    if not ENGINE_AVAILABLE:
        return jsonify({'success': False, 'error': 'Analysis engine not available'}), 500
    
    try:
        data = request.json or {}
        logger.info(f"Scan request: {data}")
        
        # Parse parameters
        exchange_id = data.get('exchange', 'okx')
        min_score = int(data.get('min_score', 60))
        max_workers = int(data.get('workers', 10))
        futures_only = data.get('futures_only', True)
        backtest_enabled = data.get('backtest', False)
        time_filter_enabled = data.get('time_filter_enabled', False)
        
        # Time filter check
        if time_filter_enabled and time_filter:
            can_trade, details = time_filter.should_trade_now()
            if not can_trade:
                reason = details.get('reasons', ['Bad trading time'])[0]
                return jsonify({'success': False, 'error': f'Trading paused: {reason}'})
        
        # Get exchange and markets
        exchange = get_exchange(exchange_id)
        markets = exchange.load_markets()
        
        # Build ticker list
        tickers = []
        for symbol, market in markets.items():
            if '/USDT' not in symbol:
                continue
            if futures_only:
                mtype = market.get('type', '')
                if mtype not in ['swap', 'future'] and not market.get('swap') and not market.get('future'):
                    continue
            tickers.append(symbol)
        
        tickers.sort()
        logger.info(f"Scanning {len(tickers)} tickers on {exchange_id}")
        
        # Reset state
        with scan_lock:
            scan_progress = {'current': 0, 'total': len(tickers), 'scanning': True}
            scan_results = []
        
        # Fetch market context
        try:
            fetcher = DataFetcher()
            context = fetcher.fetch_market_context(exchange=exchange)
        except Exception as e:
            logger.warning(f"Context fetch failed: {e}")
            context = {}
        
        results = []
        
        def scan_single(ticker):
            """Scan single ticker"""
            try:
                if ':' in ticker:
                    ticker = ticker.split(':')[0]
                
                signal = analyze_ticker(ticker, context, exchange, backtest_enabled)
                
                with scan_lock:
                    scan_progress['current'] += 1
                
                if signal and signal.get('score', 0) >= min_score:
                    # Ensure required fields
                    raw_type = signal.get('classification', {}).get('type', 'SWING')
                    signal['trade_type'] = clean_trade_type(raw_type)
                    
                    if 'entry' not in signal:
                        signal['entry'] = signal.get('exec', {}).get('entry', signal.get('price', 0))
                        signal['sl'] = signal.get('exec', {}).get('sl', 0)
                    if 'tp1' not in signal:
                        signal['tp1'] = signal.get('fib', {}).get('tp1', 0)
                        signal['tp2'] = signal.get('fib', {}).get('tp2', 0)
                    
                    signal['model_name'] = active_model.get('name', 'MTF Engine v4')
                    
                    logger.info(f"✅ {ticker}: {signal.get('score', 0):.1f} [{signal['trade_type']}]")
                    return signal
                    
                return None
                
            except Exception as e:
                logger.debug(f"Error scanning {ticker}: {e}")
                with scan_lock:
                    scan_progress['current'] += 1
                return None
        
        # Run scans in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(scan_single, t): t for t in tickers}
            for future in as_completed(futures):
                result = future.result()
                if result:
                    results.append(result)
        
        # Finalize
        with scan_lock:
            scan_progress['scanning'] = False
        
        results.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        logger.info(f"Scan complete: {len(results)} signals found")
        
        return jsonify({
            'success': True,
            'signals': results,
            'total_scanned': len(tickers),
            'signals_found': len(results),
            'model_name': active_model.get('name', 'MTF Engine v4')
        })
        
    except Exception as e:
        logger.error(f"Scan error: {e}")
        import traceback
        traceback.print_exc()
        
        with scan_lock:
            scan_progress['scanning'] = False
        
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/scan/progress', methods=['GET'])
def scan_status():
    """Get scan progress"""
    with scan_lock:
        return jsonify({
            'current': scan_progress['current'],
            'total': scan_progress['total'],
            'scanning': scan_progress['scanning'],
            'signals_found': len(scan_results)
        })


@app.route('/scan/stream', methods=['GET'])
def scan_stream():
    """
    Server-Sent Events endpoint for real-time scan results.
    Streams signals as they are found for immediate table population.
    """
    # IMPORTANT: Capture request params BEFORE the generator (outside request context)
    exchange_id = request.args.get('exchange', 'okx')
    min_score = int(request.args.get('min_score', 60))
    max_workers = int(request.args.get('workers', 15))
    futures_only = request.args.get('futures_only', 'true').lower() == 'true'
    backtest_enabled = request.args.get('backtest', 'false').lower() == 'true'
    
    def generate():
        global scan_progress, scan_results
        
        try:
            exchange = get_exchange(exchange_id)
            markets = exchange.load_markets()
            
            # Build ticker list
            tickers = []
            for symbol, market in markets.items():
                if '/USDT' not in symbol:
                    continue
                if futures_only:
                    mtype = market.get('type', '')
                    if mtype not in ['swap', 'future'] and not market.get('swap') and not market.get('future'):
                        continue
                tickers.append(symbol)
            
            tickers.sort()
            total = len(tickers)
            
            # Reset state
            with scan_lock:
                scan_progress = {'current': 0, 'total': total, 'scanning': True}
                scan_results = []
            
            # Send initial status
            yield f"data: {json.dumps({'type': 'start', 'total': total})}\n\n"
            
            # Fetch market context once
            try:
                fetcher = DataFetcher()
                context = fetcher.fetch_market_context(exchange=exchange)
            except:
                context = {}
            
            # Optimize batch size based on workers (don't overwhelm connection pool)
            # Keep batch size reasonable to prevent connection pool exhaustion
            effective_workers = min(max_workers, 12)  # Cap effective parallelism
            batch_size = effective_workers * 2
            processed = 0
            
            def scan_single(ticker):
                """Scan single ticker - optimized"""
                try:
                    if ':' in ticker:
                        ticker = ticker.split(':')[0]
                    
                    signal = analyze_ticker(ticker, context, exchange, backtest_enabled)
                    
                    if signal and signal.get('score', 0) >= min_score:
                        # Ensure required fields
                        raw_type = signal.get('classification', {}).get('type', 'SWING')
                        signal['trade_type'] = clean_trade_type(raw_type)
                        
                        if 'entry' not in signal:
                            signal['entry'] = signal.get('exec', {}).get('entry', signal.get('price', 0))
                            signal['sl'] = signal.get('exec', {}).get('sl', 0)
                        if 'tp1' not in signal:
                            signal['tp1'] = signal.get('fib', {}).get('tp1', 0)
                            signal['tp2'] = signal.get('fib', {}).get('tp2', 0)
                        
                        signal['model_name'] = active_model.get('name', 'MTF Engine v4')
                        return signal
                    return None
                except Exception as e:
                    logger.debug(f"Error scanning {ticker}: {e}")
                    return None
            
            # Process tickers in parallel batches with throttling
            with ThreadPoolExecutor(max_workers=effective_workers) as executor:
                for batch_start in range(0, total, batch_size):
                    # Check if scan was stopped
                    with scan_lock:
                        if not scan_progress['scanning']:
                            yield f"data: {json.dumps({'type': 'stopped'})}\n\n"
                            return
                    
                    batch = tickers[batch_start:batch_start + batch_size]
                    futures = {executor.submit(scan_single, t): t for t in batch}
                    
                    for future in as_completed(futures):
                        processed += 1
                        result = future.result()
                        
                        # Update progress
                        with scan_lock:
                            scan_progress['current'] = processed
                        
                        if result:
                            with scan_lock:
                                scan_results.append(result)
                            
                            # Stream the signal immediately
                            yield f"data: {json.dumps({'type': 'signal', 'signal': result, 'current': processed, 'total': total})}\n\n"
                        else:
                            # Send progress update every 5 tickers
                            if processed % 5 == 0:
                                yield f"data: {json.dumps({'type': 'progress', 'current': processed, 'total': total, 'found': len(scan_results)})}\n\n"
                    
                    # Small delay between batches to let connection pool recover
                    # This prevents "Connection pool is full" warnings
                    time.sleep(0.1)
            
            # Final summary
            with scan_lock:
                scan_progress['scanning'] = False
                final_results = list(scan_results)
            
            yield f"data: {json.dumps({'type': 'complete', 'total_scanned': total, 'signals_found': len(final_results)})}\n\n"
            
        except Exception as e:
            logger.error(f"Stream scan error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


@app.route('/scan/stop', methods=['POST'])
def stop_scan():
    """Stop current scan"""
    global scan_progress
    with scan_lock:
        scan_progress['scanning'] = False
    return jsonify({'success': True, 'message': 'Scan stopped'})

# ==============================================================================
# SEARCH & ANALYSIS ROUTES
# ==============================================================================

@app.route('/search-token', methods=['POST'])
def search_token():
    """Search and analyze a single token"""
    if not ENGINE_AVAILABLE:
        return jsonify({'success': False, 'error': 'Analysis engine not available'}), 500
    
    try:
        data = request.json or {}
        ticker = data.get('ticker', '').strip().upper()
        exchange_id = data.get('exchange', 'okx')
        backtest_enabled = data.get('backtest', False)
        
        ticker = validate_symbol(ticker)
        if not ticker:
            return jsonify({'success': False, 'error': 'Invalid symbol format'}), 400
        
        exchange = get_exchange(exchange_id)
        
        # Run analysis
        signal = analyze_ticker(ticker, None, exchange, backtest_enabled)
        
        if signal is None:
            return jsonify({'success': False, 'error': 'Analysis failed'}), 500
        
        # Clean trade type
        if 'classification' in signal and 'type' in signal['classification']:
            signal['classification']['type'] = clean_trade_type(signal['classification']['type'])
        
        signal['trade_type'] = clean_trade_type(signal.get('classification', {}).get('type', 'SWING'))
        signal['model_name'] = active_model.get('name', 'MTF Engine v4')
        signal['model_id'] = active_model.get('id', 'mtf_engine_v4')
        
        # Ensure required fields
        if 'entry' not in signal:
            signal['entry'] = signal.get('exec', {}).get('entry', signal.get('price', 0))
            signal['sl'] = signal.get('exec', {}).get('sl', 0)
        if 'tp1' not in signal:
            signal['tp1'] = signal.get('fib', {}).get('tp1', 0)
            signal['tp2'] = signal.get('fib', {}).get('tp2', 0)
        
        return jsonify({'success': True, 'signal': signal})
        
    except Exception as e:
        logger.error(f"Search token error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/deep-analysis/<path:ticker>', methods=['GET'])
@app.route('/analysis/<path:ticker>', methods=['GET'])
def deep_analysis(ticker):
    """Get comprehensive analysis for a ticker"""
    
    def safe_num(val, default=0):
        """Safe number conversion"""
        if val is None:
            return default
        try:
            f = float(val)
            if math.isnan(f) or math.isinf(f):
                return default
            return round(f, 4)
        except:
            return default
    
    def calculate_indicators(df):
        """Calculate ALL technical indicators for comprehensive TA display"""
        if df is None or len(df) < 30:
            return None
        
        try:
            close = df['close']
            high = df['high']
            low = df['low']
            volume = df.get('volume', df.get('vol', pd.Series([0] * len(df))))
            price = close.iloc[-1]
            
            result = {}
            
            # ===== EMA Trend =====
            ema9 = close.ewm(span=9).mean()
            ema21 = close.ewm(span=21).mean()
            ema55 = close.ewm(span=55).mean()
            
            ema_bull = ema9.iloc[-1] > ema21.iloc[-1] > ema55.iloc[-1]
            ema_bear = ema9.iloc[-1] < ema21.iloc[-1] < ema55.iloc[-1]
            
            if ema_bull and price > ema9.iloc[-1]:
                ema_score, ema_signal = 85, 'BULLISH'
            elif ema_bull:
                ema_score, ema_signal = 70, 'BULLISH'
            elif ema_bear and price < ema9.iloc[-1]:
                ema_score, ema_signal = 15, 'BEARISH'
            elif ema_bear:
                ema_score, ema_signal = 30, 'BEARISH'
            else:
                ema_score, ema_signal = 50, 'NEUTRAL'
            
            result['ema'] = {'value': safe_num(ema9.iloc[-1]), 'score': ema_score, 'signal': ema_signal}
            
            # ===== RSI =====
            delta = close.diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 0.0001)
            rsi = safe_num((100 - (100 / (1 + rs))).iloc[-1], 50)
            
            if rsi > 70:
                rsi_score, rsi_signal = 25, 'OVERBOUGHT'
            elif rsi > 60:
                rsi_score, rsi_signal = 65, 'BULLISH'
            elif rsi < 30:
                rsi_score, rsi_signal = 75, 'OVERSOLD'
            elif rsi < 40:
                rsi_score, rsi_signal = 35, 'BEARISH'
            else:
                rsi_score, rsi_signal = 50, 'NEUTRAL'
            
            result['rsi'] = {'value': rsi, 'score': rsi_score, 'signal': rsi_signal}
            
            # ===== MACD =====
            ema12 = close.ewm(span=12).mean()
            ema26 = close.ewm(span=26).mean()
            macd_line = ema12 - ema26
            signal_line = macd_line.ewm(span=9).mean()
            histogram = macd_line - signal_line
            
            if macd_line.iloc[-1] > signal_line.iloc[-1] and histogram.iloc[-1] > histogram.iloc[-2]:
                macd_score, macd_signal = 80, 'BULLISH'
            elif macd_line.iloc[-1] > signal_line.iloc[-1]:
                macd_score, macd_signal = 65, 'BULLISH'
            elif macd_line.iloc[-1] < signal_line.iloc[-1] and histogram.iloc[-1] < histogram.iloc[-2]:
                macd_score, macd_signal = 20, 'BEARISH'
            elif macd_line.iloc[-1] < signal_line.iloc[-1]:
                macd_score, macd_signal = 35, 'BEARISH'
            else:
                macd_score, macd_signal = 50, 'NEUTRAL'
            
            result['macd'] = {'value': safe_num(histogram.iloc[-1]), 'score': macd_score, 'signal': macd_signal}
            
            # ===== Bollinger Bands =====
            sma20 = close.rolling(20).mean()
            std20 = close.rolling(20).std()
            upper = sma20 + (std20 * 2)
            lower = sma20 - (std20 * 2)
            
            bb_range = upper.iloc[-1] - lower.iloc[-1]
            if bb_range > 0:
                bb_pos = ((price - lower.iloc[-1]) / bb_range) * 100
            else:
                bb_pos = 50
            
            if bb_pos < 20:
                bb_score, bb_signal = 75, 'OVERSOLD'
            elif bb_pos > 80:
                bb_score, bb_signal = 25, 'OVERBOUGHT'
            else:
                bb_score, bb_signal = 50, 'NEUTRAL'
            
            result['bb'] = {'value': safe_num(bb_pos), 'score': bb_score, 'signal': bb_signal}
            
            # ===== ADX =====
            tr = pd.concat([high - low, abs(high - close.shift()), abs(low - close.shift())], axis=1).max(axis=1)
            atr = tr.rolling(14).mean()
            
            plus_dm = high.diff().where(high.diff() > 0, 0)
            minus_dm = (-low.diff()).where(-low.diff() > 0, 0)
            
            atr_safe = atr.replace(0, 0.0001)
            plus_di = 100 * (plus_dm.rolling(14).mean() / atr_safe)
            minus_di = 100 * (minus_dm.rolling(14).mean() / atr_safe)
            
            di_sum = (plus_di + minus_di).replace(0, 0.0001)
            dx = 100 * abs(plus_di - minus_di) / di_sum
            adx_val = safe_num(dx.rolling(14).mean().iloc[-1], 25)
            
            if adx_val > 40:
                adx_score, adx_signal = 85, 'STRONG TREND'
            elif adx_val > 25:
                adx_score, adx_signal = 65, 'TRENDING'
            else:
                adx_score, adx_signal = 35, 'RANGING'
            
            result['adx'] = {'value': adx_val, 'score': adx_score, 'signal': adx_signal}
            
            # ===== Volume =====
            vol_sma = volume.rolling(20).mean().iloc[-1]
            current_vol = volume.iloc[-1]
            vol_ratio = safe_num(current_vol / vol_sma if vol_sma > 0 else 1, 1)
            
            if vol_ratio > 1.5:
                vol_score, vol_signal = 80, 'HIGH'
            elif vol_ratio > 1.0:
                vol_score, vol_signal = 60, 'ABOVE AVG'
            elif vol_ratio < 0.5:
                vol_score, vol_signal = 30, 'LOW'
            else:
                vol_score, vol_signal = 45, 'BELOW AVG'
            
            result['volume'] = {'value': vol_ratio, 'score': vol_score, 'signal': vol_signal}
            
            # ===== Stochastic %K/%D =====
            lowest_low = low.rolling(14).min()
            highest_high = high.rolling(14).max()
            stoch_range = highest_high - lowest_low
            stoch_k = safe_num(((close.iloc[-1] - lowest_low.iloc[-1]) / stoch_range.iloc[-1] * 100) if stoch_range.iloc[-1] > 0 else 50, 50)
            stoch_d = safe_num(((close - lowest_low) / stoch_range.replace(0, 0.0001) * 100).rolling(3).mean().iloc[-1], 50)
            
            if stoch_k < 20:
                stoch_score, stoch_signal = 75, 'OVERSOLD'
            elif stoch_k > 80:
                stoch_score, stoch_signal = 25, 'OVERBOUGHT'
            elif stoch_k > stoch_d:
                stoch_score, stoch_signal = 60, 'BULLISH'
            elif stoch_k < stoch_d:
                stoch_score, stoch_signal = 40, 'BEARISH'
            else:
                stoch_score, stoch_signal = 50, 'NEUTRAL'
            
            result['stoch'] = {'value': stoch_k, 'score': stoch_score, 'signal': stoch_signal}
            
            # ===== Williams %R =====
            williams_r = safe_num(((highest_high.iloc[-1] - close.iloc[-1]) / stoch_range.iloc[-1] * -100) if stoch_range.iloc[-1] > 0 else -50, -50)
            
            if williams_r > -20:
                wr_score, wr_signal = 25, 'OVERBOUGHT'
            elif williams_r < -80:
                wr_score, wr_signal = 75, 'OVERSOLD'
            else:
                wr_score, wr_signal = 50, 'NEUTRAL'
            
            result['williams_r'] = {'value': williams_r, 'score': wr_score, 'signal': wr_signal}
            
            # ===== CCI =====
            typical_price = (high + low + close) / 3
            cci_sma = typical_price.rolling(20).mean()
            cci_mad = typical_price.rolling(20).apply(lambda x: abs(x - x.mean()).mean())
            cci_val = safe_num(((typical_price.iloc[-1] - cci_sma.iloc[-1]) / (0.015 * cci_mad.iloc[-1])) if cci_mad.iloc[-1] > 0 else 0, 0)
            
            if cci_val > 100:
                cci_score, cci_signal = 75, 'STRONG UP'
            elif cci_val < -100:
                cci_score, cci_signal = 25, 'STRONG DOWN'
            elif cci_val > 0:
                cci_score, cci_signal = 60, 'BULLISH'
            elif cci_val < 0:
                cci_score, cci_signal = 40, 'BEARISH'
            else:
                cci_score, cci_signal = 50, 'NEUTRAL'
            
            result['cci'] = {'value': cci_val, 'score': cci_score, 'signal': cci_signal}
            
            # ===== ROC (Rate of Change) =====
            roc_period = 10
            roc_val = safe_num(((close.iloc[-1] - close.iloc[-roc_period]) / close.iloc[-roc_period] * 100) if close.iloc[-roc_period] > 0 else 0, 0)
            
            if roc_val > 5:
                roc_score, roc_signal = 80, 'STRONG UP'
            elif roc_val > 0:
                roc_score, roc_signal = 60, 'RISING'
            elif roc_val < -5:
                roc_score, roc_signal = 20, 'STRONG DOWN'
            elif roc_val < 0:
                roc_score, roc_signal = 40, 'FALLING'
            else:
                roc_score, roc_signal = 50, 'NEUTRAL'
            
            result['roc'] = {'value': roc_val, 'score': roc_score, 'signal': roc_signal}
            
            # ===== OBV (On-Balance Volume) =====
            obv = (volume * ((close > close.shift()).astype(int) - (close < close.shift()).astype(int))).cumsum()
            obv_sma = obv.rolling(20).mean()
            obv_val = obv.iloc[-1]
            obv_trend = 'RISING' if obv.iloc[-1] > obv_sma.iloc[-1] else 'FALLING'
            
            if obv.iloc[-1] > obv_sma.iloc[-1] and obv.iloc[-1] > obv.iloc[-5]:
                obv_score, obv_signal = 70, 'ACCUMULATION'
            elif obv.iloc[-1] < obv_sma.iloc[-1] and obv.iloc[-1] < obv.iloc[-5]:
                obv_score, obv_signal = 30, 'DISTRIBUTION'
            else:
                obv_score, obv_signal = 50, obv_trend
            
            result['obv'] = {'value': safe_num(obv_val / 1e6, 0), 'score': obv_score, 'signal': obv_signal}
            
            # ===== VWAP =====
            vwap = (volume * (high + low + close) / 3).cumsum() / volume.cumsum()
            vwap_val = safe_num(vwap.iloc[-1], price)
            
            if price > vwap_val * 1.01:
                vwap_score, vwap_signal = 70, 'ABOVE VWAP'
            elif price < vwap_val * 0.99:
                vwap_score, vwap_signal = 30, 'BELOW VWAP'
            else:
                vwap_score, vwap_signal = 50, 'AT VWAP'
            
            result['vwap'] = {'value': vwap_val, 'score': vwap_score, 'signal': vwap_signal}
            
            # ===== MFI (Money Flow Index) =====
            typical_price_mfi = (high + low + close) / 3
            money_flow = typical_price_mfi * volume
            
            pos_flow = money_flow.where(typical_price_mfi > typical_price_mfi.shift(), 0).rolling(14).sum()
            neg_flow = money_flow.where(typical_price_mfi < typical_price_mfi.shift(), 0).rolling(14).sum()
            
            mfi_ratio = pos_flow / neg_flow.replace(0, 0.0001)
            mfi_val = safe_num((100 - (100 / (1 + mfi_ratio))).iloc[-1], 50)
            
            if mfi_val > 80:
                mfi_score, mfi_signal = 25, 'OVERBOUGHT'
            elif mfi_val < 20:
                mfi_score, mfi_signal = 75, 'OVERSOLD'
            elif mfi_val > 50:
                mfi_score, mfi_signal = 60, 'BULLISH'
            else:
                mfi_score, mfi_signal = 40, 'BEARISH'
            
            result['mfi'] = {'value': mfi_val, 'score': mfi_score, 'signal': mfi_signal}
            
            # ===== ATR =====
            atr_val = safe_num(atr.iloc[-1], 0)
            atr_pct = safe_num((atr_val / price) * 100 if price > 0 else 0, 0)
            
            if atr_pct > 5:
                atr_score, atr_signal = 80, 'HIGH VOLATILITY'
            elif atr_pct > 2:
                atr_score, atr_signal = 60, 'MODERATE'
            else:
                atr_score, atr_signal = 40, 'LOW VOLATILITY'
            
            result['atr'] = {'value': atr_pct, 'score': atr_score, 'signal': atr_signal}
            
            # Store price for reference
            result['price'] = price
            result['change_pct'] = safe_num(((price - close.iloc[0]) / close.iloc[0]) * 100, 0)
            
            return result
            
        except Exception as e:
            logger.error(f"Indicator calculation error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    try:
        # Clean ticker
        if ':' in ticker:
            ticker = ticker.split(':')[0]
        ticker = ticker.upper()
        if '/' not in ticker:
            ticker = f"{ticker}/USDT"
        
        exchange_id = request.args.get('exchange', 'okx')
        backtest_enabled = request.args.get('backtest', 'false').lower() == 'true'
        
        exchange = get_exchange(exchange_id)
        
        # Check analysis cache first
        analysis_cache_key = f"analysis:{exchange_id}:{ticker}"
        cached_analysis = analysis_cache.get(analysis_cache_key)
        
        # Check indicator cache
        indicator_cache_key = f"indicators:{exchange_id}:{ticker}"
        cached_indicators = indicator_cache.get(indicator_cache_key)
        
        # PERFORMANCE: Run analysis and indicator fetch in parallel if not cached
        signal = None
        tf_data = None
        
        if cached_analysis and cached_indicators:
            # Both cached - fastest path
            signal = cached_analysis
            tf_data = cached_indicators
        else:
            # Need to fetch some data - use parallel execution
            from concurrent.futures import ThreadPoolExecutor, as_completed
            
            def fetch_analysis():
                if cached_analysis and not backtest_enabled:
                    return cached_analysis
                s = analyze_ticker(ticker, None, exchange, backtest_enabled) if ENGINE_AVAILABLE else None
                if s:
                    analysis_cache.set(analysis_cache_key, s)
                return s
            
            def fetch_indicators():
                if cached_indicators:
                    return cached_indicators
                timeframes_config = {'5m': 100, '15m': 100, '1h': 100, '4h': 100, '1d': 100}
                tf_dfs = fetch_all_timeframes_parallel(exchange, ticker, timeframes_config)
                data = {}
                for tf, df in tf_dfs.items():
                    if df is not None and len(df) >= 30:
                        data[tf] = calculate_indicators(df)
                    else:
                        data[tf] = None
                indicator_cache.set(indicator_cache_key, data)
                return data
            
            # Run both in parallel
            with ThreadPoolExecutor(max_workers=2) as executor:
                analysis_future = executor.submit(fetch_analysis)
                indicators_future = executor.submit(fetch_indicators)
                
                signal = analysis_future.result()
                tf_data = indicators_future.result()
        
        if signal is None:
            return jsonify({'success': False, 'error': 'Analysis failed'}), 500
        
        # Aggregate indicators across timeframes
        indicator_keys = ['ema', 'rsi', 'macd', 'bb', 'adx', 'volume', 'stoch', 'williams_r', 'cci', 'roc', 'obv', 'vwap', 'mfi', 'atr']
        aggregate = {}
        
        for ind in indicator_keys:
            scores = []
            signals = []
            values = []
            
            for tf, data in tf_data.items():
                if data and ind in data:
                    scores.append(data[ind].get('score', 50))
                    signals.append(data[ind].get('signal', 'NEUTRAL'))
                    values.append(data[ind].get('value', 'N/A'))
            
            if scores:
                avg_score = sum(scores) / len(scores)
                bullish = sum(1 for s in signals if 'BULL' in s or s in ['OVERSOLD', 'ABOVE', 'HIGH', 'RISING', 'ACCUMULATION', 'STRONG UP'])
                bearish = sum(1 for s in signals if 'BEAR' in s or s in ['OVERBOUGHT', 'BELOW', 'LOW', 'FALLING', 'DISTRIBUTION', 'STRONG DOWN'])
                
                if bullish > bearish:
                    overall = 'BULLISH'
                elif bearish > bullish:
                    overall = 'BEARISH'
                else:
                    overall = signals[-1] if signals else 'NEUTRAL'
                
                aggregate[ind] = {'score': avg_score, 'signal': overall, 'value': values[-1] if values else 'N/A'}
            else:
                aggregate[ind] = {'score': 50, 'signal': 'NEUTRAL', 'value': 'N/A'}
        
        # Add sentiment from signal
        sentiment = signal.get('sentiment', {})
        if isinstance(sentiment, dict):
            vader = safe_num(sentiment.get('score', 0), 0)
            sent_score = ((vader + 1) / 2) * 100
            if vader >= 0.15:
                sent_signal = 'POSITIVE'
            elif vader <= -0.15:
                sent_signal = 'NEGATIVE'
            else:
                sent_signal = 'NEUTRAL'
            aggregate['sentiment'] = {'score': sent_score, 'signal': sent_signal, 'value': f'{vader:+.2f}'}
        
        # Add alpha from signal
        alpha_data = signal.get('alpha', {})
        if isinstance(alpha_data, dict):
            alpha_val = safe_num(alpha_data.get('performance', 0), 0)
            corr_val = safe_num(alpha_data.get('corr', 0), 0)
            if alpha_val > 2:
                alpha_score, alpha_signal = 75, 'OUTPERFORMING'
            elif alpha_val < -2:
                alpha_score, alpha_signal = 25, 'UNDERPERFORMING'
            else:
                alpha_score, alpha_signal = 50, 'NEUTRAL'
            aggregate['alpha'] = {'score': alpha_score, 'signal': alpha_signal, 'value': f'{alpha_val:+.1f}%'}
        
        # Add structure from signal
        structure = signal.get('structure', 'UNKNOWN')
        if 'HH' in str(structure) or 'HL' in str(structure):
            struct_score, struct_signal = 75, 'BULLISH'
        elif 'LH' in str(structure) or 'LL' in str(structure):
            struct_score, struct_signal = 25, 'BEARISH'
        else:
            struct_score, struct_signal = 50, str(structure)
        aggregate['structure'] = {'score': struct_score, 'signal': struct_signal, 'value': str(structure)}
        
        # Add order flow from signal
        ob = signal.get('ob', {})
        if isinstance(ob, dict) and ob:
            # The engine returns: ratio (0-1 bid/total), status (text), walls (dict)
            ratio = safe_num(ob.get('ratio', 0.5), 0.5)  # 0-1 scale, 0.5 = balanced
            status = ob.get('status', 'BALANCED')
            
            # Convert ratio to imbalance format (bids/asks)
            # ratio = bids / (bids + asks), so if ratio = 0.6, bids are 60%, asks are 40%
            # imbalance = bids/asks = ratio / (1 - ratio)
            if ratio > 0 and ratio < 1:
                imbalance = ratio / (1 - ratio) if ratio < 1 else 10
            else:
                imbalance = 1.0
            
            # Determine score and signal based on status or ratio
            if 'BUY' in str(status).upper() or 'WALL' in str(status).upper() and ratio > 0.55:
                of_score, of_signal = 75, 'BUY PRESSURE'
            elif 'SELL' in str(status).upper() or ratio < 0.45:
                of_score, of_signal = 25, 'SELL PRESSURE'
            elif ratio > 0.55:
                of_score, of_signal = 65, 'BID HEAVY'
            elif ratio < 0.45:
                of_score, of_signal = 35, 'ASK HEAVY'
            else:
                of_score, of_signal = 50, 'BALANCED'
            
            aggregate['orderflow'] = {'score': of_score, 'signal': of_signal, 'value': f'{imbalance:.2f}x'}
        else:
            aggregate['orderflow'] = {'score': 50, 'signal': 'NO DATA', 'value': 'N/A'}
        
        # Add funding rate
        funding = signal.get('funding_rate')
        if funding is not None:
            fr = safe_num(funding, 0)
            if fr > 0.05:
                fr_score, fr_signal = 30, 'LONGS CROWDED'
            elif fr < -0.02:
                fr_score, fr_signal = 70, 'SHORTS CROWDED'
            else:
                fr_score, fr_signal = 50, 'NEUTRAL'
            aggregate['funding'] = {'score': fr_score, 'signal': fr_signal, 'value': f'{fr:.4f}%'}
        else:
            aggregate['funding'] = {'score': 50, 'signal': 'NO DATA', 'value': 'N/A'}
        
        # Add open interest
        oi_data = signal.get('oi', {})
        if isinstance(oi_data, dict) and oi_data:
            oi_change = safe_num(oi_data.get('change_pct', 0), 0)
            oi_value = safe_num(oi_data.get('value', 0), 0)
            if oi_change > 5:
                oi_score, oi_signal = 70, 'RISING'
            elif oi_change < -5:
                oi_score, oi_signal = 30, 'FALLING'
            else:
                oi_score, oi_signal = 50, 'STABLE'
            aggregate['oi'] = {'score': oi_score, 'signal': oi_signal, 'value': f'{oi_change:+.1f}%' if oi_change else f'${oi_value/1e6:.1f}M' if oi_value else 'N/A'}
        else:
            # Always provide OI entry even if no data
            aggregate['oi'] = {'score': 50, 'signal': 'NO DATA', 'value': 'N/A'}
        
        # Get indicator weights from active model or user preset
        indicator_weights = {}
        active_id = active_model.get('id', 'mtf_engine_v4')
        
        logger.info(f"Deep analysis - Active model ID: {active_id}, Name: {active_model.get('name')}")
        
        # Define weights for different model types
        MODEL_WEIGHTS = {
            # Technical models
            'mtf_engine_v4': {
                'ema': 20, 'rsi': 12, 'macd': 10, 'bb': 8, 'adx': 5,
                'stoch': 8, 'volume': 6, 'obv': 4, 'mfi': 5,
                'sentiment': 5, 'alpha': 5, 'structure': 5, 'orderflow': 7
            },
            'momentum_hunter': {
                'rsi': 25, 'macd': 25, 'stoch': 20, 'roc': 15, 'volume': 15
            },
            'mean_reversion': {
                'rsi': 20, 'bb': 25, 'stoch': 20, 'cci': 15, 'mfi': 10, 'williams_r': 10
            },
            # External data models
            'tradingview_ratings': {
                'ema': 15, 'rsi': 15, 'macd': 15, 'stoch': 15, 'adx': 10, 'cci': 10, 'williams_r': 10, 'bb': 10
            },
            'token_metrics': {
                'sentiment': 30, 'alpha': 25, 'volume': 20, 'rsi': 15, 'macd': 10
            },
            'lunarcrush': {
                'sentiment': 40, 'volume': 25, 'alpha': 20, 'rsi': 15
            },
            'intotheblock': {
                'volume': 25, 'obv': 20, 'alpha': 20, 'structure': 20, 'mfi': 15
            },
            'fear_greed': {
                'sentiment': 50, 'rsi': 20, 'volume': 15, 'bb': 15
            },
            'glassnode_mvrv': {
                'alpha': 30, 'structure': 25, 'volume': 20, 'obv': 15, 'rsi': 10
            },
            'fcas': {
                'volume': 25, 'alpha': 25, 'sentiment': 20, 'structure': 15, 'obv': 15
            },
            'certik': {
                'structure': 35, 'volume': 25, 'alpha': 20, 'sentiment': 20
            },
            'weiss_ratings': {
                'alpha': 25, 'structure': 25, 'rsi': 20, 'macd': 15, 'volume': 15
            },
            'baserank': {
                'sentiment': 30, 'alpha': 25, 'volume': 20, 'rsi': 15, 'structure': 10
            },
            # AI models
            'gpt4_analyst': {
                'ema': 15, 'rsi': 15, 'macd': 15, 'sentiment': 20, 'structure': 15, 'volume': 10, 'alpha': 10
            },
            'claude_analyst': {
                'ema': 15, 'rsi': 15, 'macd': 15, 'sentiment': 20, 'structure': 15, 'volume': 10, 'alpha': 10
            },
            'deepseek_analyst': {
                'rsi': 20, 'macd': 20, 'ema': 15, 'volume': 15, 'stoch': 15, 'adx': 15
            },
            'gemini_analyst': {
                'ema': 15, 'rsi': 15, 'macd': 15, 'sentiment': 15, 'structure': 15, 'volume': 15, 'alpha': 10
            },
            'grok_analyst': {
                'sentiment': 25, 'rsi': 20, 'macd': 15, 'volume': 15, 'alpha': 15, 'structure': 10
            },
            # Hybrid models
            'ensemble_consensus': {
                'ema': 12, 'rsi': 12, 'macd': 12, 'sentiment': 15, 'structure': 12, 'volume': 12, 'alpha': 12, 'orderflow': 13
            },
            'full_spectrum': {
                'ema': 10, 'rsi': 10, 'macd': 10, 'bb': 8, 'stoch': 8, 'volume': 8, 'sentiment': 10, 
                'alpha': 8, 'structure': 8, 'orderflow': 8, 'funding': 6, 'oi': 6
            }
        }
        
        # Get weights for active model
        if active_id in MODEL_WEIGHTS:
            indicator_weights = MODEL_WEIGHTS[active_id]
            logger.info(f"Using predefined weights for {active_id}: {list(indicator_weights.keys())}")
        elif active_id.startswith('user_preset_') or active_id.startswith('user_model_'):
            # Load from user presets
            preset_key = f"preset_{active_id.split('_')[-1]}" if 'preset' in active_id else None
            if preset_key and preset_key in user_presets:
                indicator_weights = user_presets[preset_key].get('weights', {})
                logger.info(f"Loaded preset weights: {indicator_weights}")
            # Also check user_models_store
            if active_id in user_models_store:
                indicator_weights = user_models_store[active_id].get('weights', {})
                logger.info(f"Loaded user model weights: {indicator_weights}")
        else:
            # Default to MTF Engine weights for unknown models
            indicator_weights = MODEL_WEIGHTS.get('mtf_engine_v4', {})
            logger.info(f"Using default MTF weights for unknown model: {active_id}")
        
        logger.info(f"Final indicator_weights to return: {indicator_weights}")
        
        # Clean and return
        signal['trade_type'] = clean_trade_type(signal.get('classification', {}).get('type', 'SWING'))
        signal['model_name'] = active_model.get('name', 'MTF Engine v4')
        
        return jsonify({
            'success': True,
            'signal': signal,
            'indicators': tf_data,
            'aggregate': aggregate,
            'timeframes': list(tf_data.keys()),
            'indicator_weights': indicator_weights,
            'model_name': active_model.get('name', 'MTF Engine v4'),
            'model_id': active_model.get('id', 'mtf_engine_v4')
        })
        
    except Exception as e:
        logger.error(f"Deep analysis error for {ticker}: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ==============================================================================
# BACKTEST ROUTE
# ==============================================================================

@app.route('/backtest/<path:ticker>', methods=['POST'])
def run_backtest(ticker):
    """Run backtest for a ticker"""
    try:
        # Clean ticker
        if ':' in ticker:
            ticker = ticker.split(':')[0]
        ticker = ticker.upper()
        if '/' not in ticker:
            ticker = f"{ticker}/USDT"
        
        data = request.json or {}
        direction = data.get('direction', 'LONG')
        
        exchange = get_exchange(request.args.get('exchange', 'okx'))
        
        # Fetch data
        try:
            ohlcv = exchange.fetch_ohlcv(ticker, '1h', limit=500)
            if not ohlcv or len(ohlcv) < 100:
                return jsonify({'success': False, 'error': 'Insufficient data for backtest'}), 400
            
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            return jsonify({'success': False, 'error': f'Could not fetch data: {e}'}), 400
        
        # Calculate regime
        try:
            high = df['high']
            low = df['low']
            close = df['close']
            
            tr = pd.concat([high - low, abs(high - close.shift()), abs(low - close.shift())], axis=1).max(axis=1)
            atr = tr.rolling(14).mean()
            
            plus_dm = high.diff().where(high.diff() > 0, 0)
            minus_dm = (-low.diff()).where(-low.diff() > 0, 0)
            
            atr_safe = atr.replace(0, 0.0001)
            plus_di = 100 * (plus_dm.rolling(14).mean() / atr_safe)
            minus_di = 100 * (minus_dm.rolling(14).mean() / atr_safe)
            
            di_sum = (plus_di + minus_di).replace(0, 0.0001)
            dx = 100 * abs(plus_di - minus_di) / di_sum
            adx = dx.rolling(14).mean().iloc[-1]
            
            regime = "TRENDING" if adx > 25 else "RANGING"
        except:
            regime = "RANGING"
            adx = 20
        
        # Try to run advanced backtest
        try:
            from advanced_backtesting import AdvancedBacktester
            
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
            
        except ImportError as ie:
            logger.warning(f"Advanced backtest module not available: {ie}")
            return jsonify({
                'success': True,
                'ticker': ticker,
                'backtest': {
                    'status': 'SKIPPED',
                    'summary': 'Advanced backtest module not available',
                    'metrics': {}
                }
            })
        except Exception as backtest_err:
            import traceback
            logger.error(f"Backtest execution error: {backtest_err}")
            traceback.print_exc()
            return jsonify({
                'success': False, 
                'error': f'Backtest failed: {str(backtest_err)}'
            }), 500
            
    except Exception as e:
        import traceback
        logger.error(f"Backtest error for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ==============================================================================
# HEALTH CHECK
# ==============================================================================

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'version': '5.0.0',
        'engine_available': ENGINE_AVAILABLE,
        'time_filter_available': TIME_FILTER_AVAILABLE,
        'derivatives_available': DERIVATIVES_AVAILABLE,
        'active_model': active_model['id'],
        'cached_exchanges': list(exchange_cache.keys()),
        'cache_stats': {
            'ohlcv': ohlcv_cache.stats(),
            'indicator': indicator_cache.stats(),
            'analysis': analysis_cache.stats()
        },
        'timestamp': datetime.now(timezone.utc).isoformat()
    })


@app.route('/shutdown', methods=['POST'])
def shutdown():
    """Shutdown the server when browser is closed"""
    logger.info("Shutdown request received - closing server...")
    
    def shutdown_server():
        import time
        time.sleep(0.5)  # Brief delay to send response
        os._exit(0)
    
    import threading
    threading.Thread(target=shutdown_server, daemon=True).start()
    
    return jsonify({'success': True, 'message': 'Server shutting down...'})


@app.route('/cache/clear', methods=['POST'])
def clear_caches():
    """Clear all caches"""
    ohlcv_cache.clear()
    indicator_cache.clear()
    analysis_cache.clear()
    return jsonify({'success': True, 'message': 'All caches cleared'})

# ==============================================================================
# MAIN
# ==============================================================================

if __name__ == '__main__':
    try:
        print("")
        print("\033[96m" + "  ███╗   ███╗████████╗███████╗    ███████╗ ██████╗ █████╗ ███╗   ██╗███╗   ██╗███████╗██████╗ " + "\033[0m")
        print("\033[96m" + "  ████╗ ████║╚══██╔══╝██╔════╝    ██╔════╝██╔════╝██╔══██╗████╗  ██║████╗  ██║██╔════╝██╔══██╗" + "\033[0m")
        print("\033[95m" + "  ██╔████╔██║   ██║   █████╗      ███████╗██║     ███████║██╔██╗ ██║██╔██╗ ██║█████╗  ██████╔╝" + "\033[0m")
        print("\033[95m" + "  ██║╚██╔╝██║   ██║   ██╔══╝      ╚════██║██║     ██╔══██║██║╚██╗██║██║╚██╗██║██╔══╝  ██╔══██╗" + "\033[0m")
        print("\033[35m" + "  ██║ ╚═╝ ██║   ██║   ██║         ███████║╚██████╗██║  ██║██║ ╚████║██║ ╚████║███████╗██║  ██║" + "\033[0m")
        print("\033[35m" + "  ╚═╝     ╚═╝   ╚═╝   ╚═╝         ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝" + "\033[0m")
        print("")
        print("=" * 75)
        print("  \033[96mMTF SCANNER v5.0\033[0m - Multi-Timeframe Cryptocurrency Analysis Platform")
        print("=" * 75)
        print("")
        print(f"  ✅ Engine Available: {ENGINE_AVAILABLE}")
        print(f"  ✅ Time Filter: {TIME_FILTER_AVAILABLE}")
        print(f"  ✅ Derivatives Data: {DERIVATIVES_AVAILABLE}")
        print(f"  ✅ Models Package: {MODELS_PACKAGE_AVAILABLE}")
        print("")
        print("  \033[92m🚀 Server running at: http://localhost:5000\033[0m")
        print("  🏥 Health check at: http://localhost:5000/health")
        print("  📊 Models API at: http://localhost:5000/models")
        print("")
        print("=" * 75)
        print("  \033[93mPress Ctrl+C to stop the server\033[0m")
        print("=" * 75)
        print("")
        
        DEBUG = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
        app.run(host='0.0.0.0', port=5000, debug=DEBUG, use_reloader=False, threaded=True)
    except KeyboardInterrupt:
        print("\n\033[93m[*] Server stopped by user\033[0m")
    except Exception as e:
        import traceback
        print("\n" + "=" * 70)
        print("\033[91m❌ SERVER CRASH ERROR:\033[0m")
        print("=" * 70)
        traceback.print_exc()
        print("=" * 70)
        input("\nPress Enter to close...")
