"""
MTF ENGINE MODEL
================
Wraps the original MTF Engine v4 as a modular scoring model.
This is the default/original model for the scanner.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from .base_model import (
    BaseScoringModel, ModelInfo, ModelCategory,
    StandardSignal, SignalComponents, ExecutionParams, FibTargets
)

logger = logging.getLogger(__name__)


class MTFEngineModel(BaseScoringModel):
    """
    Original MTF Engine v4 wrapped as a modular model.
    
    This model provides:
    - Multi-timeframe technical analysis
    - Alpha (BTC correlation) analysis
    - Order book imbalance detection
    - Volume profile analysis
    - News sentiment scoring
    - Market structure detection
    - Optional backtesting validation
    """
    
    MODEL_INFO = ModelInfo(
        id='mtf_engine_v4',
        name='MTF Engine v4',
        description='Original multi-timeframe technical analysis engine with robust scoring',
        version='4.2.4',
        category=ModelCategory.TECHNICAL,
        requires_api_key=False,
        data_sources=['CCXT Exchange Data', 'CryptoPanic News', 'Order Book'],
        supported_exchanges=['okx', 'binance', 'bybit', 'mexc', 'kraken'],
        update_frequency='real-time'
    )
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self._engine_module = None
        self._analyze_func = None
        
    def initialize(self, api_key: str = None) -> bool:
        """Initialize by importing the MTF engine module"""
        try:
            # Add parent directory to path if needed for imports
            import sys
            import os
            parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            
            # Try importing the robust version first
            try:
                from mtf_engine_v4_robust import analyze_ticker, ENGINE_VERSION
                self._analyze_func = analyze_ticker
                logger.info(f"Loaded mtf_engine_v4_robust v{ENGINE_VERSION}")
            except ImportError:
                try:
                    from mtf_engine_v4 import analyze_ticker, ENGINE_VERSION
                    self._analyze_func = analyze_ticker
                    logger.info(f"Loaded mtf_engine_v4 v{ENGINE_VERSION}")
                except ImportError as e:
                    logger.error(f"Could not import MTF engine: {e}")
                    return False
            
            self._initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Error initializing MTF Engine: {e}")
            return False
    
    def is_ready(self):
        if not self._initialized or self._analyze_func is None:
            return False, "MTF Engine module not loaded"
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
        Run MTF Engine analysis on a ticker.
        
        Returns a StandardSignal compatible with the modular system.
        """
        if self._analyze_func is None:
            logger.error("MTF Engine not initialized")
            return None
        
        try:
            # Call the original analyze_ticker function
            raw_signal = self._analyze_func(
                ticker,
                context,
                exchange=exchange,
                run_backtest=run_backtest
            )
            
            if raw_signal is None:
                return None
            
            # Convert to StandardSignal format
            return self._convert_to_standard(raw_signal)
            
        except Exception as e:
            logger.error(f"MTF Engine analysis error for {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _convert_to_standard(self, raw: Dict[str, Any]) -> StandardSignal:
        """Convert raw MTF Engine output to StandardSignal format"""
        
        # Extract components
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
        
        # Extract execution params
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
        
        # Extract fib targets
        raw_fib = raw.get('fib', {})
        fib_targets = FibTargets(
            support=raw_fib.get('supp', 0),
            tp1=raw_fib.get('tp1', 0),
            tp2=raw_fib.get('tp2', 0),
        )
        
        # Build StandardSignal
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
            model_id=self.model_id,
            model_name=self.model_name,
            data_issues=raw.get('data_issues', []),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
