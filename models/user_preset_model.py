"""
USER PRESET SCORING MODEL - PATCHED v1.3
=========================================
Allows users to create custom scoring presets by selecting indicators
and assigning custom weights.

CRITICAL FIX v1.3:
- Score is calculated using ONLY indicators with weight > 0
- All other indicators are shown as "INFO ONLY" and do NOT affect the score
- model_weights and active_indicators are passed to frontend for correct highlighting
"""

import logging
import json
import os
import re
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
        'ta_key': 'alpha',
        'component_key': 'Alpha'
    },
    'momentum': {
        'name': 'Momentum (RSI)',
        'description': 'RSI-based momentum strength',
        'default_weight': 20,
        'category': 'technical',
        'ta_key': 'rsi',
        'component_key': 'Momentum'
    },
    'volume_profile': {
        'name': 'Volume Profile (VWAP)',
        'description': 'Volume relative to average, VWAP position',
        'default_weight': 10,
        'category': 'volume',
        'ta_key': 'volume',
        'component_key': 'Volume Profile'
    },
    'sentiment': {
        'name': 'News Sentiment',
        'description': 'Sentiment from crypto news sources',
        'default_weight': 10,
        'category': 'sentiment',
        'ta_key': 'sentiment',
        'component_key': 'Sentiment'
    },
    'trend_alignment': {
        'name': 'Trend Alignment (EMA)',
        'description': 'EMA alignment across timeframes',
        'default_weight': 20,
        'category': 'technical',
        'ta_key': 'ema',
        'component_key': 'Trend Alignment'
    },
    'structure': {
        'name': 'Market Structure',
        'description': 'Higher highs/lows pattern detection',
        'default_weight': 10,
        'category': 'technical',
        'ta_key': 'structure',
        'component_key': 'Structure'
    },
    'order_flow': {
        'name': 'Order Flow',
        'description': 'Order book imbalance and wall detection',
        'default_weight': 10,
        'category': 'orderbook',
        'ta_key': 'orderflow',
        'component_key': 'Order Flow'
    },
    'support_resistance': {
        'name': 'Support/Resistance',
        'description': 'Price position relative to S/R levels',
        'default_weight': 5,
        'category': 'technical',
        'ta_key': 'sr',
        'component_key': 'Support'
    },
    'macd': {
        'name': 'MACD',
        'description': 'Moving Average Convergence Divergence',
        'default_weight': 0,
        'category': 'technical',
        'ta_key': 'macd',
        'component_key': None
    },
    'bollinger': {
        'name': 'Bollinger Bands',
        'description': 'Volatility and mean reversion signals',
        'default_weight': 0,
        'category': 'technical',
        'ta_key': 'bb',
        'component_key': None
    },
    'adx': {
        'name': 'ADX (Trend Strength)',
        'description': 'Average Directional Index for trend strength',
        'default_weight': 0,
        'category': 'technical',
        'ta_key': 'adx',
        'component_key': None
    },
    'stochastic': {
        'name': 'Stochastic',
        'description': 'Stochastic oscillator',
        'default_weight': 0,
        'category': 'technical',
        'ta_key': 'stoch',
        'component_key': None
    },
    'funding_rate': {
        'name': 'Funding Rate',
        'description': 'Perpetual futures funding rate sentiment',
        'default_weight': 0,
        'category': 'derivatives',
        'ta_key': 'funding',
        'component_key': None
    },
    'open_interest': {
        'name': 'Open Interest',
        'description': 'Changes in open interest',
        'default_weight': 0,
        'category': 'derivatives',
        'ta_key': 'oi',
        'component_key': None
    },
    'rsi_divergence': {
        'name': 'RSI Divergence',
        'description': 'Bullish/bearish RSI divergence detection',
        'default_weight': 0,
        'category': 'technical',
        'ta_key': 'rsi',
        'component_key': None
    },
    'volume_delta': {
        'name': 'Volume Delta',
        'description': 'Buy vs sell volume imbalance',
        'default_weight': 0,
        'category': 'volume',
        'ta_key': 'volume',
        'component_key': None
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
        'description': 'Classic trend-following strategy',
        'weights': {
            'trend_alignment': 30, 'structure': 20, 'momentum': 20, 'adx': 15, 'volume_profile': 15,
            'alpha': 0, 'sentiment': 0, 'order_flow': 0, 'support_resistance': 0,
            'macd': 0, 'bollinger': 0, 'funding_rate': 0, 'open_interest': 0,
            'rsi_divergence': 0, 'volume_delta': 0, 'stochastic': 0
        }
    },
    'momentum_scalper': {
        'name': '⚡ Momentum Scalper',
        'description': 'Quick momentum-based entries',
        'weights': {
            'momentum': 30, 'macd': 25, 'volume_delta': 20, 'order_flow': 15, 'volume_profile': 10,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'sentiment': 0,
            'support_resistance': 0, 'bollinger': 0, 'adx': 0, 'funding_rate': 0,
            'open_interest': 0, 'rsi_divergence': 0, 'stochastic': 0
        }
    },
    'mean_reversion': {
        'name': '🔄 Mean Reversion',
        'description': 'Catches oversold bounces',
        'weights': {
            'bollinger': 25, 'momentum': 25, 'support_resistance': 20, 'rsi_divergence': 20, 'volume_profile': 10,
            'trend_alignment': 0, 'structure': 0, 'alpha': 0, 'sentiment': 0,
            'order_flow': 0, 'macd': 0, 'adx': 0, 'funding_rate': 0,
            'open_interest': 0, 'volume_delta': 0, 'stochastic': 0
        }
    }
}


