"""
USER PRESET SCORING MODEL
==========================
Allows users to create custom scoring presets by selecting indicators
and assigning custom weights.

Users can create up to 3 presets with custom names.
"""

import logging
import json
import os
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from .base_model import (
    BaseScoringModel, ModelInfo, ModelCategory,
    StandardSignal, SignalComponents, ExecutionParams, FibTargets
)

logger = logging.getLogger(__name__)

# Available indicators that users can select and weight
AVAILABLE_INDICATORS = {
    'alpha': {
        'name': 'Alpha (BTC Correlation)',
        'description': 'Measures outperformance vs Bitcoin',
        'default_weight': 15,
        'category': 'market',
        'details': {
            'what_it_measures': 'How much an altcoin outperforms or underperforms Bitcoin over recent periods',
            'bullish_signal': 'Positive alpha (outperforming BTC) with low correlation suggests independent strength',
            'bearish_signal': 'Negative alpha with high correlation means it follows BTC but weaker',
            'best_for': 'Finding coins with independent momentum that could outperform in alt seasons',
            'timeframe': 'Calculated across 1h, 4h, and 1d timeframes'
        }
    },
    'momentum': {
        'name': 'Momentum (RSI)',
        'description': 'RSI-based momentum strength',
        'default_weight': 20,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Relative Strength Index showing if price is overbought (>70) or oversold (<30)',
            'bullish_signal': 'RSI 40-60 rising, or RSI bouncing from oversold (<30) with volume',
            'bearish_signal': 'RSI >80 (extremely overbought) or falling from high levels',
            'best_for': 'Timing entries on pullbacks and identifying exhaustion points',
            'timeframe': 'Aggregated from 5m, 15m, 1h, 4h timeframes'
        }
    },
    'volume_profile': {
        'name': 'Volume Profile (VWAP)',
        'description': 'Volume relative to average, VWAP position',
        'default_weight': 10,
        'category': 'volume',
        'details': {
            'what_it_measures': 'Current volume vs 20-period average and price position relative to VWAP',
            'bullish_signal': 'Price above VWAP with rising volume indicates institutional buying',
            'bearish_signal': 'Price below VWAP with high volume suggests distribution',
            'best_for': 'Confirming breakouts and identifying accumulation/distribution',
            'timeframe': 'Real-time calculation on current session'
        }
    },
    'sentiment': {
        'name': 'News Sentiment',
        'description': 'Sentiment from crypto news sources',
        'default_weight': 10,
        'category': 'sentiment',
        'details': {
            'what_it_measures': 'Aggregated sentiment score from CryptoPanic news headlines',
            'bullish_signal': 'Positive sentiment score (>0.2) with increasing news volume',
            'bearish_signal': 'Negative sentiment (<-0.2) or FUD-related headlines',
            'best_for': 'Catching narrative-driven moves and avoiding negative catalysts',
            'timeframe': 'Last 24 hours of news analyzed'
        }
    },
    'trend_alignment': {
        'name': 'Trend Alignment (EMA)',
        'description': 'EMA alignment across timeframes',
        'default_weight': 20,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Whether EMAs (9, 21, 55) are properly stacked across multiple timeframes',
            'bullish_signal': 'EMA9 > EMA21 > EMA55 on 1h, 4h, and 1d = strong uptrend',
            'bearish_signal': 'EMA9 < EMA21 < EMA55 across timeframes = confirmed downtrend',
            'best_for': 'Trend-following strategies and avoiding counter-trend trades',
            'timeframe': '5m, 15m, 1h, 4h, 1d aggregated'
        }
    },
    'structure': {
        'name': 'Market Structure',
        'description': 'Higher highs/lows pattern detection',
        'default_weight': 10,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Swing high/low patterns to determine trend structure',
            'bullish_signal': 'Higher Highs (HH) and Higher Lows (HL) pattern intact',
            'bearish_signal': 'Lower Highs (LH) and Lower Lows (LL) pattern or structure break',
            'best_for': 'Identifying trend reversals and continuation patterns',
            'timeframe': 'Analyzed on 1h and 4h charts'
        }
    },
    'order_flow': {
        'name': 'Order Flow',
        'description': 'Order book imbalance and wall detection',
        'default_weight': 10,
        'category': 'orderbook',
        'details': {
            'what_it_measures': 'Bid/ask imbalance ratio and detection of large buy/sell walls',
            'bullish_signal': 'Buy-side imbalance >1.5x with buy walls supporting price',
            'bearish_signal': 'Sell-side imbalance with large sell walls capping upside',
            'best_for': 'Short-term scalping and identifying support/resistance from liquidity',
            'timeframe': 'Real-time order book snapshot'
        }
    },
    'support_resistance': {
        'name': 'Support/Resistance',
        'description': 'Price position relative to S/R levels',
        'default_weight': 5,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Distance from key support and resistance levels based on pivot points',
            'bullish_signal': 'Price bouncing off support with confirmation candle',
            'bearish_signal': 'Price rejected at resistance multiple times',
            'best_for': 'Setting stop losses and take profit targets',
            'timeframe': 'Calculated from daily and 4h pivots'
        }
    },
    'macd': {
        'name': 'MACD',
        'description': 'Moving Average Convergence Divergence',
        'default_weight': 0,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Relationship between 12 and 26 period EMAs, plus signal line crossovers',
            'bullish_signal': 'MACD line crosses above signal line, histogram turning positive',
            'bearish_signal': 'MACD line crosses below signal line, histogram turning negative',
            'best_for': 'Confirming trend changes and momentum shifts',
            'timeframe': 'Aggregated from 15m, 1h, 4h timeframes'
        }
    },
    'bollinger': {
        'name': 'Bollinger Bands',
        'description': 'Volatility and mean reversion signals',
        'default_weight': 0,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Price position within 2 standard deviation bands around 20 SMA',
            'bullish_signal': 'Price touching lower band with squeeze (low volatility) setup',
            'bearish_signal': 'Price touching upper band after extended move, bands widening',
            'best_for': 'Mean reversion trades and volatility breakout detection',
            'timeframe': 'Analyzed on 1h and 4h charts'
        }
    },
    'adx': {
        'name': 'ADX (Trend Strength)',
        'description': 'Average Directional Index for trend strength',
        'default_weight': 0,
        'category': 'technical',
        'details': {
            'what_it_measures': 'Strength of current trend regardless of direction (0-100 scale)',
            'bullish_signal': 'ADX >25 with +DI > -DI indicates strong uptrend',
            'bearish_signal': 'ADX >25 with -DI > +DI indicates strong downtrend',
            'best_for': 'Filtering out choppy/ranging markets, only trading strong trends',
            'timeframe': 'Calculated on 4h timeframe'
        }
    },
    'funding_rate': {
        'name': 'Funding Rate',
        'description': 'Perpetual futures funding rate sentiment',
        'default_weight': 0,
        'category': 'derivatives',
        'details': {
            'what_it_measures': 'Payment rate between long and short perpetual futures holders',
            'bullish_signal': 'Negative funding (shorts paying longs) = contrarian long opportunity',
            'bearish_signal': 'Very high positive funding (>0.1%) = overleveraged longs, squeeze risk',
            'best_for': 'Contrarian plays and identifying crowded trades',
            'timeframe': 'Current 8-hour funding rate'
        }
    },
    'open_interest': {
        'name': 'Open Interest',
        'description': 'Changes in open interest',
        'default_weight': 0,
        'category': 'derivatives',
        'details': {
            'what_it_measures': 'Total number of outstanding futures contracts',
            'bullish_signal': 'Rising OI with rising price = new money entering longs',
            'bearish_signal': 'Rising OI with falling price = new shorts being opened',
            'best_for': 'Confirming trend strength and predicting liquidation cascades',
            'timeframe': '24h change in open interest'
        }
    },
    'rsi_divergence': {
        'name': 'RSI Divergence',
        'description': 'Bullish/bearish RSI divergence detection',
        'default_weight': 0,
        'category': 'technical',
        'details': {
            'what_it_measures': 'When price makes new highs/lows but RSI does not confirm',
            'bullish_signal': 'Price makes lower low but RSI makes higher low = bullish divergence',
            'bearish_signal': 'Price makes higher high but RSI makes lower high = bearish divergence',
            'best_for': 'Catching trend reversals before they happen',
            'timeframe': 'Detected on 1h and 4h timeframes'
        }
    },
    'volume_delta': {
        'name': 'Volume Delta',
        'description': 'Buy vs sell volume imbalance',
        'default_weight': 0,
        'category': 'volume',
        'details': {
            'what_it_measures': 'Difference between buying volume and selling volume per candle',
            'bullish_signal': 'Positive cumulative delta with price rising = genuine buying pressure',
            'bearish_signal': 'Negative cumulative delta with price falling = genuine selling pressure',
            'best_for': 'Confirming moves are backed by real order flow, not just price action',
            'timeframe': 'Cumulative delta over last 20 candles'
        }
    }
}

