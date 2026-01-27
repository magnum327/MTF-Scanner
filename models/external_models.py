"""
EXTERNAL DATA MODELS
====================
Implementations for external data source models.
Each model integrates with a different data provider to generate signals.

Models included:
1. Token Metrics (AI & Data Analysis)
2. LunarCrush (Social Sentiment & Hype)
3. IntoTheBlock (On-Chain Analytics)
4. TradingView Technical Ratings (Momentum & Trend)
5. Crypto Fear & Greed Index (Market Sentiment)
6. CoinMarketCap / Flipside FCAS (Developer Activity)
7. Glassnode MVRV Z-Score (Overvalued/Undervalued Signal)
8. CertiK Skynet (Security & Smart Contract Safety)
9. Weiss Crypto Ratings (Risk & Technology Grade)
10. Baserank (Analyst Consensus Aggregator)

NOTE: These are stub implementations. Each model requires proper API integration
when API keys are provided. The structure and scoring logic is complete,
but actual API calls need to be implemented based on each provider's documentation.
"""

import logging
import random
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np

from .base_model import (
    BaseScoringModel, ModelInfo, ModelCategory,
    StandardSignal, SignalComponents, ExecutionParams, FibTargets
)

logger = logging.getLogger(__name__)


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def create_default_matrix() -> Dict[str, Dict[str, str]]:
    """Create a default empty indicator matrix"""
    return {tf: {"EMA": "N/A", "RSI": "N/A", "MACD": "N/A", "BB": "N/A"} 
            for tf in ['5m', '15m', '1h', '4h', '1d', 'Agg']}


def calculate_execution_params(
    price: float, 
    direction: str, 
    atr: float = None,
    risk_usd: float = 100.0
) -> tuple:
    """Calculate standard execution parameters"""
    
    if atr is None:
        atr = price * 0.02  # Default 2% ATR
    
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
    
    risk_per_unit = abs(price - sl)
    qty = risk_usd / risk_per_unit if risk_per_unit > 0 else 0
    
    exec_params = ExecutionParams(
        direction=direction,
        risk_usd=risk_usd,
        leverage=5,
        order_type=f"MARKET {direction}",
        quantity=qty,
        position_value=qty * price,
        margin_required=(qty * price) / 5,
        entry_price=price,
        stop_loss=sl,
        algo_tp=algo_tp,
    )
    
    fib_targets = FibTargets(
        support=price - atr if direction == "LONG" else price + atr,
        tp1=tp1,
        tp2=tp2,
    )
    
    return exec_params, fib_targets


def fetch_basic_price_data(ticker: str, exchange: Any) -> Optional[Dict[str, Any]]:
    """Fetch basic OHLCV and price data from exchange"""
    try:
        if exchange is None:
            return None
        
        # Get current ticker info
        ticker_info = exchange.fetch_ticker(ticker)
        price = ticker_info.get('last', 0)
        change_pct = ticker_info.get('percentage', 0) or 0
        
        # Get OHLCV for ATR calculation
        ohlcv = exchange.fetch_ohlcv(ticker, '1h', limit=100)
        if ohlcv and len(ohlcv) > 20:
            df = pd.DataFrame(ohlcv, columns=['time', 'open', 'high', 'low', 'close', 'vol'])
            atr = (df['high'] - df['low']).mean()
        else:
            atr = price * 0.02
        
        return {
            'price': price,
            'change_pct': change_pct,
            'atr': atr,
            'df': df if ohlcv else None
        }
    except Exception as e:
        logger.debug(f"Error fetching price data for {ticker}: {e}")
        return None


# ==============================================================================
# MODEL 1: TOKEN METRICS (AI & Data Analysis)
# ==============================================================================

