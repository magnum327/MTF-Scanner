"""
BASE SCORING MODEL INTERFACE - PATCHED v1.3
============================================
Abstract base class that all scoring models must implement.
This ensures modularity and allows models to be swapped at runtime.

PATCH NOTES v1.3:
- Added model_weights field to StandardSignal (only weights > 0)
- Added active_indicators field to StandardSignal
- Added is_user_model field to StandardSignal
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ModelCategory(Enum):
    """Categories of analysis models"""
    TECHNICAL = "technical"
    SENTIMENT = "sentiment"
    ON_CHAIN = "on_chain"
    AI_ANALYTICS = "ai_analytics"
    FUNDAMENTAL = "fundamental"
    SECURITY = "security"
    AGGREGATOR = "aggregator"
    CUSTOM = "custom"


@dataclass
class ModelInfo:
    """Metadata about a scoring model"""
    id: str                          # Unique identifier (e.g., 'mtf_engine')
    name: str                        # Display name (e.g., 'MTF Engine v4')
    description: str                 # Short description
    version: str                     # Model version
    category: ModelCategory          # Type of analysis
    requires_api_key: bool = False   # Does model need external API key?
    api_key_name: Optional[str] = None  # Name of env var for API key
    data_sources: List[str] = field(default_factory=list)  # Data sources used
    supported_exchanges: List[str] = field(default_factory=lambda: ['okx', 'binance', 'bybit'])
    update_frequency: str = "real-time"  # How often data updates


@dataclass
class SignalComponents:
    """Standardized breakdown of signal scoring components"""
    alpha: float = 50.0
    momentum: float = 50.0
    volume_profile: float = 50.0
    sentiment: float = 50.0
    trend_alignment: float = 50.0
    structure: float = 50.0
    order_flow: float = 50.0
    support_resistance: float = 50.0
    penalties: Dict[str, float] = field(default_factory=dict)
    custom: Dict[str, float] = field(default_factory=dict)  # Model-specific metrics
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = {
            'Alpha': self.alpha,
            'Momentum': self.momentum,
            'Volume Profile': self.volume_profile,
            'Sentiment': self.sentiment,
            'Trend Alignment': self.trend_alignment,
            'Structure': self.structure,
            'Order Flow': self.order_flow,
            'Support': self.support_resistance,
        }
        if self.penalties:
            result['Penalties'] = self.penalties
        if self.custom:
            result.update(self.custom)
        return result


@dataclass
class ExecutionParams:
    """Trade execution parameters"""
    direction: str = "LONG"
    risk_usd: float = 100.0
    leverage: int = 5
    order_type: str = "MARKET"
    quantity: float = 0.0
    position_value: float = 0.0
    margin_required: float = 0.0
    entry_price: float = 0.0
    stop_loss: float = 0.0
    algo_tp: float = 0.0


@dataclass
class FibTargets:
    """Fibonacci-based take profit levels"""
    support: float = 0.0
    tp1: float = 0.0
    tp2: float = 0.0


@dataclass
class StandardSignal:
    """
    Standardized signal format that all models must produce.
    This ensures UI compatibility regardless of which model is active.
    
    PATCH v1.3: Added model_weights, active_indicators, is_user_model
    """
    # Core identification
    ticker: str
    direction: str  # LONG or SHORT
    score: float    # 0-100 composite score
    
    # Price data
    price: float
    change_pct: float = 0.0
    
    # Scoring breakdown
    components: SignalComponents = field(default_factory=SignalComponents)
    
    # Multi-timeframe matrix
    matrix: Dict[str, Dict[str, str]] = field(default_factory=dict)
    
    # Market context
    regime: str = "UNKNOWN"
    alpha: Dict[str, Any] = field(default_factory=dict)
    order_book: Dict[str, Any] = field(default_factory=dict)
    structure: str = "UNKNOWN"
    momentum: Dict[str, Any] = field(default_factory=dict)
    vol_profile: Dict[str, Any] = field(default_factory=dict)
    sentiment: Dict[str, Any] = field(default_factory=dict)
    classification: Dict[str, str] = field(default_factory=dict)
    backtest: str = "SKIPPED"
    
    # Levels
    geo: str = "UNKNOWN"  # Support/Resistance zone
    sr_levels: Dict[str, Any] = field(default_factory=dict)
    fib_levels: Dict[str, Any] = field(default_factory=dict)
    
    # Derivatives data (funding rate and open interest)
    funding_rate: Optional[float] = None
    oi: Dict[str, Any] = field(default_factory=dict)
    
    # Execution
    exec_params: ExecutionParams = field(default_factory=ExecutionParams)
    fib_targets: FibTargets = field(default_factory=FibTargets)
    
    # Metadata
    model_id: str = ""      # Which model generated this signal
    model_name: str = ""    # Display name of model
    data_issues: List[str] = field(default_factory=list)
    timestamp: str = ""
    
    # PATCH v1.3: User model weight tracking
    # Contains ONLY the weights > 0 that contribute to the score
    model_weights: Dict[str, float] = field(default_factory=dict)
    # List of indicator keys that are active for scoring
    active_indicators: List[str] = field(default_factory=list)
    # Flag to indicate this is from a user-created model
    is_user_model: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format for JSON/API response"""
        # Extract trade_type from classification for frontend compatibility
        # Clean up emoji prefixes (e.g., "⚡ SCALP" -> "SCALP")
        trade_type = 'SWING'
        if isinstance(self.classification, dict) and 'type' in self.classification:
            raw_type = self.classification['type']
            if raw_type:
                parts = raw_type.split(' ')
                trade_type = parts[-1] if len(parts) > 1 else raw_type
        
        return {
            'ticker': self.ticker,
            'direction': self.direction,
            'score': self.score,
            'price': self.price,
            'change_pct': self.change_pct,
            'trade_type': trade_type,  # Added for frontend compatibility
            # Top-level convenience fields for frontend
            'entry': self.exec_params.entry_price,
            'sl': self.exec_params.stop_loss,
            'tp1': self.fib_targets.tp1,
            'tp2': self.fib_targets.tp2,
            # Nested structures
            'components': self.components.to_dict(),
            'matrix': self.matrix,
            'regime': self.regime,
            'alpha': self.alpha,
            'ob': self.order_book,
            'structure': self.structure,
            'momentum': self.momentum,
            'vol_profile': self.vol_profile,
            'sentiment': self.sentiment,
            'classification': self.classification,
            'backtest': self.backtest,
            'geo': self.geo,
            'sr_levels': self.sr_levels,
            'fib_levels': self.fib_levels,
            'funding_rate': self.funding_rate,
            'oi': self.oi,
            'exec': {
                'direction': self.exec_params.direction,
                'risk': self.exec_params.risk_usd,
                'lev': self.exec_params.leverage,
                'type': self.exec_params.order_type,
                'qty': self.exec_params.quantity,
                'val': self.exec_params.position_value,
                'margin': self.exec_params.margin_required,
                'entry': self.exec_params.entry_price,
                'sl': self.exec_params.stop_loss,
                'algo_tp': self.exec_params.algo_tp,
            },
            'fib': {
                'supp': self.fib_targets.support,
                'tp1': self.fib_targets.tp1,
                'tp2': self.fib_targets.tp2,
            },
            'model_id': self.model_id,
            'model_name': self.model_name,
            'data_issues': self.data_issues,
            'timestamp': self.timestamp,
            # PATCH v1.3: Include user model fields
            'model_weights': self.model_weights,
            'active_indicators': self.active_indicators,
            'is_user_model': self.is_user_model,
        }