# Indicator category colors for UI
CATEGORY_COLORS = {
    'technical': '#3b82f6',  # blue
    'volume': '#10b981',     # green
    'sentiment': '#f59e0b',  # amber
    'market': '#8b5cf6',     # purple
    'orderbook': '#ec4899',  # pink
    'derivatives': '#06b6d4' # cyan
}

# Pre-built strategies with optimized weights
PRESET_STRATEGIES = {
    'trend_following': {
        'name': '📈 Trend Following',
        'description': 'Classic trend-following strategy. Best in strong trending markets. Rides momentum with proper trend confirmation.',
        'weights': {
            'trend_alignment': 30,
            'structure': 20,
            'momentum': 20,
            'adx': 15,
            'volume_profile': 15,
            'alpha': 0, 'sentiment': 0, 'order_flow': 0, 'support_resistance': 0,
            'macd': 0, 'bollinger': 0, 'funding_rate': 0, 'open_interest': 0,
            'rsi_divergence': 0, 'volume_delta': 0
        }
    },
    'momentum_scalper': {
        'name': '⚡ Momentum Scalper',
        'description': 'Quick momentum-based entries for scalp trades. Focuses on RSI, MACD, and volume for fast moves.',
        'weights': {
            'momentum': 30,
            'macd': 25,
            'volume_delta': 20,
            'order_flow': 15,
            'volume_profile': 10,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'sentiment': 0,
            'support_resistance': 0, 'bollinger': 0, 'adx': 0, 'funding_rate': 0,
            'open_interest': 0, 'rsi_divergence': 0
        }
    },
    'mean_reversion': {
        'name': '🔄 Mean Reversion',
        'description': 'Catches oversold bounces and overbought rejections. Best in ranging markets with clear support/resistance.',
        'weights': {
            'bollinger': 25,
            'momentum': 25,
            'support_resistance': 20,
            'rsi_divergence': 20,
            'volume_profile': 10,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'sentiment': 0,
            'order_flow': 0, 'macd': 0, 'adx': 0, 'funding_rate': 0,
            'open_interest': 0, 'volume_delta': 0
        }
    },
    'whale_tracker': {
        'name': '🐋 Whale Tracker',
        'description': 'Follows smart money by tracking order flow, volume imbalances, and derivatives positioning.',
        'weights': {
            'order_flow': 25,
            'volume_delta': 25,
            'open_interest': 20,
            'volume_profile': 15,
            'funding_rate': 15,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'sentiment': 0,
            'support_resistance': 0, 'macd': 0, 'bollinger': 0, 'adx': 0,
            'momentum': 0, 'rsi_divergence': 0
        }
    },
    'breakout_hunter': {
        'name': '🚀 Breakout Hunter',
        'description': 'Identifies high-probability breakouts using volatility squeeze, volume surge, and structure breaks.',
        'weights': {
            'bollinger': 20,
            'volume_profile': 20,
            'structure': 20,
            'adx': 20,
            'volume_delta': 20,
            'trend_alignment': 0, 'alpha': 0, 'sentiment': 0, 'order_flow': 0,
            'support_resistance': 0, 'macd': 0, 'funding_rate': 0, 'open_interest': 0,
            'momentum': 0, 'rsi_divergence': 0
        }
    },
    'contrarian_play': {
        'name': '🔮 Contrarian Play',
        'description': 'Goes against the crowd using funding rates, sentiment extremes, and RSI divergences.',
        'weights': {
            'funding_rate': 25,
            'sentiment': 25,
            'rsi_divergence': 25,
            'momentum': 15,
            'open_interest': 10,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'order_flow': 0,
            'support_resistance': 0, 'macd': 0, 'bollinger': 0, 'adx': 0,
            'volume_profile': 0, 'volume_delta': 0
        }
    },
    'altcoin_hunter': {
        'name': '💎 Altcoin Hunter',
        'description': 'Finds altcoins outperforming BTC with strong independent momentum. Best during alt seasons.',
        'weights': {
            'alpha': 35,
            'momentum': 25,
            'volume_profile': 20,
            'sentiment': 20,
            'trend_alignment': 0, 'structure': 0, 'order_flow': 0, 'support_resistance': 0,
            'macd': 0, 'bollinger': 0, 'adx': 0, 'funding_rate': 0,
            'open_interest': 0, 'rsi_divergence': 0, 'volume_delta': 0
        }
    },
    'swing_trader': {
        'name': '🎯 Swing Trader',
        'description': 'Multi-day holds based on higher timeframe structure, support/resistance, and trend alignment.',
        'weights': {
            'structure': 25,
            'trend_alignment': 25,
            'support_resistance': 20,
            'momentum': 15,
            'alpha': 15,
            'order_flow': 0, 'sentiment': 0, 'macd': 0, 'bollinger': 0,
            'adx': 0, 'funding_rate': 0, 'open_interest': 0, 'rsi_divergence': 0,
            'volume_profile': 0, 'volume_delta': 0
        }
    },
    'news_momentum': {
        'name': '📰 News & Momentum',
        'description': 'Capitalizes on news-driven moves with sentiment analysis and momentum confirmation.',
        'weights': {
            'sentiment': 35,
            'momentum': 25,
            'volume_profile': 20,
            'volume_delta': 20,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'order_flow': 0,
            'support_resistance': 0, 'macd': 0, 'bollinger': 0, 'adx': 0,
            'funding_rate': 0, 'open_interest': 0, 'rsi_divergence': 0
        }
    },
    'balanced_pro': {
        'name': '⚖️ Balanced Pro',
        'description': 'Well-rounded strategy using multiple confirmation signals. Lower risk, consistent results.',
        'weights': {
            'trend_alignment': 15,
            'momentum': 15,
            'structure': 15,
            'volume_profile': 15,
            'order_flow': 10,
            'support_resistance': 10,
            'alpha': 10,
            'sentiment': 10,
            'macd': 0, 'bollinger': 0, 'adx': 0, 'funding_rate': 0,
            'open_interest': 0, 'rsi_divergence': 0, 'volume_delta': 0
        }
    }
}