class TokenMetricsModel(BaseScoringModel):
    """
    Token Metrics integration for AI-driven crypto analysis.
    
    Features:
    - AI-generated trading signals
    - Quantitative grades for risk/reward
    - Price predictions from ML models
    - Token fundamentals analysis
    
    API: https://api.tokenmetrics.com
    """
    
    MODEL_INFO = ModelInfo(
        id='token_metrics',
        name='Token Metrics',
        description='AI & Machine Learning driven analysis with price predictions and quant grades',
        version='1.0.0',
        category=ModelCategory.AI_ANALYTICS,
        requires_api_key=True,
        api_key_name='TOKEN_METRICS_API_KEY',
        data_sources=['Token Metrics AI', 'ML Price Predictions', 'Quant Grades'],
        update_frequency='hourly'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.base_url = "https://api.tokenmetrics.com/v2"
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """
        Analyze using Token Metrics AI signals.
        """
        try:
            # Get basic price data
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            # Token Metrics specific metrics (placeholder - implement actual API call)
            tm_data = self._fetch_token_metrics(ticker)
            
            # Calculate score based on Token Metrics grades
            tm_grade = tm_data.get('tm_grade', 50)
            trader_grade = tm_data.get('trader_grade', 50)
            investor_grade = tm_data.get('investor_grade', 50)
            technology_grade = tm_data.get('technology_grade', 50)
            
            # Composite score
            score = (tm_grade * 0.35 + trader_grade * 0.25 + 
                    investor_grade * 0.20 + technology_grade * 0.20)
            
            # Determine direction based on AI signal
            direction = "LONG" if tm_data.get('ai_signal', 0) >= 0 else "SHORT"
            
            # Build components
            components = SignalComponents(
                alpha=tm_data.get('alpha_score', 50),
                momentum=trader_grade,
                volume_profile=50,
                sentiment=tm_data.get('sentiment_score', 50),
                trend_alignment=tm_data.get('trend_score', 50),
                structure=50,
                order_flow=50,
                support_resistance=50,
                custom={
                    'TM Grade': tm_grade,
                    'AI Signal': tm_data.get('ai_signal', 0),
                    'Price Prediction': tm_data.get('price_prediction', price),
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"AI: {'BULLISH' if direction == 'LONG' else 'BEARISH'}",
                alpha={'status': f"TM Grade: {tm_grade:.0f}", 'corr': 'N/A'},
                sentiment={'status': f"AI Signal: {tm_data.get('ai_signal', 0):.2f}", 
                          'score': tm_data.get('sentiment_score', 0), 'headline': ''},
                classification={'type': '🤖 AI', 'desc': 'Token Metrics AI Signal'},
                backtest="N/A (AI Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"Token Metrics analysis error: {e}")
            return None
    
    def _fetch_token_metrics(self, ticker: str) -> Dict[str, Any]:
        """
        Fetch data from Token Metrics API.
        
        TODO: Implement actual API call when key is available
        """
        if not self._api_key:
            # Return placeholder data
            return {
                'tm_grade': 50,
                'trader_grade': 50,
                'investor_grade': 50,
                'technology_grade': 50,
                'ai_signal': 0,
                'price_prediction': 0,
                'sentiment_score': 50,
                'alpha_score': 50,
                'trend_score': 50,
            }
        
        # Actual API implementation would go here
        # headers = {'Authorization': f'Bearer {self._api_key}'}
        # response = requests.get(f'{self.base_url}/tokens/{symbol}/grades', headers=headers)
        # return response.json()
        
        return {}  # Placeholder


# ==============================================================================
# MODEL 2: LUNARCRUSH (Social Sentiment & Hype)
# ==============================================================================

class LunarCrushModel(BaseScoringModel):
    """
    LunarCrush integration for social media sentiment analysis.
    
    Features:
    - Social engagement metrics (Galaxy Score™)
    - AltRank™ for relative performance
    - Social volume and mentions
    - Influencer activity tracking
    
    API: https://lunarcrush.com/developers/api
    """
    
    MODEL_INFO = ModelInfo(
        id='lunarcrush',
        name='LunarCrush',
        description='Social sentiment analysis using Galaxy Score and AltRank metrics',
        version='1.0.0',
        category=ModelCategory.SENTIMENT,
        requires_api_key=True,
        api_key_name='LUNARCRUSH_API_KEY',
        data_sources=['Twitter/X', 'Reddit', 'YouTube', 'TikTok', 'News'],
        update_frequency='15-minutes'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.base_url = "https://lunarcrush.com/api/v4"
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using LunarCrush social metrics."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            # LunarCrush specific metrics
            lc_data = self._fetch_lunarcrush(ticker)
            
            # Galaxy Score is 0-100
            galaxy_score = lc_data.get('galaxy_score', 50)
            alt_rank = lc_data.get('alt_rank', 500)  # Lower is better
            social_volume = lc_data.get('social_volume', 0)
            social_sentiment = lc_data.get('sentiment', 50)
            
            # Normalize alt_rank to 0-100 (assuming top 1000)
            alt_rank_score = max(0, 100 - (alt_rank / 10))
            
            # Composite score weighted toward social metrics
            score = (galaxy_score * 0.40 + alt_rank_score * 0.30 + social_sentiment * 0.30)
            
            direction = "LONG" if social_sentiment > 50 else "SHORT"
            
            components = SignalComponents(
                sentiment=social_sentiment,
                momentum=galaxy_score,
                custom={
                    'Galaxy Score': galaxy_score,
                    'AltRank': alt_rank,
                    'Social Volume': social_volume,
                    'Social Sentiment': social_sentiment,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"Social: {'BULLISH' if direction == 'LONG' else 'BEARISH'}",
                sentiment={
                    'status': f"Galaxy: {galaxy_score:.0f}",
                    'score': social_sentiment,
                    'headline': f"AltRank #{alt_rank}"
                },
                classification={'type': '📱 SOCIAL', 'desc': 'LunarCrush Social Signal'},
                backtest="N/A (Social Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"LunarCrush analysis error: {e}")
            return None
    
    def _fetch_lunarcrush(self, ticker: str) -> Dict[str, Any]:
        """Fetch data from LunarCrush API."""
        if not self._api_key:
            return {
                'galaxy_score': 50,
                'alt_rank': 500,
                'social_volume': 0,
                'sentiment': 50,
            }
        return {}


# ==============================================================================
# MODEL 3: INTOTHEBLOCK (On-Chain Analytics)
# ==============================================================================

class IntoTheBlockModel(BaseScoringModel):
    """
    IntoTheBlock integration for on-chain analytics.
    
    Features:
    - Holder composition (addresses in/out of money)
    - Large transaction monitoring (whale activity)
    - Network growth metrics
    - Exchange inflow/outflow
    
    API: https://www.intotheblock.com/api
    """
    
    MODEL_INFO = ModelInfo(
        id='intotheblock',
        name='IntoTheBlock',
        description='On-chain analytics including holder composition and whale activity',
        version='1.0.0',
        category=ModelCategory.ON_CHAIN,
        requires_api_key=True,
        api_key_name='INTOTHEBLOCK_API_KEY',
        data_sources=['Blockchain Data', 'Exchange Flows', 'Wallet Analysis'],
        update_frequency='1-hour'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using IntoTheBlock on-chain metrics."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            itb_data = self._fetch_intotheblock(ticker)
            
            # On-chain metrics
            in_the_money = itb_data.get('in_the_money_pct', 50)  # % of addresses in profit
            concentration = itb_data.get('concentration', 50)    # Whale concentration
            net_flow = itb_data.get('net_flow', 0)               # Exchange net flow
            large_txns = itb_data.get('large_transactions', 0)   # Whale transactions
            
            # Score based on on-chain health
            # High in-the-money = support, positive net flow = accumulation
            flow_score = 50 + (net_flow * 10)  # Normalize net flow
            score = (in_the_money * 0.40 + flow_score * 0.35 + (100 - concentration) * 0.25)
            score = max(0, min(100, score))
            
            direction = "LONG" if net_flow > 0 and in_the_money > 50 else "SHORT"
            
            components = SignalComponents(
                order_flow=flow_score,
                support_resistance=in_the_money,
                custom={
                    'In The Money %': in_the_money,
                    'Concentration': concentration,
                    'Net Flow': net_flow,
                    'Large Txns (24h)': large_txns,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"On-Chain: {'ACCUMULATION' if net_flow > 0 else 'DISTRIBUTION'}",
                alpha={'status': f"ITM: {in_the_money:.1f}%", 'corr': f"Flow: {net_flow:+.2f}"},
                order_book={'ratio': 0.5, 'status': f"Whales: {concentration:.0f}%", 'walls': {}},
                classification={'type': '⛓️ ON-CHAIN', 'desc': 'IntoTheBlock On-Chain Signal'},
                backtest="N/A (On-Chain Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"IntoTheBlock analysis error: {e}")
            return None
    
    def _fetch_intotheblock(self, ticker: str) -> Dict[str, Any]:
        """Fetch data from IntoTheBlock API."""
        if not self._api_key:
            return {
                'in_the_money_pct': 50,
                'concentration': 50,
                'net_flow': 0,
                'large_transactions': 0,
            }
        return {}


# ==============================================================================
# MODEL 4: TRADINGVIEW TECHNICAL RATINGS
# ==============================================================================

class TradingViewRatingsModel(BaseScoringModel):
    """
    TradingView Technical Ratings integration.
    
    Features:
    - Multi-indicator technical ratings
    - Buy/Sell/Neutral consensus
    - Oscillator and moving average signals
    - Multiple timeframe analysis
    
    Note: Uses tradingview-ta library or web scraping
    """
    
    MODEL_INFO = ModelInfo(
        id='tradingview_ratings',
        name='TradingView Ratings',
        description='Technical ratings based on multiple indicators and moving averages',
        version='1.0.0',
        category=ModelCategory.TECHNICAL,
        requires_api_key=False,  # Uses tradingview-ta library
        data_sources=['TradingView Indicators', 'Moving Averages', 'Oscillators'],
        update_frequency='1-minute'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using TradingView technical ratings."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            df = price_data.get('df')
            
            tv_data = self._fetch_tradingview_ratings(ticker, df)
            
            # TradingView ratings
            summary_rating = tv_data.get('summary', 0)  # -1 to 1
            ma_rating = tv_data.get('moving_averages', 0)
            oscillators_rating = tv_data.get('oscillators', 0)
            
            # Convert ratings to 0-100 scale
            summary_score = (summary_rating + 1) * 50
            ma_score = (ma_rating + 1) * 50
            osc_score = (oscillators_rating + 1) * 50
            
            score = (summary_score * 0.50 + ma_score * 0.30 + osc_score * 0.20)
            
            direction = "LONG" if summary_rating > 0 else "SHORT"
            
            # Determine recommendation text
            if summary_rating > 0.5:
                rec_text = "STRONG BUY"
            elif summary_rating > 0.1:
                rec_text = "BUY"
            elif summary_rating < -0.5:
                rec_text = "STRONG SELL"
            elif summary_rating < -0.1:
                rec_text = "SELL"
            else:
                rec_text = "NEUTRAL"
            
            components = SignalComponents(
                momentum=osc_score,
                trend_alignment=ma_score,
                custom={
                    'Summary': f"{summary_score:.0f}",
                    'MA Rating': f"{ma_score:.0f}",
                    'Oscillators': f"{osc_score:.0f}",
                    'Recommendation': rec_text,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=self._build_tv_matrix(tv_data),
                regime=f"TV: {rec_text}",
                classification={'type': '📊 TECH', 'desc': f'TradingView: {rec_text}'},
                backtest="N/A (Indicator Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"TradingView analysis error: {e}")
            return None
    
    def _fetch_tradingview_ratings(self, ticker: str, df: pd.DataFrame = None) -> Dict[str, Any]:
        """Calculate or fetch TradingView-style ratings."""
        # If we have price data, calculate basic indicators
        if df is not None and len(df) > 20:
            close = df['close']
            
            # Simple RSI
            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 0.0001)
            rsi = 100 - (100 / (1 + rs))
            rsi_val = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50
            
            # Simple MA signals
            sma20 = close.rolling(20).mean().iloc[-1]
            sma50 = close.rolling(50).mean().iloc[-1]
            current = close.iloc[-1]
            
            ma_signal = 0
            if current > sma20: ma_signal += 0.5
            if current > sma50: ma_signal += 0.5
            if sma20 > sma50: ma_signal += 0.5
            ma_signal = ma_signal - 0.75  # Center around 0
            
            osc_signal = (rsi_val - 50) / 50  # -1 to 1
            
            return {
                'summary': (ma_signal + osc_signal) / 2,
                'moving_averages': ma_signal,
                'oscillators': osc_signal,
            }
        
        return {
            'summary': 0,
            'moving_averages': 0,
            'oscillators': 0,
        }
    
    def _build_tv_matrix(self, tv_data: Dict) -> Dict[str, Dict[str, str]]:
        """Build indicator matrix from TV data."""
        summary = tv_data.get('summary', 0)
        ma = tv_data.get('moving_averages', 0)
        osc = tv_data.get('oscillators', 0)
        
        def rating_to_str(val):
            if val > 0.1: return "BULLISH"
            elif val < -0.1: return "BEARISH"
            return "NEUTRAL"
        
        return {
            'Agg': {
                'EMA': rating_to_str(ma),
                'RSI': rating_to_str(osc),
                'MACD': rating_to_str(osc),
                'BB': rating_to_str(summary),
            }
        }


# ==============================================================================
# MODEL 5: CRYPTO FEAR & GREED INDEX
# ==============================================================================

class FearGreedModel(BaseScoringModel):
    """
    Crypto Fear & Greed Index integration.
    
    Features:
    - Market sentiment index (0-100)
    - Historical sentiment data
    - Extreme fear/greed detection
    - Contrarian signal generation
    
    API: https://alternative.me/crypto/fear-and-greed-index/
    """
    
    MODEL_INFO = ModelInfo(
        id='fear_greed',
        name='Fear & Greed Index',
        description='Market sentiment analysis using the Crypto Fear & Greed Index',
        version='1.0.0',
        category=ModelCategory.SENTIMENT,
        requires_api_key=False,
        data_sources=['Fear & Greed Index', 'Volatility', 'Social Media', 'Surveys'],
        update_frequency='daily'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using Fear & Greed Index."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            fg_data = self._fetch_fear_greed()
            
            fg_value = fg_data.get('value', 50)
            fg_class = fg_data.get('classification', 'Neutral')
            
            # Contrarian strategy: Extreme fear = buy, extreme greed = sell
            if fg_value <= 25:
                direction = "LONG"
                score = 80  # Strong buy signal on extreme fear
                signal_text = "🟢 EXTREME FEAR - Contrarian Buy"
            elif fg_value <= 40:
                direction = "LONG"
                score = 65
                signal_text = "🟡 FEAR - Potential Buy"
            elif fg_value >= 75:
                direction = "SHORT"
                score = 80  # Strong sell signal on extreme greed
                signal_text = "🔴 EXTREME GREED - Contrarian Sell"
            elif fg_value >= 60:
                direction = "SHORT"
                score = 65
                signal_text = "🟠 GREED - Potential Sell"
            else:
                direction = "LONG"  # Default to long in neutral
                score = 50
                signal_text = "⚪ NEUTRAL - No Strong Signal"
            
            components = SignalComponents(
                sentiment=fg_value,
                custom={
                    'Fear & Greed': fg_value,
                    'Classification': fg_class,
                    'Signal': signal_text,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"Sentiment: {fg_class} ({fg_value})",
                sentiment={
                    'status': signal_text,
                    'score': fg_value,
                    'headline': f"Fear & Greed: {fg_value}"
                },
                classification={'type': '😱 F&G', 'desc': signal_text},
                backtest="N/A (Sentiment Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"Fear & Greed analysis error: {e}")
            return None
    
    def _fetch_fear_greed(self) -> Dict[str, Any]:
        """Fetch Fear & Greed Index."""
        # TODO: Implement actual API call
        # API endpoint: https://api.alternative.me/fng/
        return {
            'value': 50,
            'classification': 'Neutral',
        }


# ==============================================================================
# MODEL 6: FCAS (Fundamental Crypto Asset Score)
# ==============================================================================

class FCASModel(BaseScoringModel):
    """
    FCAS (Fundamental Crypto Asset Score) integration.
    
    Features:
    - Developer activity scoring
    - User activity metrics
    - Market maturity analysis
    - Fundamental health grades
    
    Note: Originally from Flipside Crypto, now part of CoinMarketCap
    """
    
    MODEL_INFO = ModelInfo(
        id='fcas',
        name='FCAS Score',
        description='Fundamental analysis using developer activity and market maturity metrics',
        version='1.0.0',
        category=ModelCategory.FUNDAMENTAL,
        requires_api_key=True,
        api_key_name='CMC_API_KEY',
        data_sources=['GitHub Activity', 'User Metrics', 'Market Data'],
        update_frequency='daily'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using FCAS metrics."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            fcas_data = self._fetch_fcas(ticker)
            
            fcas_score = fcas_data.get('fcas_score', 500)  # 0-1000
            dev_score = fcas_data.get('developer_score', 500)
            user_score = fcas_data.get('user_score', 500)
            market_score = fcas_data.get('market_maturity', 500)
            
            # Convert to 0-100
            score = fcas_score / 10
            
            # Determine grade
            if fcas_score >= 900:
                grade = "S (Superb)"
            elif fcas_score >= 750:
                grade = "A (Attractive)"
            elif fcas_score >= 650:
                grade = "B (Basic)"
            elif fcas_score >= 500:
                grade = "C (Caution)"
            else:
                grade = "F (Fragile)"
            
            direction = "LONG" if fcas_score >= 650 else "SHORT"
            
            components = SignalComponents(
                alpha=dev_score / 10,
                volume_profile=user_score / 10,
                trend_alignment=market_score / 10,
                custom={
                    'FCAS Score': fcas_score,
                    'Developer': dev_score,
                    'User Activity': user_score,
                    'Market Maturity': market_score,
                    'Grade': grade,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"FCAS: {grade}",
                alpha={'status': f"Dev Score: {dev_score}", 'corr': grade},
                classification={'type': '📈 FUND', 'desc': f'FCAS Grade: {grade}'},
                backtest="N/A (Fundamental Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"FCAS analysis error: {e}")
            return None
    
    def _fetch_fcas(self, ticker: str) -> Dict[str, Any]:
        """Fetch FCAS data."""
        if not self._api_key:
            return {
                'fcas_score': 500,
                'developer_score': 500,
                'user_score': 500,
                'market_maturity': 500,
            }
        return {}


# ==============================================================================
# MODEL 7: GLASSNODE MVRV Z-SCORE
# ==============================================================================

class GlassnodeMVRVModel(BaseScoringModel):
    """
    Glassnode MVRV Z-Score integration.
    
    Features:
    - Market Value to Realized Value ratio
    - Z-Score for deviation from mean
    - Historical overvalued/undervalued detection
    - Cycle top/bottom indicators
    
    API: https://api.glassnode.com
    """
    
    MODEL_INFO = ModelInfo(
        id='glassnode_mvrv',
        name='Glassnode MVRV',
        description='MVRV Z-Score analysis for detecting overvalued/undervalued conditions',
        version='1.0.0',
        category=ModelCategory.ON_CHAIN,
        requires_api_key=True,
        api_key_name='GLASSNODE_API_KEY',
        data_sources=['Glassnode On-Chain Data', 'MVRV', 'Realized Value'],
        supported_exchanges=['okx', 'binance', 'bybit'],  # BTC/ETH focused
        update_frequency='daily'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using MVRV Z-Score."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            mvrv_data = self._fetch_mvrv(ticker)
            
            mvrv_ratio = mvrv_data.get('mvrv_ratio', 1.0)
            z_score = mvrv_data.get('z_score', 0)
            realized_price = mvrv_data.get('realized_price', price)
            
            # Z-Score interpretation:
            # > 7: Extremely overvalued (sell)
            # 3-7: Overvalued (caution)
            # -0.5 to 3: Fair value
            # < -0.5: Undervalued (buy)
            
            if z_score < -0.5:
                direction = "LONG"
                score = min(90, 70 + abs(z_score) * 10)
                signal = "🟢 UNDERVALUED"
            elif z_score > 7:
                direction = "SHORT"
                score = 90
                signal = "🔴 EXTREMELY OVERVALUED"
            elif z_score > 3:
                direction = "SHORT"
                score = 70
                signal = "🟠 OVERVALUED"
            else:
                direction = "LONG"
                score = 50
                signal = "⚪ FAIR VALUE"
            
            components = SignalComponents(
                alpha=(1 - mvrv_ratio) * 50 + 50,  # Higher when undervalued
                support_resistance=max(0, 100 - z_score * 10),
                custom={
                    'MVRV Ratio': f"{mvrv_ratio:.2f}",
                    'Z-Score': f"{z_score:.2f}",
                    'Realized Price': f"${realized_price:,.2f}",
                    'Signal': signal,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"MVRV: {signal}",
                alpha={'status': f"Z-Score: {z_score:.2f}", 'corr': f"MVRV: {mvrv_ratio:.2f}"},
                sr_levels={
                    'realized_price': realized_price,
                    'status': signal,
                },
                classification={'type': '📉 MVRV', 'desc': signal},
                backtest="N/A (MVRV Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"Glassnode MVRV analysis error: {e}")
            return None
    
    def _fetch_mvrv(self, ticker: str) -> Dict[str, Any]:
        """Fetch MVRV data from Glassnode."""
        if not self._api_key:
            return {
                'mvrv_ratio': 1.0,
                'z_score': 0,
                'realized_price': 0,
            }
        return {}


# ==============================================================================
# MODEL 8: CERTIK SKYNET (Security)
# ==============================================================================

class CertiKModel(BaseScoringModel):
    """
    CertiK Skynet integration for smart contract security.
    
    Features:
    - Security score and audit results
    - Code security analysis
    - Operational security
    - Community trust metrics
    
    API: https://www.certik.com/skynet
    """
    
    MODEL_INFO = ModelInfo(
        id='certik',
        name='CertiK Skynet',
        description='Smart contract security analysis and audit scores',
        version='1.0.0',
        category=ModelCategory.SECURITY,
        requires_api_key=True,
        api_key_name='CERTIK_API_KEY',
        data_sources=['CertiK Audits', 'Smart Contract Analysis', 'Security Scores'],
        update_frequency='daily'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using CertiK security metrics."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            certik_data = self._fetch_certik(ticker)
            
            security_score = certik_data.get('security_score', 50)
            code_security = certik_data.get('code_security', 50)
            ops_security = certik_data.get('operational_security', 50)
            community_trust = certik_data.get('community_trust', 50)
            
            # Security is a risk filter, not directional
            # High security = safer to trade
            score = security_score
            
            # Only recommend trading if security is adequate
            if security_score < 40:
                direction = "SHORT"  # Avoid/reduce exposure
                signal = "🔴 HIGH RISK - Avoid"
            elif security_score < 60:
                direction = "LONG"
                score = score * 0.7  # Reduce conviction
                signal = "🟠 MODERATE RISK"
            else:
                direction = "LONG"
                signal = "🟢 SECURE"
            
            components = SignalComponents(
                custom={
                    'Security Score': security_score,
                    'Code Security': code_security,
                    'Ops Security': ops_security,
                    'Community Trust': community_trust,
                    'Risk Level': signal,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"Security: {signal}",
                classification={'type': '🔒 SEC', 'desc': signal},
                backtest="N/A (Security Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"CertiK analysis error: {e}")
            return None
    
    def _fetch_certik(self, ticker: str) -> Dict[str, Any]:
        """Fetch CertiK security data."""
        if not self._api_key:
            return {
                'security_score': 50,
                'code_security': 50,
                'operational_security': 50,
                'community_trust': 50,
            }
        return {}


# ==============================================================================
# MODEL 9: WEISS CRYPTO RATINGS
# ==============================================================================

class WeissRatingsModel(BaseScoringModel):
    """
    Weiss Crypto Ratings integration.
    
    Features:
    - Overall Weiss rating (A+ to E-)
    - Technology/Adoption grade
    - Risk/Reward assessment
    - Market performance grade
    
    Note: Weiss Ratings is a traditional financial rating agency
    """
    
    MODEL_INFO = ModelInfo(
        id='weiss_ratings',
        name='Weiss Ratings',
        description='Traditional financial rating agency grades for crypto assets',
        version='1.0.0',
        category=ModelCategory.FUNDAMENTAL,
        requires_api_key=True,
        api_key_name='WEISS_API_KEY',
        data_sources=['Weiss Ratings', 'Technology Analysis', 'Risk Assessment'],
        update_frequency='weekly'
    )
    
    # Grade to numeric mapping
    GRADE_VALUES = {
        'A+': 95, 'A': 90, 'A-': 85,
        'B+': 80, 'B': 75, 'B-': 70,
        'C+': 65, 'C': 60, 'C-': 55,
        'D+': 50, 'D': 45, 'D-': 40,
        'E+': 35, 'E': 30, 'E-': 25,
    }
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using Weiss Ratings."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            weiss_data = self._fetch_weiss(ticker)
            
            overall_grade = weiss_data.get('overall', 'C')
            tech_grade = weiss_data.get('technology', 'C')
            risk_grade = weiss_data.get('risk_reward', 'C')
            
            # Convert grades to scores
            score = self.GRADE_VALUES.get(overall_grade, 60)
            tech_score = self.GRADE_VALUES.get(tech_grade, 60)
            risk_score = self.GRADE_VALUES.get(risk_grade, 60)
            
            # Direction based on overall grade
            if overall_grade.startswith(('A', 'B')):
                direction = "LONG"
            elif overall_grade.startswith(('D', 'E')):
                direction = "SHORT"
            else:
                direction = "LONG"
                score *= 0.8  # Reduce conviction for C grades
            
            components = SignalComponents(
                alpha=tech_score,
                momentum=risk_score,
                custom={
                    'Overall Grade': overall_grade,
                    'Technology': tech_grade,
                    'Risk/Reward': risk_grade,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"Weiss: {overall_grade}",
                alpha={'status': f"Tech: {tech_grade}", 'corr': f"Risk: {risk_grade}"},
                classification={'type': '📋 WEISS', 'desc': f'Grade: {overall_grade}'},
                backtest="N/A (Rating Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"Weiss Ratings analysis error: {e}")
            return None
    
    def _fetch_weiss(self, ticker: str) -> Dict[str, Any]:
        """Fetch Weiss Ratings data."""
        if not self._api_key:
            return {
                'overall': 'C',
                'technology': 'C',
                'risk_reward': 'C',
            }
        return {}


# ==============================================================================
# MODEL 10: BASERANK (Analyst Consensus)
# ==============================================================================

class BaserankModel(BaseScoringModel):
    """
    Baserank integration for analyst consensus aggregation.
    
    Features:
    - Aggregated analyst ratings
    - Review and rating compilation
    - Expert consensus scoring
    - Multiple source aggregation
    
    Note: Baserank aggregates ratings from multiple sources
    """
    
    MODEL_INFO = ModelInfo(
        id='baserank',
        name='Baserank',
        description='Aggregated analyst consensus and expert ratings',
        version='1.0.0',
        category=ModelCategory.AGGREGATOR,
        requires_api_key=True,
        api_key_name='BASERANK_API_KEY',
        data_sources=['Analyst Ratings', 'Expert Reviews', 'Aggregated Scores'],
        update_frequency='daily'
    )
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """Analyze using Baserank consensus."""
        try:
            price_data = fetch_basic_price_data(ticker, exchange)
            if price_data is None:
                return None
            
            price = price_data['price']
            change_pct = price_data['change_pct']
            atr = price_data['atr']
            
            baserank_data = self._fetch_baserank(ticker)
            
            overall_score = baserank_data.get('overall', 50)
            team_score = baserank_data.get('team', 50)
            product_score = baserank_data.get('product', 50)
            tokenomics_score = baserank_data.get('tokenomics', 50)
            analyst_count = baserank_data.get('analyst_count', 0)
            
            score = overall_score
            
            # Higher scores = more bullish consensus
            if overall_score >= 70:
                direction = "LONG"
            elif overall_score <= 30:
                direction = "SHORT"
            else:
                direction = "LONG"
                score *= 0.8
            
            components = SignalComponents(
                alpha=team_score,
                volume_profile=product_score,
                trend_alignment=tokenomics_score,
                custom={
                    'Overall Score': overall_score,
                    'Team': team_score,
                    'Product': product_score,
                    'Tokenomics': tokenomics_score,
                    'Analysts': analyst_count,
                }
            )
            
            exec_params, fib_targets = calculate_execution_params(price, direction, atr)
            
            # Consensus text
            if overall_score >= 80:
                consensus = "STRONG BUY"
            elif overall_score >= 60:
                consensus = "BUY"
            elif overall_score >= 40:
                consensus = "HOLD"
            elif overall_score >= 20:
                consensus = "SELL"
            else:
                consensus = "STRONG SELL"
            
            return StandardSignal(
                ticker=ticker,
                direction=direction,
                score=score,
                price=price,
                change_pct=change_pct,
                components=components,
                matrix=create_default_matrix(),
                regime=f"Consensus: {consensus}",
                alpha={'status': f"Score: {overall_score}", 'corr': f"{analyst_count} analysts"},
                classification={'type': '👥 CONS', 'desc': f'Consensus: {consensus}'},
                backtest="N/A (Consensus Model)",
                exec_params=exec_params,
                fib_targets=fib_targets,
                model_id=self.model_id,
                model_name=self.model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            logger.error(f"Baserank analysis error: {e}")
            return None
    
    def _fetch_baserank(self, ticker: str) -> Dict[str, Any]:
        """Fetch Baserank consensus data."""
        if not self._api_key:
            return {
                'overall': 50,
                'team': 50,
                'product': 50,
                'tokenomics': 50,
                'analyst_count': 0,
            }
        return {}


# ==============================================================================
# EXPORT ALL MODELS
# ==============================================================================

ALL_EXTERNAL_MODELS = [
    TokenMetricsModel,
    LunarCrushModel,
    IntoTheBlockModel,
    TradingViewRatingsModel,
    FearGreedModel,
    FCASModel,
    GlassnodeMVRVModel,
    CertiKModel,
    WeissRatingsModel,
    BaserankModel,
]