class PresetConfig:
    """Configuration for a user preset"""
    
    def __init__(
        self,
        preset_id: int,
        name: str = None,
        weights: Dict[str, float] = None,
        enabled_indicators: List[str] = None,
        created_at: str = None,
        updated_at: str = None
    ):
        self.preset_id = preset_id
        self.name = name or f"User Preset {preset_id}"
        self.weights = weights or {}
        self.enabled_indicators = enabled_indicators or []
        self.created_at = created_at or datetime.now(timezone.utc).isoformat()
        self.updated_at = updated_at or self.created_at
    
    def get_active_weights(self) -> Dict[str, float]:
        """Return ONLY weights that are > 0 - these are the scoring indicators"""
        return {k: v for k, v in self.weights.items() if v and v > 0}
    
    def get_active_indicators(self) -> List[str]:
        """Return list of indicator keys that have weight > 0"""
        return [k for k, v in self.weights.items() if v and v > 0]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'preset_id': self.preset_id,
            'name': self.name,
            'weights': self.weights,
            'enabled_indicators': self.get_active_indicators(),
            'active_weights': self.get_active_weights(),
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PresetConfig':
        return cls(
            preset_id=data.get('preset_id', 1),
            name=data.get('name'),
            weights=data.get('weights', {}),
            enabled_indicators=data.get('enabled_indicators', []),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )


class UserPresetModel(BaseScoringModel):
    """
    User-configurable scoring model with custom indicator weights.
    
    CRITICAL v1.3: Score is calculated using ONLY indicators where weight > 0.
    Indicators with weight = 0 are shown for information only and do NOT affect the score.
    """
    
    MODEL_INFO = ModelInfo(
        id='user_preset_1',
        name='User Preset 1',
        description='Custom scoring with user-defined indicator weights',
        version='1.3.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT Exchange Data', 'Custom Weights'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None, preset_id: int = 1):
        self.preset_id = preset_id
        self._preset_config = None
        
        # Update MODEL_INFO for this preset
        self.__class__.MODEL_INFO = ModelInfo(
            id=f'user_preset_{preset_id}',
            name=f'User Preset {preset_id}',
            description='Custom scoring with user-defined weights',
            version='1.3.0',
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
                            version='1.3.0',
                            category=ModelCategory.CUSTOM,
                            requires_api_key=False,
                            data_sources=['CCXT Exchange Data', 'Custom Weights'],
                            supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
                            update_frequency='real-time'
                        )
                        logger.info(f"Loaded preset {self.preset_id}: {self._preset_config.name}")
                        logger.info(f"Active indicators: {self._preset_config.get_active_indicators()}")
                        return
            
            # Create default preset with all weights at 0 (user must select)
            default_weights = {k: 0 for k in AVAILABLE_INDICATORS}
            self._preset_config = PresetConfig(self.preset_id, weights=default_weights)
            
        except Exception as e:
            logger.error(f"Error loading preset {self.preset_id}: {e}")
            default_weights = {k: 0 for k in AVAILABLE_INDICATORS}
            self._preset_config = PresetConfig(self.preset_id, weights=default_weights)
    
    def save_preset(self, name: str, weights: Dict[str, float]) -> bool:
        """Save preset configuration to file"""
        try:
            self._preset_config.name = name
            self._preset_config.weights = weights
            self._preset_config.enabled_indicators = [k for k, v in weights.items() if v and v > 0]
            self._preset_config.updated_at = datetime.now(timezone.utc).isoformat()
            
            # Update model info
            self.__class__.MODEL_INFO = ModelInfo(
                id=f'user_preset_{self.preset_id}',
                name=name,
                description=f'Custom preset: {name}',
                version='1.3.0',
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
            logger.info(f"Active indicators: {self._preset_config.get_active_indicators()}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving preset: {e}")
            return False
    
    def get_preset_config(self) -> Dict[str, Any]:
        """Get current preset configuration"""
        if self._preset_config:
            return self._preset_config.to_dict()
        return {}
    
    def get_weights(self) -> Dict[str, float]:
        """Get current weights"""
        if self._preset_config:
            return self._preset_config.weights.copy()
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
        if not self._preset_config:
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
        """
        Run analysis using custom weighted scoring.
        
        CRITICAL v1.3: Score uses ONLY indicators with weight > 0.
        """
        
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
            
            # CRITICAL v1.3: Calculate score using ONLY weight > 0 indicators
            custom_score, custom_components, active_indicators, active_weights = self._calculate_custom_score(raw_signal)
            
            # Update signal with custom score
            raw_signal['score'] = custom_score
            raw_signal['components'] = custom_components
            raw_signal['model_name'] = self._preset_config.name if self._preset_config else f'User Preset {self.preset_id}'
            raw_signal['model_id'] = f'user_preset_{self.preset_id}'
            
            # CRITICAL v1.3: Pass active weights and indicators to frontend
            raw_signal['model_weights'] = active_weights
            raw_signal['active_indicators'] = active_indicators
            raw_signal['is_user_model'] = True
            
            logger.info(f"[{ticker}] Score: {custom_score:.1f} from {len(active_indicators)} indicators: {active_indicators}")
            
            # Convert to StandardSignal
            return self._convert_to_standard(raw_signal)
            
        except Exception as e:
            logger.error(f"User Preset analysis error for {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _calculate_custom_score(self, raw_signal: Dict[str, Any]) -> tuple:
        """
        Calculate score using ONLY indicators with weight > 0.
        
        Returns: (score, components_dict, active_indicator_keys, active_weights_dict)
        """
        
        if not self._preset_config:
            return 50, {}, [], {}
        
        weights = self._preset_config.weights
        original_components = raw_signal.get('components', {})
        matrix = raw_signal.get('matrix', {})
        
        # Map our indicator keys to component names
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
        
        # CRITICAL: Get ONLY weights > 0
        active_weights = {k: v for k, v in weights.items() if v and v > 0}
        
        if not active_weights:
            logger.warning("No active indicators selected (all weights are 0)")
            return 50, {}, [], {}
        
        total_weight = sum(active_weights.values())
        logger.info(f"Active weights: {active_weights}, total: {total_weight}")
        
        custom_components = {}
        weighted_score = 0
        active_indicators = []
        
        # Process standard components - ONLY if weight > 0
        for indicator_key, component_name in component_mapping.items():
            weight = weights.get(indicator_key, 0)
            if weight and weight > 0 and component_name in original_components:
                component_value = original_components[component_name]
                if isinstance(component_value, (int, float)):
                    contribution = component_value * (weight / total_weight)
                    weighted_score += contribution
                    custom_components[component_name] = component_value
                    active_indicators.append(indicator_key)
                    logger.debug(f"  {indicator_key}: {component_value} * {weight}/{total_weight} = {contribution:.2f}")
        
        # Process technical indicators that need calculation - ONLY if weight > 0
        
        # MACD
        if weights.get('macd', 0) > 0:
            macd_score = self._calculate_macd_score(matrix)
            custom_components['MACD'] = macd_score
            weighted_score += macd_score * (weights['macd'] / total_weight)
            active_indicators.append('macd')
        
        # Bollinger Bands
        if weights.get('bollinger', 0) > 0:
            bb_score = self._calculate_bb_score(matrix)
            custom_components['Bollinger'] = bb_score
            weighted_score += bb_score * (weights['bollinger'] / total_weight)
            active_indicators.append('bollinger')
        
        # ADX
        if weights.get('adx', 0) > 0:
            adx_score = self._calculate_adx_score(raw_signal.get('regime', ''))
            custom_components['ADX'] = adx_score
            weighted_score += adx_score * (weights['adx'] / total_weight)
            active_indicators.append('adx')
        
        # Stochastic
        if weights.get('stochastic', 0) > 0:
            stoch_score = self._calculate_stoch_score(matrix)
            custom_components['Stochastic'] = stoch_score
            weighted_score += stoch_score * (weights['stochastic'] / total_weight)
            active_indicators.append('stochastic')
        
        # Funding Rate
        if weights.get('funding_rate', 0) > 0:
            funding_score = self._calculate_funding_score(raw_signal)
            custom_components['Funding'] = funding_score
            weighted_score += funding_score * (weights['funding_rate'] / total_weight)
            active_indicators.append('funding_rate')
        
        # Open Interest
        if weights.get('open_interest', 0) > 0:
            oi_score = self._calculate_oi_score(raw_signal)
            custom_components['OI'] = oi_score
            weighted_score += oi_score * (weights['open_interest'] / total_weight)
            active_indicators.append('open_interest')
        
        # RSI Divergence
        if weights.get('rsi_divergence', 0) > 0:
            div_score = self._calculate_divergence_score(raw_signal)
            custom_components['Divergence'] = div_score
            weighted_score += div_score * (weights['rsi_divergence'] / total_weight)
            active_indicators.append('rsi_divergence')
        
        # Volume Delta
        if weights.get('volume_delta', 0) > 0:
            vdelta_score = self._calculate_volume_delta_score(raw_signal)
            custom_components['VolumeDelta'] = vdelta_score
            weighted_score += vdelta_score * (weights['volume_delta'] / total_weight)
            active_indicators.append('volume_delta')
        
        # Apply penalties from original signal (always apply)
        penalties = original_components.get('Penalties', {})
        if penalties:
            total_penalty = sum(v for v in penalties.values() if isinstance(v, (int, float)))
            weighted_score = max(0, min(100, weighted_score + total_penalty))
            custom_components['Penalties'] = penalties
        
        logger.info(f"Final score: {weighted_score:.1f} from: {active_indicators}")
        
        return weighted_score, custom_components, active_indicators, active_weights
    
    def _calculate_macd_score(self, matrix: Dict) -> float:
        """Calculate MACD score from matrix"""
        bullish_count = 0
        bearish_count = 0
        
        for tf, indicators in matrix.items():
            if tf == 'Agg':
                continue
            macd_val = str(indicators.get('MACD', '')).upper()
            if 'BULL' in macd_val:
                bullish_count += 1
            elif 'BEAR' in macd_val:
                bearish_count += 1
        
        if bullish_count > bearish_count:
            return min(100, 60 + bullish_count * 8)
        elif bearish_count > bullish_count:
            return max(0, 40 - bearish_count * 8)
        return 50
    
    def _calculate_bb_score(self, matrix: Dict) -> float:
        """Calculate Bollinger Bands score from matrix"""
        score = 50
        
        for tf, indicators in matrix.items():
            if tf == 'Agg':
                continue
            bb_val = str(indicators.get('BB', '')).upper()
            if 'LOWER' in bb_val:
                score += 10  # Near lower band = potential bounce
            elif 'UPPER' in bb_val:
                score -= 10  # Near upper band = potential resistance
        
        return max(0, min(100, score))
    
    def _calculate_adx_score(self, regime: str) -> float:
        """Calculate ADX score from regime string"""
        match = re.search(r'ADX\s*[:\s]*(\d+\.?\d*)', str(regime))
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
    
    def _calculate_stoch_score(self, matrix: Dict) -> float:
        """Calculate Stochastic score from matrix"""
        bullish_count = 0
        bearish_count = 0
        
        for tf, indicators in matrix.items():
            if tf == 'Agg':
                continue
            stoch_val = str(indicators.get('STOCH', indicators.get('Stoch', ''))).upper()
            if 'BULL' in stoch_val or 'OVERSOLD' in stoch_val:
                bullish_count += 1
            elif 'BEAR' in stoch_val or 'OVERBOUGHT' in stoch_val:
                bearish_count += 1
        
        if bullish_count > bearish_count:
            return min(100, 60 + bullish_count * 8)
        elif bearish_count > bullish_count:
            return max(0, 40 - bearish_count * 8)
        return 50
    
    def _calculate_funding_score(self, raw_signal: Dict) -> float:
        """Calculate funding rate score"""
        funding = raw_signal.get('funding_rate')
        if funding is None:
            return 50
        
        # Normalize if needed
        fp = funding * 100 if abs(funding) < 1 else funding
        direction = raw_signal.get('direction', 'LONG')
        
        if direction == 'LONG':
            if fp < -0.05:
                return 80  # Negative funding = bullish contrarian
            elif fp < 0:
                return 65
            elif fp < 0.05:
                return 50
            elif fp < 0.1:
                return 35
            else:
                return 20  # Very high positive = bearish
        else:  # SHORT
            if fp > 0.05:
                return 80  # High positive = shorts getting paid
            elif fp > 0:
                return 65
            else:
                return 50
    
    def _calculate_oi_score(self, raw_signal: Dict) -> float:
        """Calculate open interest score"""
        oi = raw_signal.get('oi', {})
        if not oi:
            return 50
        
        change = oi.get('change_pct', oi.get('change', 0))
        price_change = raw_signal.get('change_pct', 0)
        direction = raw_signal.get('direction', 'LONG')
        
        if direction == 'LONG':
            if change > 5 and price_change > 0:
                return 80  # Rising OI + rising price = bullish
            elif change > 0 and price_change > 0:
                return 65
            elif change > 5 and price_change < 0:
                return 30  # Rising OI + falling price = bearish
        else:
            if change > 5 and price_change < 0:
                return 80
            elif change > 0 and price_change < 0:
                return 65
        
        return 50
    
    def _calculate_divergence_score(self, raw_signal: Dict) -> float:
        """Calculate RSI divergence score"""
        momentum = raw_signal.get('momentum', {})
        divergence = str(momentum.get('divergence', '')).upper()
        direction = raw_signal.get('direction', 'LONG')
        
        if 'BULLISH' in divergence:
            return 75 if direction == 'LONG' else 35
        elif 'BEARISH' in divergence:
            return 35 if direction == 'LONG' else 75
        
        return 50
    
    def _calculate_volume_delta_score(self, raw_signal: Dict) -> float:
        """Calculate volume delta score"""
        vol_profile = raw_signal.get('vol_profile', {})
        delta = vol_profile.get('delta', vol_profile.get('buy_sell_ratio', 1.0))
        direction = raw_signal.get('direction', 'LONG')
        
        if isinstance(delta, (int, float)):
            if direction == 'LONG':
                if delta > 1.3:
                    return 80
                elif delta > 1.1:
                    return 65
                elif delta < 0.7:
                    return 30
            else:
                if delta < 0.7:
                    return 80
                elif delta < 0.9:
                    return 65
                elif delta > 1.3:
                    return 30
        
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
            custom={k: v for k, v in raw_components.items() if k not in 
                   ['Alpha', 'Momentum', 'Volume Profile', 'Sentiment', 
                    'Trend Alignment', 'Structure', 'Order Flow', 'Support', 'Penalties']}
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
            algo_tp=raw_exec.get('algo_tp', 0)
        )
        
        raw_fib = raw.get('fib', {})
        fib_targets = FibTargets(
            support=raw_fib.get('supp', 0),
            tp1=raw_fib.get('tp1', 0),
            tp2=raw_fib.get('tp2', 0)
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
            funding_rate=raw.get('funding_rate'),
            oi=raw.get('oi', {}),
            model_id=f'user_preset_{self.preset_id}',
            model_name=self._preset_config.name if self._preset_config else f'User Preset {self.preset_id}',
            data_issues=raw.get('data_issues', []),
            timestamp=datetime.now(timezone.utc).isoformat(),
            # CRITICAL v1.3: Include user model fields
            model_weights=raw.get('model_weights', {}),
            active_indicators=raw.get('active_indicators', []),
            is_user_model=True
        )


# Preset model instances
class UserPreset1Model(UserPresetModel):
    """User Preset 1"""
    MODEL_INFO = ModelInfo(
        id='user_preset_1',
        name='User Preset 1',
        description='Custom scoring preset #1',
        version='1.3.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config, preset_id=1)


class UserPreset2Model(UserPresetModel):
    """User Preset 2"""
    MODEL_INFO = ModelInfo(
        id='user_preset_2',
        name='User Preset 2',
        description='Custom scoring preset #2',
        version='1.3.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config, preset_id=2)


class UserPreset3Model(UserPresetModel):
    """User Preset 3"""
    MODEL_INFO = ModelInfo(
        id='user_preset_3',
        name='User Preset 3',
        description='Custom scoring preset #3',
        version='1.3.0',
        category=ModelCategory.CUSTOM,
        requires_api_key=False,
        data_sources=['CCXT'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config, preset_id=3)


def get_available_indicators() -> Dict[str, Any]:
    """Return available indicators for the UI"""
    return {
        'indicators': AVAILABLE_INDICATORS,
        'categories': CATEGORY_COLORS,
        'strategies': PRESET_STRATEGIES
    }