class PresetConfig:
    """Configuration for a single user preset"""
    
    def __init__(self, preset_id: int, name: str = None, weights: Dict[str, float] = None):
        self.preset_id = preset_id
        self.name = name or f"User Preset {preset_id}"
        self.weights = weights or {}
        self.enabled_indicators = [k for k, v in self.weights.items() if v > 0]
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'preset_id': self.preset_id,
            'name': self.name,
            'weights': self.weights,
            'enabled_indicators': self.enabled_indicators,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PresetConfig':
        preset = cls(
            preset_id=data.get('preset_id', 1),
            name=data.get('name'),
            weights=data.get('weights', {})
        )
        preset.created_at = data.get('created_at', preset.created_at)
        preset.updated_at = data.get('updated_at', preset.updated_at)
        return preset


class UserPresetModel(BaseScoringModel):
    """
    User-configurable scoring model with custom indicator weights.
    
    This model allows users to:
    - Select which indicators to include
    - Assign custom weights to each indicator
    - Save up to 3 named presets
    """
    
    # This will be overridden per-instance
    MODEL_INFO = ModelInfo(
        id='user_preset_1',
        name='User Preset 1',
        description='Custom scoring preset with user-defined indicator weights',
        version='1.0.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT Exchange Data', 'Custom Weights'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None, preset_id: int = 1):
        # Set model info based on preset_id
        self.preset_id = preset_id
        self._preset_config = None
        
        # Update MODEL_INFO for this instance
        self.__class__.MODEL_INFO = ModelInfo(
            id=f'user_preset_{preset_id}',
            name=f'User Preset {preset_id}',
            description='Custom scoring preset with user-defined indicator weights',
            version='1.0.0',
            category=ModelCategory.CUSTOM,
            requires_api_key=False,
            data_sources=['CCXT Exchange Data', 'Custom Weights'],
            supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
            update_frequency='real-time'
        )
        
        super().__init__(config)
        self._analyze_func = None
        self._load_preset()
    
    def _get_presets_file(self) -> str:
        """Get the path to the presets file"""
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'user_presets.json')
    
    def _load_preset(self):
        """Load preset configuration from file"""
        try:
            presets_file = self._get_presets_file()
            if os.path.exists(presets_file):
                with open(presets_file, 'r') as f:
                    all_presets = json.load(f)
                    preset_key = f'preset_{self.preset_id}'
                    if preset_key in all_presets:
                        self._preset_config = PresetConfig.from_dict(all_presets[preset_key])
                        # Update model name from preset
                        self.__class__.MODEL_INFO = ModelInfo(
                            id=f'user_preset_{self.preset_id}',
                            name=self._preset_config.name,
                            description=f'Custom preset: {self._preset_config.name}',
                            version='1.0.0',
                            category=ModelCategory.CUSTOM,
                            requires_api_key=False,
                            data_sources=['CCXT Exchange Data', 'Custom Weights'],
                            supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
                            update_frequency='real-time'
                        )
                        return
            
            # Create default preset
            default_weights = {k: v['default_weight'] for k, v in AVAILABLE_INDICATORS.items()}
            self._preset_config = PresetConfig(self.preset_id, weights=default_weights)
            
        except Exception as e:
            logger.error(f"Error loading preset {self.preset_id}: {e}")
            default_weights = {k: v['default_weight'] for k, v in AVAILABLE_INDICATORS.items()}
            self._preset_config = PresetConfig(self.preset_id, weights=default_weights)
    
    def save_preset(self, name: str, weights: Dict[str, float]) -> bool:
        """Save preset configuration to file"""
        try:
            self._preset_config.name = name
            self._preset_config.weights = weights
            self._preset_config.enabled_indicators = [k for k, v in weights.items() if v > 0]
            self._preset_config.updated_at = datetime.now(timezone.utc).isoformat()
            
            # Update model info
            self.__class__.MODEL_INFO = ModelInfo(
                id=f'user_preset_{self.preset_id}',
                name=name,
                description=f'Custom preset: {name}',
                version='1.0.0',
                category=ModelCategory.CUSTOM,
                requires_api_key=False,
                data_sources=['CCXT Exchange Data', 'Custom Weights'],
                supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
                update_frequency='real-time'
            )
            
            # Load existing presets
            presets_file = self._get_presets_file()
            all_presets = {}
            if os.path.exists(presets_file):
                with open(presets_file, 'r') as f:
                    all_presets = json.load(f)
            
            # Update this preset
            all_presets[f'preset_{self.preset_id}'] = self._preset_config.to_dict()
            
            # Save back
            with open(presets_file, 'w') as f:
                json.dump(all_presets, f, indent=2)
            
            logger.info(f"Saved preset {self.preset_id}: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving preset: {e}")
            return False
    
    def get_preset_config(self) -> Dict[str, Any]:
        """Get current preset configuration"""
        if self._preset_config:
            return self._preset_config.to_dict()
        return {}
    
    def initialize(self, api_key: str = None) -> bool:
        """Initialize by importing the MTF engine module"""
        try:
            import sys
            parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            
            try:
                from mtf_engine_v4_robust import analyze_ticker
                self._analyze_func = analyze_ticker
            except ImportError:
                from mtf_engine_v4 import analyze_ticker
                self._analyze_func = analyze_ticker
            
            self._initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Error initializing User Preset Model: {e}")
            return False
    
    def is_ready(self):
        if not self._initialized or self._analyze_func is None:
            return False, "Engine not loaded"
        if not self._preset_config or not self._preset_config.weights:
            return False, "Preset not configured"
        return True, "Ready"
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Run analysis using custom weighted scoring"""
        
        if self._analyze_func is None:
            logger.error("Engine not initialized")
            return None
        
        try:
            # Get raw signal from MTF engine
            raw_signal = self._analyze_func(
                ticker,
                context,
                exchange=exchange,
                run_backtest=run_backtest
            )
            
            if raw_signal is None:
                return None
            
            # Apply custom weights to recalculate score
            custom_score, custom_components = self._apply_custom_weights(raw_signal)
            
            # Update signal with custom score
            raw_signal['score'] = custom_score
            raw_signal['components'] = custom_components
            raw_signal['model_name'] = self._preset_config.name if self._preset_config else f'User Preset {self.preset_id}'
            raw_signal['model_id'] = f'user_preset_{self.preset_id}'
            
            # Convert to StandardSignal
            return self._convert_to_standard(raw_signal)
            
        except Exception as e:
            logger.error(f"User Preset analysis error for {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _apply_custom_weights(self, raw_signal: Dict[str, Any]) -> tuple:
        """Apply custom weights to calculate score"""
        
        weights = self._preset_config.weights if self._preset_config else {}
        original_components = raw_signal.get('components', {})
        
        # Map original component names to our indicator keys
        component_mapping = {
            'alpha': 'Alpha',
            'momentum': 'Momentum',
            'volume_profile': 'Volume Profile',
            'sentiment': 'Sentiment',
            'trend_alignment': 'Trend Alignment',
            'structure': 'Structure',
            'order_flow': 'Order Flow',
            'support_resistance': 'Support'
        }
        
        # Calculate total weight for normalization
        total_weight = sum(w for w in weights.values() if w > 0)
        if total_weight == 0:
            total_weight = 100
        
        custom_components = {}
        weighted_score = 0
        
        for indicator_key, component_name in component_mapping.items():
            weight = weights.get(indicator_key, 0)
            if weight > 0 and component_name in original_components:
                component_value = original_components[component_name]
                if isinstance(component_value, (int, float)):
                    normalized_weight = weight / total_weight
                    weighted_score += component_value * normalized_weight
                    custom_components[component_name] = component_value
        
        # Handle additional indicators that need calculation
        matrix = raw_signal.get('matrix', {})
        
        # MACD score from matrix
        if weights.get('macd', 0) > 0:
            macd_score = self._calculate_macd_score(matrix)
            custom_components['MACD'] = macd_score
            weighted_score += macd_score * (weights['macd'] / total_weight)
        
        # Bollinger Bands score from matrix
        if weights.get('bollinger', 0) > 0:
            bb_score = self._calculate_bb_score(matrix)
            custom_components['Bollinger'] = bb_score
            weighted_score += bb_score * (weights['bollinger'] / total_weight)
        
        # ADX score from regime
        if weights.get('adx', 0) > 0:
            adx_score = self._calculate_adx_score(raw_signal.get('regime', ''))
            custom_components['ADX'] = adx_score
            weighted_score += adx_score * (weights['adx'] / total_weight)
        
        # Apply penalties from original signal
        penalties = original_components.get('Penalties', {})
        if penalties:
            # Only sum numeric penalty values (some may be strings like 'Data Quality')
            total_penalty = sum(v for v in penalties.values() if isinstance(v, (int, float)))
            weighted_score = max(0, weighted_score + total_penalty)
            custom_components['Penalties'] = penalties
        
        return weighted_score, custom_components
    
    def _calculate_macd_score(self, matrix: Dict) -> float:
        """Calculate MACD score from matrix"""
        score = 50
        bullish_count = 0
        bearish_count = 0
        
        for tf, indicators in matrix.items():
            if tf == 'Agg':
                continue
            macd_val = indicators.get('MACD', '')
            if 'BULL' in str(macd_val).upper():
                bullish_count += 1
            elif 'BEAR' in str(macd_val).upper():
                bearish_count += 1
        
        if bullish_count > bearish_count:
            score = 60 + (bullish_count * 8)
        elif bearish_count > bullish_count:
            score = 40 - (bearish_count * 8)
        
        return max(0, min(100, score))
    
    def _calculate_bb_score(self, matrix: Dict) -> float:
        """Calculate Bollinger Bands score from matrix"""
        score = 50
        
        for tf, indicators in matrix.items():
            if tf == 'Agg':
                continue
            bb_val = indicators.get('BB', '')
            if 'LOWER' in str(bb_val).upper():
                score += 10  # Near lower band = potential bounce
            elif 'UPPER' in str(bb_val).upper():
                score -= 10  # Near upper band = potential resistance
        
        return max(0, min(100, score))
    
    def _calculate_adx_score(self, regime: str) -> float:
        """Calculate ADX score from regime string"""
        import re
        
        # Extract ADX value from regime string like "BULLISH (ADX 25.5)"
        match = re.search(r'ADX\s+(\d+\.?\d*)', regime)
        if match:
            adx_value = float(match.group(1))
            if adx_value > 40:
                return 90  # Strong trend
            elif adx_value > 25:
                return 70  # Moderate trend
            elif adx_value > 20:
                return 50  # Weak trend
            else:
                return 30  # No trend
        return 50
    
    def _convert_to_standard(self, raw: Dict[str, Any]) -> StandardSignal:
        """Convert raw signal to StandardSignal format"""
        
        raw_components = raw.get('components', {})
        components = SignalComponents(
            alpha=raw_components.get('Alpha', 50),
            momentum=raw_components.get('Momentum', 50),
            volume_profile=raw_components.get('Volume Profile', 50),
            sentiment=raw_components.get('Sentiment', 50),
            trend_alignment=raw_components.get('Trend Alignment', 50),
            structure=raw_components.get('Structure', 50),
            order_flow=raw_components.get('Order Flow', 50),
            support_resistance=raw_components.get('Support', 50),
            penalties=raw_components.get('Penalties', {}),
        )
        
        raw_exec = raw.get('exec', {})
        exec_params = ExecutionParams(
            direction=raw_exec.get('direction', raw.get('direction', 'LONG')),
            risk_usd=raw_exec.get('risk', 100),
            leverage=raw_exec.get('lev', 5),
            order_type=raw_exec.get('type', 'MARKET'),
            quantity=raw_exec.get('qty', 0),
            position_value=raw_exec.get('val', 0),
            margin_required=raw_exec.get('margin', 0),
            entry_price=raw_exec.get('entry', raw.get('price', 0)),
            stop_loss=raw_exec.get('sl', 0),
            algo_tp=raw_exec.get('algo_tp', 0),
        )
        
        raw_fib = raw.get('fib', {})
        fib_targets = FibTargets(
            support=raw_fib.get('supp', 0),
            tp1=raw_fib.get('tp1', 0),
            tp2=raw_fib.get('tp2', 0),
        )
        
        return StandardSignal(
            ticker=raw.get('ticker', ''),
            direction=raw.get('direction', 'LONG'),
            score=raw.get('score', 0),
            price=raw.get('price', 0),
            change_pct=raw.get('change_pct', 0),
            components=components,
            matrix=raw.get('matrix', {}),
            regime=raw.get('regime', 'UNKNOWN'),
            alpha=raw.get('alpha', {}),
            order_book=raw.get('ob', {}),
            structure=raw.get('structure', 'UNKNOWN'),
            momentum=raw.get('momentum', {}),
            vol_profile=raw.get('vol_profile', {}),
            sentiment=raw.get('sentiment', {}),
            classification=raw.get('classification', {}),
            backtest=raw.get('backtest', 'SKIPPED'),
            geo=raw.get('geo', 'UNKNOWN'),
            sr_levels=raw.get('sr_levels', {}),
            fib_levels=raw.get('fib_levels', {}),
            exec_params=exec_params,
            fib_targets=fib_targets,
            model_id=f'user_preset_{self.preset_id}',
            model_name=self._preset_config.name if self._preset_config else f'User Preset {self.preset_id}',
            data_issues=raw.get('data_issues', []),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )


# Create preset model classes for each slot
class UserPreset1Model(UserPresetModel):
    MODEL_INFO = ModelInfo(
        id='user_preset_1',
        name='User Preset 1',
        description='Custom scoring preset #1 - Configure your own indicator weights',
        version='1.0.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT Exchange Data', 'Custom Weights'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config, preset_id=1)


class UserPreset2Model(UserPresetModel):
    MODEL_INFO = ModelInfo(
        id='user_preset_2',
        name='User Preset 2',
        description='Custom scoring preset #2 - Configure your own indicator weights',
        version='1.0.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT Exchange Data', 'Custom Weights'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config, preset_id=2)


class UserPreset3Model(UserPresetModel):
    MODEL_INFO = ModelInfo(
        id='user_preset_3',
        name='User Preset 3',
        description='Custom scoring preset #3 - Configure your own indicator weights',
        version='1.0.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT Exchange Data', 'Custom Weights'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config, preset_id=3)


# Export available indicators for API
def get_available_indicators() -> Dict[str, Any]:
    """Get list of available indicators with metadata"""
    return {
        'indicators': AVAILABLE_INDICATORS,
        'categories': CATEGORY_COLORS
    }
