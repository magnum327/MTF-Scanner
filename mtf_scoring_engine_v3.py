"""
Multi-Timeframe Weighted Scoring Engine v3.0 - ENHANCED
Advanced crypto signal detection with:
- Expanded indicators (RSI, Bollinger Bands, EMA crossovers, Support/Resistance)
- Optimized performance with caching
- Market regime detection
- Risk management integration
- Confidence intervals and backtesting metrics
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class Timeframe(Enum):
    """Timeframe definitions with optimized weights"""
    M1 = ('1m', 0.05)   # 5% - Noise filter
    M5 = ('5m', 0.10)   # 10% - Short-term momentum
    M15 = ('15m', 0.15) # 15% - Scalping confirmation
    H1 = ('1h', 0.25)   # 25% - Primary trend
    H4 = ('4h', 0.30)   # 30% - Strongest weight
    D1 = ('1d', 0.15)   # 15% - Long-term bias
    
    @property
    def interval(self):
        return self.value[0]
    
    @property
    def weight(self):
        return self.value[1]

class MarketRegime(Enum):
    """Market condition states"""
    BULL_STRONG = "Bull Strong"
    BULL_WEAK = "Bull Weak"
    SIDEWAYS = "Sideways"
    BEAR_WEAK = "Bear Weak"
    BEAR_STRONG = "Bear Strong"

@dataclass
class IndicatorScores:
    """Expanded indicator scores (0-100)"""
    # Original indicators
    macd_score: float = 0.0
    stoch_rsi_score: float = 0.0
    volume_score: float = 0.0
    fib_score: float = 0.0
    adx_score: float = 0.0
    
    # New indicators
    rsi_score: float = 0.0
    bollinger_score: float = 0.0
    ema_cross_score: float = 0.0
    support_resistance_score: float = 0.0
    
    total: float = 0.0

@dataclass
class RiskMetrics:
    """Risk management calculations"""
    stop_loss: float = 0.0
    take_profit_1: float = 0.0
    take_profit_2: float = 0.0
    take_profit_3: float = 0.0
    risk_reward_ratio: float = 0.0
    position_size_pct: float = 0.0
    max_loss_pct: float = 2.0
    
@dataclass
class ConfidenceMetrics:
    """Statistical confidence measures"""
    signal_strength: float = 0.0  # 0-100
    timeframe_agreement: float = 0.0  # % of TFs agreeing
    indicator_consensus: float = 0.0  # % of indicators agreeing
    historical_win_rate: float = 0.0  # Backtested (if available)
    volatility_adjusted_confidence: float = 0.0

@dataclass
class QuantFactors:
    """Quantitative factor scores for statistical validation"""
    momentum: float = 50.0
    mean_reversion: float = 50.0
    volatility_quality: float = 50.0
    volume_profile: float = 50.0
    risk_adjusted: float = 50.0
    composite: float = 50.0

# === SMART TIMEFRAME ANALYSIS - NEW ENUMS ===

class TradeType(Enum):
    """Trade classification based on timeframe cluster"""
    SCALP = "Scalp"          # Minutes to 1 hour
    DAY_TRADE = "Day Trade"  # Hours to 1 day
    SWING = "Swing"          # Days to week
    POSITION = "Position"    # Weeks to month

class ConfluencePattern(Enum):
    """How well timeframes agree"""
    CASCADE = "Cascade"      # Lower TFs confirmed by higher (best)
    ALIGNED = "Aligned"      # All TFs agree (good)
    MIXED = "Mixed"          # Some agreement (caution)
    DIVERGENT = "Divergent"  # Poor agreement (avoid)

@dataclass
class ReversalSignals:
    """Comprehensive reversal detection"""
    is_reversal: bool
    confidence: str  # HIGH, MODERATE, LOW
    composite_score: float  # 0-100
    
    # Individual method scores
    divergence_score: float = 0.0
    sr_bounce_score: float = 0.0
    exhaustion_score: float = 0.0
    structure_score: float = 0.0
    candle_score: float = 0.0
    volume_score: float = 0.0
    
    # Details
    reversal_type: str = "NONE"  # BULLISH, BEARISH, NONE
    key_level: Optional[float] = None

@dataclass
class TradeTypeInfo:
    """Trade type classification result"""
    trade_type: TradeType
    confidence: float  # 0-100
    primary_timeframes: List[str]
    recommended_duration: str

@dataclass
class ConfluenceAnalysis:
    """Timeframe agreement analysis"""
    pattern: ConfluencePattern
    quality_score: float  # 0-100
    agreement_pct: float
    cascade_score: float
    recommendation: str

@dataclass
class TimeframeAnalysis:
    """Enhanced analysis for a single timeframe"""
    timeframe: Timeframe
    scores: IndicatorScores
    weighted_score: float = 0.0
    signal_direction: str = "NEUTRAL"
    market_regime: MarketRegime = MarketRegime.SIDEWAYS
    volatility: float = 0.0

@dataclass
class TokenStrengthReport:
    """Enhanced final report for a token"""
    # Required fields (no defaults) - MUST come first
    symbol: str
    total_score: float
    direction: str
    confidence: ConfidenceMetrics
    timeframe_breakdown: Dict[str, TimeframeAnalysis]
    btc_correlation: float
    btc_divergence_score: float
    dominant_timeframes: List[str]
    confidence_level: str
    market_regime: MarketRegime
    risk_metrics: RiskMetrics
    price: float
    volume_24h: float
    price_change_24h: float
    atr: float
    
    # Optional fields (with defaults) - MUST come after required fields
    quant_factors: Optional[QuantFactors] = None
    combined_score: Optional[float] = None
    scan_timestamp: datetime = field(default_factory=datetime.now)
    
    # Smart timeframe analysis fields
    trade_type: Optional[TradeType] = None
    trade_type_confidence: float = 0.0
    recommended_duration: str = ""
    confluence_pattern: Optional[ConfluencePattern] = None
    confluence_quality: float = 0.0
    dynamic_weights: Optional[Dict[str, float]] = None
    reversal_signals: Optional[ReversalSignals] = None
    volatility_level: str = "MEDIUM"
    optimal_entry: float = 0.0
    
class PerformanceCache:
    """Caching layer for expensive calculations"""
    
    def __init__(self, ttl_seconds: int = 300):
        self.cache = {}
        self.ttl = ttl_seconds
    
    def get(self, key: str):
        if key in self.cache:
            data, timestamp = self.cache[key]
            if (datetime.now() - timestamp).total_seconds() < self.ttl:
                return data
            else:
                del self.cache[key]
        return None
    
    def set(self, key: str, data):
        self.cache[key] = (data, datetime.now())
    
    def clear(self):
        self.cache.clear()

class QuantitativeScorer:
    """
    Multi-factor quantitative analysis for crypto tokens.
    Validates MTF signals with statistical factors.
    """
    
    @staticmethod
    def normalize(value: float, min_val: float, max_val: float) -> float:
        """Normalize value to 0-100 range"""
        if max_val == min_val:
            return 50.0
        normalized = ((value - min_val) / (max_val - min_val)) * 100
        return np.clip(normalized, 0, 100)
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, period: int = 14) -> float:
        """Calculate RSI"""
        try:
            close = df['close']
            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / (loss + 1e-10)
            rsi = 100 - (100 / (1 + rs))
            return rsi.iloc[-1]
        except:
            return 50.0
    
    @staticmethod
    def calculate_obv(df: pd.DataFrame) -> np.array:
        """Calculate On-Balance Volume"""
        try:
            close = df['close'].values
            volume = df['volume'].values
            obv = np.zeros(len(close))
            obv[0] = volume[0]
            
            for i in range(1, len(close)):
                if close[i] > close[i-1]:
                    obv[i] = obv[i-1] + volume[i]
                elif close[i] < close[i-1]:
                    obv[i] = obv[i-1] - volume[i]
                else:
                    obv[i] = obv[i-1]
            
            return obv
        except:
            return np.zeros(len(df))
    
    def calculate_momentum_factor(self, df: pd.DataFrame) -> float:
        """Multi-timeframe momentum score (0-100)"""
        try:
            close = df['close'].values
            
            mom_1d = (close[-1] / close[-2] - 1) if len(close) >= 2 else 0
            mom_5d = (close[-1] / close[-6] - 1) if len(close) >= 6 else 0
            mom_20d = (close[-1] / close[-21] - 1) if len(close) >= 21 else 0
            mom_60d = (close[-1] / close[-61] - 1) if len(close) >= 61 else 0
            
            mom_1d_norm = self.normalize(mom_1d, -0.1, 0.1)
            mom_5d_norm = self.normalize(mom_5d, -0.2, 0.2)
            mom_20d_norm = self.normalize(mom_20d, -0.3, 0.3)
            mom_60d_norm = self.normalize(mom_60d, -0.5, 0.5)
            
            momentum_score = (
                0.15 * mom_1d_norm +
                0.25 * mom_5d_norm +
                0.35 * mom_20d_norm +
                0.25 * mom_60d_norm
            )
            
            if mom_5d > mom_20d > 0:
                momentum_score *= 1.1
            elif mom_5d < mom_20d < 0:
                momentum_score *= 0.9
            
            return float(np.clip(momentum_score, 0, 100))
        except:
            return 50.0
    
    def calculate_mean_reversion_factor(self, df: pd.DataFrame) -> float:
        """Mean reversion potential (0-100)"""
        try:
            close = df['close'].values
            
            mean_20 = pd.Series(close).rolling(20).mean().iloc[-1]
            std_20 = pd.Series(close).rolling(20).std().iloc[-1]
            z_score = (close[-1] - mean_20) / (std_20 + 1e-10)
            
            rsi = self.calculate_rsi(df)
            
            score = 50.0
            
            if z_score < -2 and rsi < 30:
                score = 90
            elif z_score < -1.5 and rsi < 35:
                score = 75
            elif z_score < -1 and rsi < 40:
                score = 65
            elif z_score > 2 and rsi > 70:
                score = 90
            elif z_score > 1.5 and rsi > 65:
                score = 75
            elif z_score > 1 and rsi > 60:
                score = 65
            elif abs(z_score) < 0.5:
                score = 45
            
            return float(np.clip(score, 0, 100))
        except:
            return 50.0
    
    def calculate_volatility_factor(self, df: pd.DataFrame) -> float:
        """Volatility quality score (0-100)"""
        try:
            returns = df['close'].pct_change().dropna()
            
            volatility = returns.std() * np.sqrt(365 * 24)
            
            vol_rolling = returns.rolling(24).std()
            vol_stability = vol_rolling.std() / (vol_rolling.mean() + 1e-10)
            
            actual_move = abs(df['close'].iloc[-1] - df['close'].iloc[-24])
            high_24 = df['high'].iloc[-24:].max()
            low_24 = df['low'].iloc[-24:].min()
            potential_move = high_24 - low_24
            efficiency = actual_move / (potential_move + 1e-10)
            
            score = 50.0
            
            if 0.15 < volatility < 0.35 and vol_stability < 0.3 and efficiency > 0.5:
                score = 85
            elif 0.10 < volatility < 0.50 and vol_stability < 0.5:
                score = 70
            elif volatility < 0.05:
                score = 30
            elif volatility > 0.60:
                score = 40
            else:
                score = 55
            
            return float(np.clip(score, 0, 100))
        except:
            return 50.0
    
    def calculate_volume_factor(self, df: pd.DataFrame) -> float:
        """Volume profile score (0-100)"""
        try:
            volume = df['volume'].values
            close = df['close'].values
            
            vol_sma_10 = pd.Series(volume).rolling(10).mean().iloc[-1]
            vol_sma_50 = pd.Series(volume).rolling(50).mean().iloc[-1]
            vol_trend = vol_sma_10 / (vol_sma_50 + 1e-10)
            
            obv = self.calculate_obv(df)
            if len(obv) >= 20:
                obv_trend = obv[-1] / (obv[-20] + 1e-10)
            else:
                obv_trend = 1.0
            
            price_change = (close[-1] / close[-10] - 1) if len(close) >= 10 else 0
            volume_change = (vol_sma_10 / pd.Series(volume).rolling(10).mean().iloc[-10] - 1) if len(volume) >= 10 else 0
            
            confirmation = (price_change > 0 and volume_change > 0) or \
                          (price_change < 0 and volume_change > 0)
            
            score = 50.0
            
            if vol_trend > 1.4 and confirmation:
                score = 90
            elif vol_trend > 1.2:
                score = 75
            elif vol_trend > 1.0:
                score = 60
            elif vol_trend < 0.7:
                score = 35
            elif vol_trend < 0.8:
                score = 45
            
            if obv_trend > 1.05:
                score = min(100, score + 10)
            elif obv_trend < 0.95:
                score = max(0, score - 10)
            
            return float(np.clip(score, 0, 100))
        except:
            return 50.0
    
    def calculate_risk_adjusted_factor(self, df: pd.DataFrame) -> float:
        """Risk-adjusted return score (0-100)"""
        try:
            returns = df['close'].pct_change().dropna()
            
            if len(returns) < 30:
                return 50.0
            
            mean_return = returns.mean()
            std_return = returns.std()
            sharpe = (mean_return / (std_return + 1e-10)) * np.sqrt(365 * 24)
            
            downside_returns = returns[returns < 0]
            if len(downside_returns) > 0:
                downside_std = downside_returns.std()
                sortino = (mean_return / (downside_std + 1e-10)) * np.sqrt(365 * 24)
            else:
                sortino = sharpe
            
            cumulative = (1 + returns).cumprod()
            running_max = cumulative.expanding().max()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = abs(drawdown.min()) if len(drawdown) > 0 else 0.01
            
            annual_return = mean_return * 365 * 24
            calmar = annual_return / (max_drawdown + 1e-10)
            
            score = 50.0
            
            if sharpe > 2 and sortino > 2.5:
                score = 95
            elif sharpe > 1.5 and sortino > 2:
                score = 80
            elif sharpe > 1 and sortino > 1.5:
                score = 65
            elif sharpe > 0.5:
                score = 50
            else:
                score = 35
            
            if calmar > 3:
                score = min(100, score + 10)
            elif calmar < 1:
                score = max(0, score - 10)
            
            return float(np.clip(score, 0, 100))
        except:
            return 50.0
    
    def analyze(self, df: pd.DataFrame, direction: str = "LONG") -> QuantFactors:
        """
        Calculate all quantitative factors.
        
        Args:
            df: Price/volume data
            direction: "LONG" or "SHORT" for context
        
        Returns:
            QuantFactors with all scores
        """
        momentum = self.calculate_momentum_factor(df)
        mean_reversion = self.calculate_mean_reversion_factor(df)
        volatility = self.calculate_volatility_factor(df)
        volume = self.calculate_volume_factor(df)
        risk_adjusted = self.calculate_risk_adjusted_factor(df)
        
        # Adjust for direction
        if direction == "SHORT":
            momentum = 100 - momentum
        
        # Weighted composite score
        weights = {
            'momentum': 0.25,
            'mean_reversion': 0.20,
            'volatility': 0.20,
            'volume': 0.15,
            'risk_adjusted': 0.20
        }
        
        composite = (
            momentum * weights['momentum'] +
            mean_reversion * weights['mean_reversion'] +
            volatility * weights['volatility'] +
            volume * weights['volume'] +
            risk_adjusted * weights['risk_adjusted']
        )
        
        return QuantFactors(
            momentum=round(momentum, 2),
            mean_reversion=round(mean_reversion, 2),
            volatility_quality=round(volatility, 2),
            volume_profile=round(volume, 2),
            risk_adjusted=round(risk_adjusted, 2),
            composite=round(composite, 2)
        )


# ============================================================================
# SMART TIMEFRAME ANALYSIS - REVERSAL DETECTION
# ============================================================================

class ReversalDetector:
    """Advanced reversal pattern detection"""
    
    @staticmethod
    def find_swing_highs(data: np.array, window: int = 5) -> List[int]:
        """Find swing high indices"""
        highs = []
        for i in range(window, len(data) - window):
            if all(data[i] >= data[i-j] for j in range(1, window+1)) and \
               all(data[i] >= data[i+j] for j in range(1, window+1)):
                highs.append(i)
        return highs
    
    @staticmethod
    def find_swing_lows(data: np.array, window: int = 5) -> List[int]:
        """Find swing low indices"""
        lows = []
        for i in range(window, len(data) - window):
            if all(data[i] <= data[i-j] for j in range(1, window+1)) and \
               all(data[i] <= data[i+j] for j in range(1, window+1)):
                lows.append(i)
        return lows
    
    @staticmethod
    def detect_divergence(price_data: pd.Series, indicator_data: pd.Series) -> float:
        """Detect price/indicator divergence. Returns 0-100 score"""
        try:
            price_arr = price_data.values
            indicator_arr = indicator_data.values
            
            price_highs_idx = ReversalDetector.find_swing_highs(price_arr)
            indicator_highs_idx = ReversalDetector.find_swing_highs(indicator_arr)
            
            if len(price_highs_idx) >= 2 and len(indicator_highs_idx) >= 2:
                p_high1, p_high2 = price_arr[price_highs_idx[-2]], price_arr[price_highs_idx[-1]]
                i_high1, i_high2 = indicator_arr[indicator_highs_idx[-2]], indicator_arr[indicator_highs_idx[-1]]
                
                if p_high2 > p_high1 and i_high2 < i_high1:
                    divergence_strength = abs(p_high2 - p_high1) / p_high1
                    return min(85, 60 + divergence_strength * 1000)
            
            price_lows_idx = ReversalDetector.find_swing_lows(price_arr)
            indicator_lows_idx = ReversalDetector.find_swing_lows(indicator_arr)
            
            if len(price_lows_idx) >= 2 and len(indicator_lows_idx) >= 2:
                p_low1, p_low2 = price_arr[price_lows_idx[-2]], price_arr[price_lows_idx[-1]]
                i_low1, i_low2 = indicator_arr[indicator_lows_idx[-2]], indicator_arr[indicator_lows_idx[-1]]
                
                if p_low2 < p_low1 and i_low2 > i_low1:
                    divergence_strength = abs(p_low1 - p_low2) / p_low1
                    return min(85, 60 + divergence_strength * 1000)
            
            return 0.0
        except:
            return 0.0
    
    @staticmethod
    def detect_sr_bounce(df: pd.DataFrame, sr_levels: List[float]) -> Tuple[float, Optional[float]]:
        """Detect support/resistance bounce. Returns (score, level)"""
        try:
            current_price = df['close'].iloc[-1]
            
            if not sr_levels:
                return 0.0, None
            
            nearest_level = min(sr_levels, key=lambda x: abs(x - current_price))
            distance_pct = abs(current_price - nearest_level) / current_price
            
            if distance_pct < 0.008:
                last_candle = df.iloc[-1]
                body = abs(last_candle['close'] - last_candle['open'])
                
                lower_wick = min(last_candle['open'], last_candle['close']) - last_candle['low']
                if current_price < nearest_level and lower_wick > body * 1.5:
                    return 85.0, nearest_level
                
                upper_wick = last_candle['high'] - max(last_candle['open'], last_candle['close'])
                if current_price > nearest_level and upper_wick > body * 1.5:
                    return 85.0, nearest_level
                
                return 60.0, nearest_level
            elif distance_pct < 0.02:
                return 40.0, nearest_level
            
            return 0.0, None
        except:
            return 0.0, None
    
    @staticmethod
    def detect_exhaustion(df: pd.DataFrame, rsi: float) -> float:
        """Detect trend exhaustion. Returns 0-100 score"""
        try:
            score = 0.0
            
            if rsi < 25:
                score += 35
            elif rsi > 75:
                score += 35
            elif rsi < 30 or rsi > 70:
                score += 20
            
            volume = df['volume'].values
            avg_volume = volume[-20:-1].mean()
            current_volume = volume[-1]
            
            if current_volume > avg_volume * 2.5:
                score += 30
            elif current_volume > avg_volume * 1.8:
                score += 20
            
            close = df['close'].values
            recent_range = abs(close[-1] - close[-5])
            previous_range = abs(close[-5] - close[-10])
            
            if previous_range > 0 and recent_range < previous_range * 0.4:
                score += 25
            elif previous_range > 0 and recent_range < previous_range * 0.6:
                score += 15
            
            return min(score, 90.0)
        except:
            return 0.0
    
    @staticmethod
    def detect_structure_change(df: pd.DataFrame) -> float:
        """Detect market structure change. Returns 0-100 score"""
        try:
            close = df['close'].values
            
            highs_idx = ReversalDetector.find_swing_highs(close)
            lows_idx = ReversalDetector.find_swing_lows(close)
            
            score = 0.0
            
            if len(highs_idx) >= 3:
                high_values = [close[i] for i in highs_idx[-3:]]
                if high_values[0] > high_values[1] > high_values[2]:
                    score = 75.0
                elif high_values[1] > high_values[2]:
                    score = 50.0
            
            if len(lows_idx) >= 3:
                low_values = [close[i] for i in lows_idx[-3:]]
                if low_values[0] < low_values[1] < low_values[2]:
                    score = max(score, 75.0)
                elif low_values[1] < low_values[2]:
                    score = max(score, 50.0)
            
            return score
        except:
            return 0.0
    
    @staticmethod
    def detect_reversal_candles(df: pd.DataFrame) -> float:
        """Detect reversal candlestick patterns. Returns 0-100 score"""
        try:
            last_candle = df.iloc[-1]
            
            open_price = last_candle['open']
            close_price = last_candle['close']
            high = last_candle['high']
            low = last_candle['low']
            
            body = abs(close_price - open_price)
            total_range = high - low
            
            if total_range == 0:
                return 0.0
            
            lower_wick = min(open_price, close_price) - low
            upper_wick = high - max(open_price, close_price)
            
            score = 0.0
            
            if lower_wick > body * 2 and lower_wick > total_range * 0.6:
                score = 75.0 if upper_wick < body else 60.0
            elif upper_wick > body * 2 and upper_wick > total_range * 0.6:
                score = 75.0 if lower_wick < body else 60.0
            elif body < total_range * 0.1:
                score = 50.0
            
            return score
        except:
            return 0.0
    
    @staticmethod
    def detect_volume_reversal(df: pd.DataFrame) -> float:
        """Detect volume-confirmed reversal. Returns 0-100 score"""
        try:
            close = df['close'].values
            volume = df['volume'].values
            
            trend_up = close[-1] > close[-20]
            
            counter_trend_indices = []
            for i in range(-5, 0):
                is_down_candle = close[i] < close[i-1]
                if (trend_up and is_down_candle) or (not trend_up and not is_down_candle):
                    counter_trend_indices.append(i)
            
            if len(counter_trend_indices) >= 3:
                counter_volumes = [volume[i] for i in counter_trend_indices]
                
                if counter_volumes[-1] > counter_volumes[0] * 1.5:
                    return 70.0
                elif counter_volumes[-1] > counter_volumes[0] * 1.2:
                    return 50.0
            
            return 0.0
        except:
            return 0.0
    
    @staticmethod
    def calculate_composite_reversal(df: pd.DataFrame, indicators: dict) -> ReversalSignals:
        """Combine all reversal detection methods"""
        try:
            rsi = indicators.get('rsi', 50.0)
            
            divergence_score = ReversalDetector.detect_divergence(
                df['close'], 
                pd.Series([rsi] * len(df))
            )
            
            sr_levels = []
            if len(df) >= 50:
                recent_highs = df['high'].iloc[-50:].nlargest(3).values
                recent_lows = df['low'].iloc[-50:].nsmallest(3).values
                sr_levels = list(recent_highs) + list(recent_lows)
            
            sr_score, key_level = ReversalDetector.detect_sr_bounce(df, sr_levels)
            exhaustion_score = ReversalDetector.detect_exhaustion(df, rsi)
            structure_score = ReversalDetector.detect_structure_change(df)
            candle_score = ReversalDetector.detect_reversal_candles(df)
            volume_score = ReversalDetector.detect_volume_reversal(df)
            
            weights = {
                'divergence': 0.25,
                'sr_bounce': 0.25,
                'exhaustion': 0.20,
                'structure': 0.15,
                'candles': 0.10,
                'volume': 0.05
            }
            
            composite = (
                divergence_score * weights['divergence'] +
                sr_score * weights['sr_bounce'] +
                exhaustion_score * weights['exhaustion'] +
                structure_score * weights['structure'] +
                candle_score * weights['candles'] +
                volume_score * weights['volume']
            )
            
            current_trend = "UP" if df['close'].iloc[-1] > df['close'].iloc[-20] else "DOWN"
            
            if composite > 60:
                is_reversal = True
                reversal_type = "BEARISH" if current_trend == "UP" else "BULLISH"
                confidence = "HIGH" if composite > 75 else "MODERATE"
            else:
                is_reversal = False
                reversal_type = "NONE"
                confidence = "LOW"
            
            return ReversalSignals(
                is_reversal=is_reversal,
                confidence=confidence,
                composite_score=composite,
                divergence_score=divergence_score,
                sr_bounce_score=sr_score,
                exhaustion_score=exhaustion_score,
                structure_score=structure_score,
                candle_score=candle_score,
                volume_score=volume_score,
                reversal_type=reversal_type,
                key_level=key_level
            )
        except:
            return ReversalSignals(
                is_reversal=False,
                confidence="LOW",
                composite_score=0.0,
                reversal_type="NONE"
            )


# ============================================================================
# SMART TIMEFRAME ANALYSIS - TRADE TYPE CLASSIFICATION
# ============================================================================

class TradeTypeClassifier:
    """Intelligently classifies the type of trading opportunity"""
    
    WEIGHT_TEMPLATES = {
        TradeType.SCALP: {
            '1m': 0.30, '5m': 0.35, '15m': 0.25, '1h': 0.10, '4h': 0.00, '1d': 0.00
        },
        TradeType.DAY_TRADE: {
            '1m': 0.00, '5m': 0.00, '15m': 0.20, '1h': 0.35, '4h': 0.35, '1d': 0.10
        },
        TradeType.SWING: {
            '1m': 0.00, '5m': 0.00, '15m': 0.00, '1h': 0.15, '4h': 0.40, '1d': 0.45
        },
        TradeType.POSITION: {
            '1m': 0.00, '5m': 0.00, '15m': 0.00, '1h': 0.00, '4h': 0.30, '1d': 0.70
        }
    }
    
    @staticmethod
    def detect_trade_type(timeframe_analyses: Dict) -> TradeTypeInfo:
        """Determines the optimal trade type based on signal strength distribution"""
        
        cluster_scores = {}
        
        for trade_type, weights in TradeTypeClassifier.WEIGHT_TEMPLATES.items():
            score = 0.0
            available_weight = 0.0
            
            for tf, weight in weights.items():
                if weight > 0 and tf in timeframe_analyses:
                    analysis = timeframe_analyses[tf]
                    tf_strength = analysis.scores.total
                    score += tf_strength * weight
                    available_weight += weight
            
            if available_weight > 0:
                cluster_scores[trade_type] = score / available_weight
            else:
                cluster_scores[trade_type] = 0.0
        
        if not cluster_scores:
            return TradeTypeInfo(
                trade_type=TradeType.DAY_TRADE,
                confidence=50.0,
                primary_timeframes=['1h', '4h'],
                recommended_duration="4-24 hours"
            )
        
        dominant_type = max(cluster_scores, key=cluster_scores.get)
        dominant_score = cluster_scores[dominant_type]
        
        sorted_scores = sorted(cluster_scores.values(), reverse=True)
        if len(sorted_scores) > 1:
            confidence = min(100, (dominant_score / (sorted_scores[1] + 1)) * 50)
        else:
            confidence = dominant_score
        
        primary_tfs = [
            tf for tf, weight in TradeTypeClassifier.WEIGHT_TEMPLATES[dominant_type].items()
            if weight > 0.2
        ]
        
        duration_map = {
            TradeType.SCALP: "5-60 minutes",
            TradeType.DAY_TRADE: "2-24 hours",
            TradeType.SWING: "1-7 days",
            TradeType.POSITION: "1-4 weeks"
        }
        
        return TradeTypeInfo(
            trade_type=dominant_type,
            confidence=confidence,
            primary_timeframes=primary_tfs,
            recommended_duration=duration_map[dominant_type]
        )


# ============================================================================
# SMART TIMEFRAME ANALYSIS - DYNAMIC WEIGHTING
# ============================================================================

class DynamicWeightCalculator:
    """Calculates adaptive weights for timeframes"""
    
    @staticmethod
    def calculate_alignment_bonus(tf: str, timeframe_analyses: Dict) -> float:
        """Calculate bonus for adjacent timeframe alignment"""
        tf_order = ['1m', '5m', '15m', '1h', '4h', '1d']
        
        if tf not in tf_order:
            return 1.0
        
        current_idx = tf_order.index(tf)
        current_direction = timeframe_analyses[tf].signal_direction
        
        alignment_count = 0
        checked_count = 0
        
        for offset in [-1, 1]:
            adjacent_idx = current_idx + offset
            if 0 <= adjacent_idx < len(tf_order):
                adjacent_tf = tf_order[adjacent_idx]
                if adjacent_tf in timeframe_analyses:
                    checked_count += 1
                    if timeframe_analyses[adjacent_tf].signal_direction == current_direction:
                        alignment_count += 1
        
        if checked_count == 0:
            return 1.0
        
        alignment_ratio = alignment_count / checked_count
        
        if alignment_ratio == 1.0:
            return 1.20
        elif alignment_ratio >= 0.5:
            return 1.10
        else:
            return 0.90
    
    @staticmethod
    def calculate_dynamic_weights(
        timeframe_analyses: Dict,
        trade_type: TradeType,
        volatility: float
    ) -> Dict[str, float]:
        """Calculate adaptive weights for each timeframe"""
        
        base_weights = TradeTypeClassifier.WEIGHT_TEMPLATES[trade_type].copy()
        adjusted_weights = {}
        
        for tf in timeframe_analyses.keys():
            if tf not in base_weights or base_weights[tf] == 0:
                adjusted_weights[tf] = 0.0
                continue
            
            analysis = timeframe_analyses[tf]
            base_weight = base_weights[tf]
            
            signal_strength = analysis.scores.total
            strength_mult = 0.8 + (signal_strength / 100) * 0.4
            
            if volatility > 0.5:
                if tf in ['1m', '5m', '15m']:
                    vol_mult = 1.15
                elif tf in ['1h']:
                    vol_mult = 1.05
                else:
                    vol_mult = 0.90
            elif volatility < 0.2:
                if tf in ['4h', '1d']:
                    vol_mult = 1.10
                elif tf in ['1h']:
                    vol_mult = 1.05
                else:
                    vol_mult = 0.95
            else:
                vol_mult = 1.0
            
            alignment_mult = DynamicWeightCalculator.calculate_alignment_bonus(
                tf, timeframe_analyses
            )
            
            final_weight = base_weight * strength_mult * vol_mult * alignment_mult
            adjusted_weights[tf] = max(0.0, final_weight)
        
        total = sum(adjusted_weights.values())
        if total > 0:
            adjusted_weights = {tf: w/total for tf, w in adjusted_weights.items()}
        else:
            adjusted_weights = {tf: 1.0/len(timeframe_analyses) for tf in timeframe_analyses}
        
        return adjusted_weights


# ============================================================================
# SMART TIMEFRAME ANALYSIS - CONFLUENCE ANALYSIS
# ============================================================================

class ConfluenceAnalyzer:
    """Analyzes how well timeframes agree on the signal"""
    
    @staticmethod
    def analyze_confluence(timeframe_analyses: Dict) -> ConfluenceAnalysis:
        """Comprehensive confluence analysis"""
        
        tf_order = ['1m', '5m', '15m', '1h', '4h', '1d']
        available_tfs = [tf for tf in tf_order if tf in timeframe_analyses]
        
        if len(available_tfs) < 2:
            return ConfluenceAnalysis(
                pattern=ConfluencePattern.MIXED,
                quality_score=50.0,
                agreement_pct=50.0,
                cascade_score=50.0,
                recommendation="Insufficient timeframes for confluence analysis"
            )
        
        cascade_score = 0.0
        comparisons = 0
        
        for i in range(len(available_tfs) - 1):
            current_tf = available_tfs[i]
            next_tf = available_tfs[i + 1]
            
            current_dir = timeframe_analyses[current_tf].signal_direction
            next_dir = timeframe_analyses[next_tf].signal_direction
            
            comparisons += 1
            
            if current_dir == next_dir and current_dir != "NEUTRAL":
                cascade_score += 25
            elif current_dir == "NEUTRAL" or next_dir == "NEUTRAL":
                cascade_score += 10
            else:
                cascade_score -= 15
        
        if comparisons > 0:
            cascade_score = max(0, min(100, 50 + cascade_score / comparisons))
        
        directions = [
            timeframe_analyses[tf].signal_direction 
            for tf in available_tfs 
            if timeframe_analyses[tf].signal_direction != "NEUTRAL"
        ]
        
        if directions:
            direction_counts = {}
            for d in directions:
                direction_counts[d] = direction_counts.get(d, 0) + 1
            
            max_count = max(direction_counts.values())
            agreement_pct = (max_count / len(directions)) * 100
        else:
            agreement_pct = 0.0
        
        if cascade_score > 70 and agreement_pct > 80:
            pattern = ConfluencePattern.CASCADE
            quality = 95
            recommendation = "Excellent multi-timeframe alignment. High confidence trade."
        elif agreement_pct > 75:
            pattern = ConfluencePattern.ALIGNED
            quality = 80
            recommendation = "Strong timeframe agreement. Good setup."
        elif agreement_pct > 55:
            pattern = ConfluencePattern.MIXED
            quality = 60
            recommendation = "Mixed signals across timeframes. Trade with caution."
        else:
            pattern = ConfluencePattern.DIVERGENT
            quality = 35
            recommendation = "Poor timeframe alignment. Avoid or wait for better setup."
        
        return ConfluenceAnalysis(
            pattern=pattern,
            quality_score=quality,
            agreement_pct=agreement_pct,
            cascade_score=cascade_score,
            recommendation=recommendation
        )


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def classify_volatility(df) -> Tuple[str, float]:
    """Classify volatility level and return (level, value)"""
    try:
        returns = df['close'].pct_change().dropna()
        volatility = returns.std() * np.sqrt(365 * 24)
        
        if volatility > 0.6:
            return "HIGH", volatility
        elif volatility > 0.3:
            return "MEDIUM", volatility
        else:
            return "LOW", volatility
    except:
        return "MEDIUM", 0.3


class MTFScoringEngine:
    """
    Enhanced Multi-Timeframe Weighted Scoring Engine v3.0
    """
    
    # Optimized indicator weights (sum = 1.0)
    INDICATOR_WEIGHTS = {
        'macd': 0.15,
        'stoch_rsi': 0.12,
        'volume': 0.18,
        'fib': 0.10,
        'adx': 0.12,
        'rsi': 0.13,
        'bollinger': 0.10,
        'ema_cross': 0.08,
        'support_resistance': 0.02
    }
    
    # Optimized thresholds
    LONG_THRESHOLD = 62.0
    SHORT_THRESHOLD = 62.0
    STRONG_CONFIDENCE = 68.0  # Good quality with 50%+ consensus required
    ELITE_CONFIDENCE = 76.0   # Exceptional with 60%+ consensus required
    
    def __init__(self):
        self.cache = PerformanceCache(ttl_seconds=300)
    
    @staticmethod
    def calculate_macd_score(df: pd.DataFrame) -> float:
        """Enhanced MACD scoring with trend strength"""
        try:
            exp12 = df['close'].ewm(span=12, adjust=False).mean()
            exp26 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = exp12 - exp26
            df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
            df['histogram'] = df['macd'] - df['signal']
            
            hist = df['histogram'].iloc[-1]
            prev_hist = df['histogram'].iloc[-2]
            macd = df['macd'].iloc[-1]
            signal = df['signal'].iloc[-1]
            
            score = 50.0
            
            # 1. Histogram momentum (35 points)
            hist_std = df['histogram'].std() + 1e-10
            if hist > 0:
                momentum_strength = min(abs(hist) / hist_std, 1.5)
                if hist > prev_hist:
                    score += 20 * min(momentum_strength, 1.0)
                else:
                    score += 10 * min(momentum_strength, 1.0)
            else:
                momentum_strength = min(abs(hist) / hist_std, 1.5)
                if hist < prev_hist:
                    score -= 20 * min(momentum_strength, 1.0)
                else:
                    score -= 10 * min(momentum_strength, 1.0)
            
            # 2. Crossover distance (30 points)
            crossover_dist = macd - signal
            dist_normalized = crossover_dist / (df['macd'].std() + 1e-10)
            score += 30 * np.clip(dist_normalized, -1, 1)
            
            # 3. Recent crossover bonus (25 points)
            prev_macd = df['macd'].iloc[-2]
            prev_signal = df['signal'].iloc[-2]
            if (prev_macd < prev_signal) and (macd > signal):
                score += 25
            elif (prev_macd > prev_signal) and (macd < signal):
                score -= 25
            
            # 4. Trend persistence (10 points)
            recent_hist = df['histogram'].iloc[-5:]
            if len(recent_hist) >= 5:
                persistence = (recent_hist > 0).sum() / len(recent_hist)
                score += 10 * (persistence * 2 - 1)
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_rsi_score(df: pd.DataFrame, period: int = 14) -> float:
        """Standard RSI scoring with divergence detection"""
        try:
            delta = df['close'].diff()
            gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
            loss = -delta.clip(upper=0).ewm(alpha=1/period, adjust=False).mean()
            rs = gain / (loss + 1e-10)
            df['rsi'] = 100 - (100 / (1 + rs))
            
            rsi = df['rsi'].iloc[-1]
            prev_rsi = df['rsi'].iloc[-2]
            
            score = 50.0
            
            # 1. Oversold/Overbought (40 points)
            if rsi < 30:  # Oversold - bullish
                oversold_strength = (30 - rsi) / 30
                score += 40 * oversold_strength
            elif rsi > 70:  # Overbought - bearish
                overbought_strength = (rsi - 70) / 30
                score -= 40 * overbought_strength
            elif 40 <= rsi <= 60:  # Neutral zone gets slight boost
                score += 10
            
            # 2. RSI momentum (30 points)
            rsi_change = rsi - prev_rsi
            score += 30 * np.clip(rsi_change / 10, -1, 1)
            
            # 3. Divergence detection (30 points)
            if len(df) >= 20:
                price_trend = (df['close'].iloc[-1] - df['close'].iloc[-20]) / df['close'].iloc[-20]
                rsi_trend = (df['rsi'].iloc[-1] - df['rsi'].iloc[-20]) / 100
                
                # Bullish divergence: price down, RSI up
                if price_trend < -0.05 and rsi_trend > 0:
                    score += 30
                # Bearish divergence: price up, RSI down
                elif price_trend > 0.05 and rsi_trend < 0:
                    score -= 30
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_stoch_rsi_score(df: pd.DataFrame, period: int = 14) -> float:
        """Enhanced Stochastic RSI with faster response"""
        try:
            delta = df['close'].diff()
            gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
            loss = -delta.clip(upper=0).ewm(alpha=1/period, adjust=False).mean()
            rs = gain / (loss + 1e-10)
            df['rsi'] = 100 - (100 / (1 + rs))
            
            stoch_rsi = (df['rsi'] - df['rsi'].rolling(14).min()) / \
                        (df['rsi'].rolling(14).max() - df['rsi'].rolling(14).min() + 1e-10)
            
            df['stoch_k'] = stoch_rsi.rolling(3).mean() * 100
            df['stoch_d'] = df['stoch_k'].rolling(3).mean()
            
            k = df['stoch_k'].iloc[-1]
            d = df['stoch_d'].iloc[-1]
            prev_k = df['stoch_k'].iloc[-2]
            
            score = 50.0
            
            # 1. Extreme zones (40 points)
            if k < 20:
                score += 40 * (20 - k) / 20
            elif k > 80:
                score -= 40 * (k - 80) / 20
            
            # 2. K/D relationship (30 points)
            if k > d:
                score += 15 * min((k - d) / 10, 2.0)
            else:
                score -= 15 * min((d - k) / 10, 2.0)
            
            # 3. Momentum (20 points)
            k_momentum = k - prev_k
            score += 20 * np.clip(k_momentum / 10, -1, 1)
            
            # 4. Crossover bonus (10 points)
            prev_d = df['stoch_d'].iloc[-2]
            if (prev_k < prev_d) and (k > d):
                score += 10
            elif (prev_k > prev_d) and (k < d):
                score -= 10
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_volume_score(df: pd.DataFrame) -> float:
        """Enhanced volume with distribution analysis"""
        try:
            # VWAP calculation
            df['vwap'] = (df['volume'] * (df['high'] + df['low'] + df['close']) / 3).cumsum() / \
                         df['volume'].cumsum()
            
            vol_ma = df['volume'].rolling(20).mean()
            current_vol = df['volume'].iloc[-1]
            avg_vol = vol_ma.iloc[-1]
            
            price = df['close'].iloc[-1]
            vwap = df['vwap'].iloc[-1]
            
            score = 50.0
            
            # 1. Volume strength (35 points)
            vol_ratio = current_vol / (avg_vol + 1e-10)
            if vol_ratio > 1.5:
                vol_score = min((vol_ratio - 1) / 2, 1.0) * 35
                if df['close'].iloc[-1] > df['close'].iloc[-2]:
                    score += vol_score
                else:
                    score -= vol_score * 0.6
            elif vol_ratio < 0.5:
                score -= 15
            
            # 2. VWAP positioning (30 points)
            vwap_distance = ((price - vwap) / vwap) * 100
            if vwap_distance > 0:
                strength = min(abs(vwap_distance) / 2, 1.0)
                score += 30 * strength
            else:
                strength = min(abs(vwap_distance) / 2, 1.0)
                score -= 30 * strength
            
            # 3. Volume trend (20 points)
            if len(df) >= 5:
                vol_trend = df['volume'].iloc[-5:].values
                vol_increasing = np.mean(np.diff(vol_trend) > 0)
                score += 20 * (vol_increasing * 2 - 1)
            
            # 4. On-balance volume (15 points)
            if len(df) >= 10:
                obv = np.where(df['close'].diff() > 0, df['volume'], -df['volume']).cumsum()
                obv_ma = pd.Series(obv).rolling(10).mean()
                if obv[-1] > obv_ma.iloc[-1]:
                    score += 15
                else:
                    score -= 15
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_bollinger_score(df: pd.DataFrame, period: int = 20) -> float:
        """Bollinger Bands for volatility and reversal signals"""
        try:
            df['bb_middle'] = df['close'].rolling(period).mean()
            df['bb_std'] = df['close'].rolling(period).std()
            df['bb_upper'] = df['bb_middle'] + (df['bb_std'] * 2)
            df['bb_lower'] = df['bb_middle'] - (df['bb_std'] * 2)
            
            price = df['close'].iloc[-1]
            upper = df['bb_upper'].iloc[-1]
            lower = df['bb_lower'].iloc[-1]
            middle = df['bb_middle'].iloc[-1]
            
            score = 50.0
            
            # 1. Position within bands (40 points)
            band_width = upper - lower
            if band_width > 0:
                position = (price - lower) / band_width
                
                if position < 0.2:  # Near lower band - oversold
                    score += 40 * (0.2 - position) / 0.2
                elif position > 0.8:  # Near upper band - overbought
                    score -= 40 * (position - 0.8) / 0.2
                elif 0.4 <= position <= 0.6:  # Middle - neutral
                    score += 10
            
            # 2. Band squeeze (30 points) - volatility contraction
            if len(df) >= 50:
                current_width = (upper - lower) / middle
                avg_width = ((df['bb_upper'] - df['bb_lower']) / df['bb_middle']).iloc[-50:].mean()
                
                if current_width < avg_width * 0.7:  # Squeeze
                    score += 30  # Breakout imminent
            
            # 3. Price action (30 points)
            if price > upper:  # Outside upper - very overbought
                score -= 30
            elif price < lower:  # Outside lower - very oversold
                score += 30
            elif price > middle:  # Above middle - bullish
                score += 15
            else:  # Below middle - bearish
                score -= 15
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_ema_cross_score(df: pd.DataFrame) -> float:
        """EMA crossover system (9/21, 50/200)"""
        try:
            df['ema9'] = df['close'].ewm(span=9, adjust=False).mean()
            df['ema21'] = df['close'].ewm(span=21, adjust=False).mean()
            
            score = 50.0
            
            # Short-term crossover (9/21) - 60 points
            ema9 = df['ema9'].iloc[-1]
            ema21 = df['ema21'].iloc[-1]
            prev_ema9 = df['ema9'].iloc[-2]
            prev_ema21 = df['ema21'].iloc[-2]
            
            distance_pct = ((ema9 - ema21) / ema21) * 100
            
            if ema9 > ema21:  # Bullish
                score += 30 * min(abs(distance_pct), 1.0)
            else:  # Bearish
                score -= 30 * min(abs(distance_pct), 1.0)
            
            # Recent crossover bonus (30 points)
            if (prev_ema9 < prev_ema21) and (ema9 > ema21):
                score += 30
            elif (prev_ema9 > prev_ema21) and (ema9 < ema21):
                score -= 30
            
            # Long-term trend (50/200) if enough data - 20 points
            if len(df) >= 200:
                df['ema50'] = df['close'].ewm(span=50, adjust=False).mean()
                df['ema200'] = df['close'].ewm(span=200, adjust=False).mean()
                
                if df['ema50'].iloc[-1] > df['ema200'].iloc[-1]:
                    score += 20
                else:
                    score -= 20
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_fib_score(df: pd.DataFrame, lookback: int = 50) -> float:
        """Enhanced Fibonacci with dynamic lookback"""
        try:
            high = df['high'].iloc[-lookback:].max()
            low = df['low'].iloc[-lookback:].min()
            price = df['close'].iloc[-1]
            
            diff = high - low
            fib_0 = high
            fib_236 = high - diff * 0.236
            fib_382 = high - diff * 0.382
            fib_500 = high - diff * 0.500
            fib_618 = high - diff * 0.618
            fib_786 = high - diff * 0.786
            fib_100 = low
            
            score = 50.0
            trend_up = df['close'].iloc[-1] > df['close'].iloc[-20]
            
            if trend_up:
                if fib_618 <= price <= fib_500:  # Golden pocket
                    score = 92
                elif fib_786 <= price < fib_618:
                    score = 87
                elif fib_500 < price <= fib_382:
                    score = 78
                elif fib_382 < price <= fib_236:
                    score = 68
                elif price > fib_236:
                    overshoot = (price - fib_236) / diff
                    score = max(50 - overshoot * 50, 20)
                else:
                    score = 35
            else:
                if fib_500 <= price <= fib_618:
                    score = 15
                elif price < fib_786:
                    score = 25
                elif price > fib_382:
                    score = 72
                else:
                    score = 45
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_adx_score(df: pd.DataFrame, period: int = 14) -> float:
        """Enhanced ADX with directional filtering"""
        try:
            df['tr'] = np.maximum(
                df['high'] - df['low'],
                np.maximum(
                    abs(df['high'] - df['close'].shift(1)),
                    abs(df['low'] - df['close'].shift(1))
                )
            )
            
            df['up_move'] = df['high'] - df['high'].shift(1)
            df['down_move'] = df['low'].shift(1) - df['low']
            
            df['plus_dm'] = np.where((df['up_move'] > df['down_move']) & (df['up_move'] > 0), 
                                     df['up_move'], 0)
            df['minus_dm'] = np.where((df['down_move'] > df['up_move']) & (df['down_move'] > 0), 
                                      df['down_move'], 0)
            
            atr = df['tr'].ewm(span=period, adjust=False).mean()
            plus_di = 100 * (df['plus_dm'].ewm(span=period, adjust=False).mean() / atr)
            minus_di = 100 * (df['minus_dm'].ewm(span=period, adjust=False).mean() / atr)
            
            dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
            adx = dx.ewm(span=period, adjust=False).mean()
            
            adx_val = adx.iloc[-1]
            plus_di_val = plus_di.iloc[-1]
            minus_di_val = minus_di.iloc[-1]
            
            score = 50.0
            
            # 1. Trend strength (45 points)
            if adx_val > 25:
                strength = min((adx_val - 25) / 50, 1.0)
                score += 45 * strength
            elif adx_val < 20:
                score -= (20 - adx_val) * 1.5
            
            # 2. Directional bias (45 points)
            di_diff = plus_di_val - minus_di_val
            if di_diff > 0:
                score += min(di_diff / 2, 45)
            else:
                score -= min(abs(di_diff) / 2, 45)
            
            # 3. ADX trend (10 points)
            if len(adx) >= 5:
                adx_increasing = adx.iloc[-1] > adx.iloc[-5]
                if adx_increasing:
                    score += 10
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @staticmethod
    def calculate_support_resistance_score(df: pd.DataFrame) -> float:
        """Simple support/resistance proximity score"""
        try:
            price = df['close'].iloc[-1]
            
            # Find recent swing highs and lows
            highs = df['high'].iloc[-50:].nlargest(5).values
            lows = df['low'].iloc[-50:].nsmallest(5).values
            
            score = 50.0
            
            # Check proximity to support/resistance
            resistances = [h for h in highs if h > price]
            supports = [l for l in lows if l < price]
            
            if resistances:
                nearest_resistance = min(resistances)
                dist_to_resistance = ((nearest_resistance - price) / price) * 100
                
                if dist_to_resistance < 1:  # Very close to resistance
                    score -= 20
                elif dist_to_resistance < 2:
                    score -= 10
            
            if supports:
                nearest_support = max(supports)
                dist_to_support = ((price - nearest_support) / price) * 100
                
                if dist_to_support < 1:  # Very close to support
                    score += 20
                elif dist_to_support < 2:
                    score += 10
            
            return np.clip(score, 0, 100)
            
        except Exception:
            return 50.0
    
    @classmethod
    def analyze_timeframe(cls, df: pd.DataFrame, timeframe: Timeframe) -> TimeframeAnalysis:
        """Analyze a single timeframe with all indicators"""
        
        # Calculate all indicator scores
        scores = IndicatorScores(
            macd_score=cls.calculate_macd_score(df),
            stoch_rsi_score=cls.calculate_stoch_rsi_score(df),
            volume_score=cls.calculate_volume_score(df),
            fib_score=cls.calculate_fib_score(df),
            adx_score=cls.calculate_adx_score(df),
            rsi_score=cls.calculate_rsi_score(df),
            bollinger_score=cls.calculate_bollinger_score(df),
            ema_cross_score=cls.calculate_ema_cross_score(df),
            support_resistance_score=cls.calculate_support_resistance_score(df)
        )
        
        # Calculate weighted total
        scores.total = (
            scores.macd_score * cls.INDICATOR_WEIGHTS['macd'] +
            scores.stoch_rsi_score * cls.INDICATOR_WEIGHTS['stoch_rsi'] +
            scores.volume_score * cls.INDICATOR_WEIGHTS['volume'] +
            scores.fib_score * cls.INDICATOR_WEIGHTS['fib'] +
            scores.adx_score * cls.INDICATOR_WEIGHTS['adx'] +
            scores.rsi_score * cls.INDICATOR_WEIGHTS['rsi'] +
            scores.bollinger_score * cls.INDICATOR_WEIGHTS['bollinger'] +
            scores.ema_cross_score * cls.INDICATOR_WEIGHTS['ema_cross'] +
            scores.support_resistance_score * cls.INDICATOR_WEIGHTS['support_resistance']
        )
        
        # Determine signal direction
        if scores.total >= cls.LONG_THRESHOLD:
            direction = "LONG"
        elif scores.total <= (100 - cls.SHORT_THRESHOLD):
            direction = "SHORT"
        else:
            direction = "NEUTRAL"
        
        # Calculate volatility
        volatility = df['close'].pct_change().std() * 100
        
        # Detect market regime
        regime = cls.detect_market_regime(df)
        
        # Apply timeframe weight
        weighted_score = scores.total * timeframe.weight
        
        return TimeframeAnalysis(
            timeframe=timeframe,
            scores=scores,
            weighted_score=weighted_score,
            signal_direction=direction,
            market_regime=regime,
            volatility=volatility
        )
    
    @staticmethod
    def detect_market_regime(df: pd.DataFrame) -> MarketRegime:
        """Detect current market regime"""
        try:
            if len(df) < 50:
                return MarketRegime.SIDEWAYS
            
            # Price trends
            short_trend = (df['close'].iloc[-1] - df['close'].iloc[-10]) / df['close'].iloc[-10]
            medium_trend = (df['close'].iloc[-1] - df['close'].iloc[-30]) / df['close'].iloc[-30]
            
            # Volume
            vol_ratio = df['volume'].iloc[-10:].mean() / df['volume'].iloc[-50:].mean()
            
            # Determine regime
            if short_trend > 0.05 and medium_trend > 0.10 and vol_ratio > 1.2:
                return MarketRegime.BULL_STRONG
            elif short_trend > 0 and medium_trend > 0:
                return MarketRegime.BULL_WEAK
            elif short_trend < -0.05 and medium_trend < -0.10 and vol_ratio > 1.2:
                return MarketRegime.BEAR_STRONG
            elif short_trend < 0 and medium_trend < 0:
                return MarketRegime.BEAR_WEAK
            else:
                return MarketRegime.SIDEWAYS
                
        except Exception:
            return MarketRegime.SIDEWAYS
    
    @staticmethod
    @staticmethod
    def calculate_optimal_entry(df: pd.DataFrame, direction: str, current_price: float, timeframe_analyses: Dict) -> float:
        """
        Calculate optimal entry price based on technical indicators.
        Uses Fibonacci levels, Bollinger Bands, Support/Resistance, and EMAs.
        """
        try:
            # Get key technical levels
            close = df['close'].values
            high = df['high'].values
            low = df['low'].values
            
            # 1. Calculate Bollinger Bands
            sma_20 = pd.Series(close).rolling(20).mean().iloc[-1]
            std_20 = pd.Series(close).rolling(20).std().iloc[-1]
            bb_upper = sma_20 + (2 * std_20)
            bb_lower = sma_20 - (2 * std_20)
            bb_middle = sma_20
            
            # 2. Calculate EMAs
            ema_9 = pd.Series(close).ewm(span=9).mean().iloc[-1]
            ema_21 = pd.Series(close).ewm(span=21).mean().iloc[-1]
            ema_50 = pd.Series(close).ewm(span=50).mean().iloc[-1] if len(close) >= 50 else ema_21
            
            # 3. Find recent swing high/low for Fibonacci
            recent_high = max(high[-20:]) if len(high) >= 20 else high[-1]
            recent_low = min(low[-20:]) if len(low) >= 20 else low[-1]
            fib_range = recent_high - recent_low
            
            # Fibonacci retracement levels
            fib_618 = recent_high - (fib_range * 0.618)  # Golden ratio
            fib_50 = recent_high - (fib_range * 0.500)
            fib_382 = recent_high - (fib_range * 0.382)
            
            # 4. Find support/resistance levels
            # Use recent swing highs/lows as S/R
            swing_highs = []
            swing_lows = []
            
            for i in range(5, len(close) - 5):
                # Swing high
                if all(close[i] >= close[i-j] for j in range(1, 6)) and \
                   all(close[i] >= close[i+j] for j in range(1, 6)):
                    swing_highs.append(close[i])
                # Swing low
                if all(close[i] <= close[i-j] for j in range(1, 6)) and \
                   all(close[i] <= close[i+j] for j in range(1, 6)):
                    swing_lows.append(close[i])
            
            # Get nearest S/R levels
            sr_levels = swing_highs[-3:] + swing_lows[-3:] if (swing_highs or swing_lows) else []
            
            # === CALCULATE OPTIMAL ENTRY ===
            
            entry_candidates = []
            
            if direction == "LONG":
                # For LONG: Look for entry below current price (pullback entry)
                
                # 1. Fibonacci support levels (below current price)
                if fib_618 < current_price:
                    entry_candidates.append(('fib_618', fib_618, 3.0))  # Highest weight
                if fib_50 < current_price:
                    entry_candidates.append(('fib_50', fib_50, 2.0))
                
                # 2. Bollinger middle band (if below current)
                if bb_middle < current_price:
                    entry_candidates.append(('bb_middle', bb_middle, 2.5))
                
                # 3. EMA levels (if below current)
                if ema_21 < current_price:
                    entry_candidates.append(('ema_21', ema_21, 2.0))
                if ema_50 < current_price and abs(ema_50 - current_price) / current_price < 0.05:
                    entry_candidates.append(('ema_50', ema_50, 1.5))
                
                # 4. Support levels (below current)
                for sr in sr_levels:
                    if sr < current_price and abs(sr - current_price) / current_price < 0.05:
                        entry_candidates.append(('support', sr, 2.5))
                
                # 5. If price already near support, use current price
                if bb_lower and current_price <= bb_lower * 1.02:
                    entry_candidates.append(('current_at_support', current_price, 4.0))
                
                # Select best entry (weighted by importance)
                if entry_candidates:
                    # Find entry closest to current price but still below
                    best_entry = max(entry_candidates, key=lambda x: x[2])  # Highest weight
                    optimal_entry = best_entry[1]
                    
                    # Sanity check: entry should be within 5% of current price
                    if abs(optimal_entry - current_price) / current_price > 0.05:
                        optimal_entry = current_price * 0.995  # 0.5% below current
                else:
                    # No clear level, use slight pullback from current
                    optimal_entry = current_price * 0.995  # 0.5% below
            
            else:  # SHORT
                # For SHORT: Look for entry above current price (pullback entry)
                
                # 1. Fibonacci resistance levels (above current price)
                fib_618_short = recent_low + (fib_range * 0.618)
                fib_50_short = recent_low + (fib_range * 0.500)
                
                if fib_618_short > current_price:
                    entry_candidates.append(('fib_618', fib_618_short, 3.0))
                if fib_50_short > current_price:
                    entry_candidates.append(('fib_50', fib_50_short, 2.0))
                
                # 2. Bollinger middle band (if above current)
                if bb_middle > current_price:
                    entry_candidates.append(('bb_middle', bb_middle, 2.5))
                
                # 3. EMA levels (if above current)
                if ema_21 > current_price:
                    entry_candidates.append(('ema_21', ema_21, 2.0))
                if ema_50 > current_price and abs(ema_50 - current_price) / current_price < 0.05:
                    entry_candidates.append(('ema_50', ema_50, 1.5))
                
                # 4. Resistance levels (above current)
                for sr in sr_levels:
                    if sr > current_price and abs(sr - current_price) / current_price < 0.05:
                        entry_candidates.append(('resistance', sr, 2.5))
                
                # 5. If price already near resistance, use current price
                if bb_upper and current_price >= bb_upper * 0.98:
                    entry_candidates.append(('current_at_resistance', current_price, 4.0))
                
                # Select best entry
                if entry_candidates:
                    best_entry = max(entry_candidates, key=lambda x: x[2])
                    optimal_entry = best_entry[1]
                    
                    # Sanity check
                    if abs(optimal_entry - current_price) / current_price > 0.05:
                        optimal_entry = current_price * 1.005  # 0.5% above current
                else:
                    optimal_entry = current_price * 1.005  # 0.5% above
            
            return optimal_entry
            
        except Exception as e:
            # Fallback to current price if calculation fails
            return current_price
    
    @staticmethod
    def calculate_risk_metrics(df: pd.DataFrame, direction: str, score: float) -> RiskMetrics:
        """Calculate risk management parameters"""
        try:
            price = df['close'].iloc[-1]
            
            # ATR for stop loss
            tr = np.maximum(
                df['high'] - df['low'],
                np.maximum(
                    abs(df['high'] - df['close'].shift(1)),
                    abs(df['low'] - df['close'].shift(1))
                )
            )
            atr = tr.rolling(14).mean().iloc[-1]
            
            if direction == "LONG":
                stop_loss = price - (atr * 2.0)
                take_profit_1 = price + (atr * 2.0)  # 1:1
                take_profit_2 = price + (atr * 4.0)  # 1:2
                take_profit_3 = price + (atr * 6.0)  # 1:3
            else:  # SHORT
                stop_loss = price + (atr * 2.0)
                take_profit_1 = price - (atr * 2.0)
                take_profit_2 = price - (atr * 4.0)
                take_profit_3 = price - (atr * 6.0)
            
            risk_reward_ratio = 2.0  # Default 1:2
            
            # Position sizing based on confidence
            if score >= 85:
                position_size_pct = 3.0  # Elite signals
            elif score >= 75:
                position_size_pct = 2.5  # Strong signals
            elif score >= 65:
                position_size_pct = 2.0  # Moderate signals
            else:
                position_size_pct = 1.0  # Weak signals
            
            return RiskMetrics(
                stop_loss=stop_loss,
                take_profit_1=take_profit_1,
                take_profit_2=take_profit_2,
                take_profit_3=take_profit_3,
                risk_reward_ratio=risk_reward_ratio,
                position_size_pct=position_size_pct,
                max_loss_pct=2.0
            )
            
        except Exception:
            return RiskMetrics()
    
    @staticmethod
    def calculate_confidence_metrics(timeframe_analyses: Dict, total_score: float) -> ConfidenceMetrics:
        """Calculate statistical confidence measures"""
        try:
            # Signal strength (normalized score)
            signal_strength = total_score
            
            # Timeframe agreement
            directions = [a.signal_direction for a in timeframe_analyses.values()]
            most_common = max(set(directions), key=directions.count)
            agreement = directions.count(most_common) / len(directions) * 100
            
            # Indicator consensus (how many indicators agree)
            all_scores = []
            for analysis in timeframe_analyses.values():
                scores_dict = {
                    'macd': analysis.scores.macd_score,
                    'stoch_rsi': analysis.scores.stoch_rsi_score,
                    'volume': analysis.scores.volume_score,
                    'fib': analysis.scores.fib_score,
                    'adx': analysis.scores.adx_score,
                    'rsi': analysis.scores.rsi_score,
                    'bollinger': analysis.scores.bollinger_score,
                    'ema_cross': analysis.scores.ema_cross_score,
                    'support_resistance': analysis.scores.support_resistance_score
                }
                all_scores.append(scores_dict)
            
            # Calculate consensus
            bullish_count = 0
            bearish_count = 0
            total_count = 0
            
            for scores_dict in all_scores:
                for score in scores_dict.values():
                    if score > 60:
                        bullish_count += 1
                    elif score < 40:
                        bearish_count += 1
                    total_count += 1
            
            consensus = max(bullish_count, bearish_count) / total_count * 100
            
            # Volatility adjustment
            avg_volatility = np.mean([a.volatility for a in timeframe_analyses.values()])
            vol_adjusted = signal_strength * (1 - min(avg_volatility / 10, 0.3))
            
            return ConfidenceMetrics(
                signal_strength=signal_strength,
                timeframe_agreement=agreement,
                indicator_consensus=consensus,
                historical_win_rate=0.0,  # Would need backtesting data
                volatility_adjusted_confidence=vol_adjusted
            )
            
        except Exception:
            return ConfidenceMetrics(signal_strength=total_score)
    
    @staticmethod
    def calculate_btc_correlation(asset_prices: np.ndarray, btc_prices: np.ndarray) -> float:
        """Calculate correlation coefficient"""
        try:
            if len(asset_prices) != len(btc_prices) or len(asset_prices) < 2:
                return 0.0
            correlation = np.corrcoef(asset_prices, btc_prices)[0, 1]
            return correlation if not np.isnan(correlation) else 0.0
        except:
            return 0.0
    
    @staticmethod
    @staticmethod
    def calculate_btc_divergence_score(asset_df: pd.DataFrame, btc_df: pd.DataFrame, signal_direction: str = "LONG") -> float:
        """
        TRUE relative divergence - direction-aware scoring.
        Divergence means the token is moving differently than BTC in a way that supports the signal.
        
        For LONG: Token performing better (up more or down less than BTC)
        For SHORT: Token performing worse (down more or up less than BTC)
        
        Args:
            asset_df: Token price data
            btc_df: BTC price data
            signal_direction: "LONG" or "SHORT"
        
        Returns:
            Score 0-100 where 50 = neutral (moving with BTC), higher = good divergence
        """
        try:
            # Calculate percentage changes over multiple timeframes
            asset_1d = (asset_df['close'].iloc[-1] - asset_df['close'].iloc[-24]) / asset_df['close'].iloc[-24] if len(asset_df) >= 24 else 0
            btc_1d = (btc_df['close'].iloc[-1] - btc_df['close'].iloc[-24]) / btc_df['close'].iloc[-24] if len(btc_df) >= 24 else 0
            
            asset_3d = (asset_df['close'].iloc[-1] - asset_df['close'].iloc[-72]) / asset_df['close'].iloc[-72] if len(asset_df) >= 72 else 0
            btc_3d = (btc_df['close'].iloc[-1] - btc_df['close'].iloc[-72]) / btc_df['close'].iloc[-72] if len(btc_df) >= 72 else 0
            
            asset_7d = (asset_df['close'].iloc[-1] - asset_df['close'].iloc[-168]) / asset_df['close'].iloc[-168] if len(asset_df) >= 168 else 0
            btc_7d = (btc_df['close'].iloc[-1] - btc_df['close'].iloc[-168]) / btc_df['close'].iloc[-168] if len(btc_df) >= 168 else 0
            
            score = 50.0  # Start neutral
            
            if signal_direction == "LONG":
                # For LONG signals, we want the token to outperform BTC
                
                # 1-day relative performance (40 points)
                diff_1d = asset_1d - btc_1d
                if diff_1d > 0.05:  # 5% better than BTC
                    score += 40
                elif diff_1d > 0.03:  # 3% better
                    score += 30
                elif diff_1d > 0.01:  # 1% better
                    score += 20
                elif diff_1d > -0.01:  # About the same
                    score += 5
                elif diff_1d > -0.03:  # 3% worse
                    score -= 10
                else:  # >3% worse than BTC
                    score -= 25
                
                # 3-day relative performance (30 points)
                diff_3d = asset_3d - btc_3d
                if diff_3d > 0.08:
                    score += 30
                elif diff_3d > 0.04:
                    score += 20
                elif diff_3d > 0:
                    score += 10
                elif diff_3d > -0.04:
                    score -= 5
                else:
                    score -= 15
                
                # 7-day relative performance (20 points)
                diff_7d = asset_7d - btc_7d
                if diff_7d > 0.10:
                    score += 20
                elif diff_7d > 0.05:
                    score += 12
                elif diff_7d > 0:
                    score += 5
                else:
                    score -= 5
            
            else:  # SHORT
                # For SHORT signals, we want the token to underperform BTC
                
                # 1-day relative performance (40 points)
                diff_1d = asset_1d - btc_1d
                if diff_1d < -0.05:  # 5% worse than BTC (good for shorts!)
                    score += 40
                elif diff_1d < -0.03:  # 3% worse
                    score += 30
                elif diff_1d < -0.01:  # 1% worse
                    score += 20
                elif diff_1d < 0.01:  # About the same
                    score += 5
                elif diff_1d < 0.03:  # 3% better (bad for shorts)
                    score -= 10
                else:  # >3% better than BTC (very bad for shorts)
                    score -= 25
                
                # 3-day relative performance (30 points)
                diff_3d = asset_3d - btc_3d
                if diff_3d < -0.08:
                    score += 30
                elif diff_3d < -0.04:
                    score += 20
                elif diff_3d < 0:
                    score += 10
                elif diff_3d < 0.04:
                    score -= 5
                else:
                    score -= 15
                
                # 7-day relative performance (20 points)
                diff_7d = asset_7d - btc_7d
                if diff_7d < -0.10:
                    score += 20
                elif diff_7d < -0.05:
                    score += 12
                elif diff_7d < 0:
                    score += 5
                else:
                    score -= 5
            
            # Volume confirmation (10 points) - applies to both directions
            if len(asset_df) >= 50:
                recent_vol = asset_df['volume'].iloc[-10:].mean()
                avg_vol = asset_df['volume'].iloc[-50:].mean()
                vol_ratio = recent_vol / (avg_vol + 1e-10)
                
                if vol_ratio > 1.5:
                    score += 10  # Strong volume confirms divergence
                elif vol_ratio < 0.7:
                    score -= 5  # Weak volume questions signal
            
            return float(np.clip(score, 25, 85))  # Realistic range 25-85
            
        except:
            return 50.0  # Neutral on error


class TokenScreener:
    """
    Enhanced screening engine with performance optimization
    """
    
    def __init__(self, exchange_instance):
        self.exchange = exchange_instance
        self.engine = MTFScoringEngine()
        self.quant_scorer = QuantitativeScorer()  # Add quantitative validation
        self.btc_data_cache = {}
    
    def fetch_multi_timeframe_data(self, symbol: str) -> Dict[Timeframe, pd.DataFrame]:
        """Optimized data fetching with error handling"""
        data = {}
        
        for tf in Timeframe:
            try:
                # Dynamic limit based on timeframe
                if tf in [Timeframe.M1, Timeframe.M5]:
                    limit = 200
                elif tf in [Timeframe.M15, Timeframe.H1]:
                    limit = 150
                else:
                    limit = 100
                
                ohlcv = self.exchange.fetch_ohlcv(symbol, tf.interval, limit=limit)
                
                if ohlcv and len(ohlcv) > 50:
                    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    data[tf] = df
                    
            except Exception:
                continue
        
        return data
    
    def fetch_btc_data(self, timeframe: Timeframe) -> Optional[pd.DataFrame]:
        """Cached BTC data fetching"""
        cache_key = f"BTC_{timeframe.interval}"
        
        cached = self.engine.cache.get(cache_key)
        if cached is not None:
            return cached
        
        try:
            btc_symbol = 'BTC/USDT'
            ohlcv = self.exchange.fetch_ohlcv(btc_symbol, timeframe.interval, limit=100)
            
            if ohlcv:
                df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                self.engine.cache.set(cache_key, df)
                return df
        except:
            pass
        
        return None
    
    def analyze_token(self, symbol: str) -> Optional[TokenStrengthReport]:
        """Enhanced analysis with smart timeframe analysis"""
        try:
            # Fetch multi-timeframe data
            mtf_data = self.fetch_multi_timeframe_data(symbol)
            
            if len(mtf_data) < 3:
                return None
            
            # Analyze each timeframe
            timeframe_analyses = {}
            
            for tf, df in mtf_data.items():
                analysis = self.engine.analyze_timeframe(df, tf)
                timeframe_analyses[tf.interval] = analysis
            
            # === SMART TIMEFRAME ANALYSIS ===
            
            # 1. Classify volatility
            vol_level, vol_value = classify_volatility(
                mtf_data[Timeframe.H1] if Timeframe.H1 in mtf_data else list(mtf_data.values())[0]
            )
            
            # 2. Detect trade type
            trade_type_info = TradeTypeClassifier.detect_trade_type(timeframe_analyses)
            
            # 3. Calculate dynamic weights (replaces fixed weights!)
            dynamic_weights = DynamicWeightCalculator.calculate_dynamic_weights(
                timeframe_analyses,
                trade_type_info.trade_type,
                vol_value
            )
            
            # 4. Calculate weighted score using DYNAMIC weights
            total_weighted_score = sum(
                timeframe_analyses[tf].scores.total * dynamic_weights.get(tf, 0)
                for tf in timeframe_analyses
            )
            
            # 5. Analyze confluence
            confluence = ConfluenceAnalyzer.analyze_confluence(timeframe_analyses)
            
            # 6. Detect reversals (on primary timeframe)
            reversal = None
            primary_tf = trade_type_info.primary_timeframes[0] if trade_type_info.primary_timeframes else '1h'
            
            # Convert primary_tf string to Timeframe enum
            tf_map = {'1m': Timeframe.M1, '5m': Timeframe.M5, '15m': Timeframe.M15,
                     '1h': Timeframe.H1, '4h': Timeframe.H4, '1d': Timeframe.D1}
            
            if primary_tf in tf_map and tf_map[primary_tf] in mtf_data:
                reversal = ReversalDetector.calculate_composite_reversal(
                    mtf_data[tf_map[primary_tf]],
                    {'rsi': timeframe_analyses.get(primary_tf, type('obj', (object,), {'scores': type('obj', (object,), {'rsi_score': 50.0})()})).scores.rsi_score}
                )
            
            # === END SMART ANALYSIS ===
            
            # Determine dominant direction (existing logic)
            long_count = sum(1 for a in timeframe_analyses.values() if a.signal_direction == "LONG")
            short_count = sum(1 for a in timeframe_analyses.values() if a.signal_direction == "SHORT")
            
            if long_count > short_count:
                overall_direction = "LONG"
            elif short_count > long_count:
                overall_direction = "SHORT"
            else:
                overall_direction = "NEUTRAL"
            
            # Find dominant timeframes (based on dynamic weights now!)
            dominant_tfs = sorted(
                [(tf, dynamic_weights.get(tf, 0)) for tf in timeframe_analyses],
                key=lambda x: x[1],
                reverse=True
            )[:3]
            dominant_tf_names = [tf for tf, _ in dominant_tfs]
            
            # BTC analysis (existing)
            btc_correlation = 0.0
            btc_divergence = 50.0
            
            if Timeframe.H1 in mtf_data:
                btc_h1 = self.fetch_btc_data(Timeframe.H1)
                if btc_h1 is not None:
                    asset_h1 = mtf_data[Timeframe.H1]
                    btc_correlation = self.engine.calculate_btc_correlation(
                        asset_h1['close'].values[-50:],
                        btc_h1['close'].values[-50:]
                    )
                    btc_divergence = self.engine.calculate_btc_divergence_score(
                        asset_h1, btc_h1, overall_direction
                    )
            
            # Quality checks (existing)
            quality_multiplier = 1.0
            
            if '4h' in timeframe_analyses:
                scores_4h = timeframe_analyses['4h'].scores
                
                if overall_direction == "LONG":
                    if scores_4h.rsi_score < 40 and scores_4h.macd_score < 50:
                        quality_multiplier *= 0.85
                    if scores_4h.rsi_score < 30:
                        quality_multiplier *= 0.90
                    if '1h' in timeframe_analyses:
                        scores_1h = timeframe_analyses['1h'].scores
                        if scores_1h.rsi_score < 25:
                            quality_multiplier *= 0.92
                
                elif overall_direction == "SHORT":
                    if scores_4h.rsi_score > 60 and scores_4h.macd_score > 50:
                        quality_multiplier *= 0.85
                    if scores_4h.rsi_score > 70:
                        quality_multiplier *= 0.90
                    if '1h' in timeframe_analyses:
                        scores_1h = timeframe_analyses['1h'].scores
                        if scores_1h.rsi_score > 75:
                            quality_multiplier *= 0.92
            
            if overall_direction == "LONG":
                if '4h' in timeframe_analyses:
                    s = timeframe_analyses['4h'].scores
                    if s.macd_score < 25 and s.rsi_score < 25:
                        quality_multiplier *= 0.92
            
            # BTC divergence multiplier (existing)
            if btc_divergence > 65:
                divergence_multiplier = 1.0 + ((btc_divergence - 50) / 700)
            elif btc_divergence > 55:
                divergence_multiplier = 1.0 + ((btc_divergence - 50) / 1000)
            elif btc_divergence < 35:
                divergence_multiplier = 1.0 - ((50 - btc_divergence) / 500)
            elif btc_divergence < 45:
                divergence_multiplier = 1.0 - ((50 - btc_divergence) / 1000)
            else:
                divergence_multiplier = 1.0
            
            # Calculate final score
            final_score = total_weighted_score * quality_multiplier * divergence_multiplier
            final_score = min(final_score, 100.0)
            
            # Calculate confidence metrics
            confidence = self.engine.calculate_confidence_metrics(timeframe_analyses, final_score)
            
            # Determine confidence level (existing logic)
            if final_score >= MTFScoringEngine.ELITE_CONFIDENCE:
                if confidence.indicator_consensus >= 60:
                    confidence_level = "ELITE"
                else:
                    confidence_level = "STRONG"
            elif final_score >= MTFScoringEngine.STRONG_CONFIDENCE:
                if confidence.indicator_consensus >= 50:
                    confidence_level = "STRONG"
                else:
                    confidence_level = "MODERATE"
            elif final_score >= 60:
                confidence_level = "MODERATE"
            else:
                confidence_level = "WEAK"
            
            # Get current metrics
            latest_df = list(mtf_data.values())[0]
            price = latest_df['close'].iloc[-1]
            
            # Calculate ATR
            tr = np.maximum(
                latest_df['high'] - latest_df['low'],
                np.maximum(
                    abs(latest_df['high'] - latest_df['close'].shift(1)),
                    abs(latest_df['low'] - latest_df['close'].shift(1))
                )
            )
            atr = tr.rolling(14).mean().iloc[-1]
            
            volume_24h = latest_df['volume'].iloc[-24:].sum() if len(latest_df) >= 24 else latest_df['volume'].sum()
            price_change = ((price - latest_df['close'].iloc[-24]) / latest_df['close'].iloc[-24] * 100) if len(latest_df) >= 24 else 0
            
            # Calculate risk metrics
            risk_metrics = self.engine.calculate_risk_metrics(latest_df, overall_direction, final_score)
            
            # Calculate optimal entry price based on technical indicators
            optimal_entry = self.engine.calculate_optimal_entry(
                latest_df, 
                overall_direction, 
                price, 
                timeframe_analyses
            )
            
            # Detect market regime
            market_regime = self.engine.detect_market_regime(latest_df)
            
            # Quant validation (existing)
            quant_factors = None
            combined_score = None
            
            try:
                if Timeframe.H1 in mtf_data and len(mtf_data[Timeframe.H1]) >= 100:
                    quant_factors = self.quant_scorer.analyze(
                        mtf_data[Timeframe.H1], 
                        overall_direction
                    )
                    combined_score = round(
                        final_score * 0.70 + quant_factors.composite * 0.30,
                        2
                    )
            except:
                combined_score = final_score
            
            # Return enhanced report with smart analysis
            return TokenStrengthReport(
                symbol=symbol,
                total_score=final_score,
                direction=overall_direction,
                confidence=confidence,
                timeframe_breakdown=timeframe_analyses,
                btc_correlation=btc_correlation,
                btc_divergence_score=btc_divergence,
                dominant_timeframes=dominant_tf_names,
                confidence_level=confidence_level,
                market_regime=market_regime,
                risk_metrics=risk_metrics,
                price=price,
                volume_24h=volume_24h,
                price_change_24h=price_change,
                atr=atr,
                quant_factors=quant_factors,
                combined_score=combined_score,
                # Smart timeframe analysis fields
                trade_type=trade_type_info.trade_type,
                trade_type_confidence=trade_type_info.confidence,
                recommended_duration=trade_type_info.recommended_duration,
                confluence_pattern=confluence.pattern,
                confluence_quality=confluence.quality_score,
                dynamic_weights=dynamic_weights,
                reversal_signals=reversal,
                volatility_level=vol_level,
                optimal_entry=optimal_entry
            )
            
        except Exception as e:
            print(f"Error analyzing {symbol}: {e}")
            return None
    
    def screen_tokens(self, symbols: List[str], min_score: float = 60.0) -> List[TokenStrengthReport]:
        """Screen with enhanced filtering"""
        results = []
        
        for symbol in symbols:
            try:
                report = self.analyze_token(symbol)
                if report and report.total_score >= min_score:
                    results.append(report)
            except:
                continue
        
        # Sort by score descending
        results.sort(key=lambda x: x.total_score, reverse=True)
        
        return results