class BaseScoringModel(ABC):
    """
    Abstract base class for all scoring models.
    
    Each model implementation must:
    1. Set its MODEL_INFO class attribute
    2. Implement the analyze() method
    3. Return a StandardSignal object
    """
    
    MODEL_INFO: ModelInfo = None  # Must be set by subclass
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the model with optional configuration.
        
        Args:
            config: Model-specific configuration dictionary
        """
        self.config = config or {}
        self._initialized = False
        self._api_key = None
        
        if self.MODEL_INFO is None:
            raise NotImplementedError("Subclass must set MODEL_INFO class attribute")
    
    @property
    def model_id(self) -> str:
        return self.MODEL_INFO.id
    
    @property
    def model_name(self) -> str:
        return self.MODEL_INFO.name
    
    def initialize(self, api_key: str = None) -> bool:
        """
        Initialize the model (connect to APIs, load resources, etc.)
        
        Args:
            api_key: Optional API key for external services
            
        Returns:
            True if initialization successful
        """
        if self.MODEL_INFO.requires_api_key and not api_key:
            logger.warning(f"Model {self.model_id} requires API key but none provided")
            return False
        
        self._api_key = api_key
        self._initialized = True
        return True
    
    def is_ready(self) -> Tuple[bool, str]:
        """
        Check if model is ready to analyze.
        
        Returns:
            Tuple of (is_ready, message)
        """
        if not self._initialized:
            return False, "Model not initialized"
        
        if self.MODEL_INFO.requires_api_key and not self._api_key:
            return False, f"API key required ({self.MODEL_INFO.api_key_name})"
        
        return True, "Ready"
    
    @abstractmethod
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[StandardSignal]:
        """
        Analyze a ticker and generate a trading signal.
        
        This is the main method that must be implemented by all models.
        
        Args:
            ticker: Trading pair symbol (e.g., 'BTC/USDT')
            context: Market context data (BTC, ETH prices, etc.)
            exchange: CCXT exchange instance
            run_backtest: Whether to run historical backtest
            **kwargs: Model-specific additional arguments
            
        Returns:
            StandardSignal object or None if analysis fails
        """
        pass
    
    def get_info(self) -> Dict[str, Any]:
        """Get model information as dictionary"""
        return {
            'id': self.MODEL_INFO.id,
            'name': self.MODEL_INFO.name,
            'description': self.MODEL_INFO.description,
            'version': self.MODEL_INFO.version,
            'category': self.MODEL_INFO.category.value,
            'requires_api_key': self.MODEL_INFO.requires_api_key,
            'api_key_name': self.MODEL_INFO.api_key_name,
            'data_sources': self.MODEL_INFO.data_sources,
            'supported_exchanges': self.MODEL_INFO.supported_exchanges,
            'update_frequency': self.MODEL_INFO.update_frequency,
            'ready': self.is_ready()[0],
            'status': self.is_ready()[1],
        }
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}({self.model_id}) v{self.MODEL_INFO.version}>"
