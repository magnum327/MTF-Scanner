"""
SCORING MODELS PACKAGE
======================
Central package for all scoring models.

Usage:
    from models import get_registry, set_active_model, get_active_model
    
    # List available models
    for model in get_registry().list_models():
        print(f"{model['id']}: {model['name']}")
    
    # Activate a model
    set_active_model('mtf_engine_v4')
    
    # Run analysis with active model
    signal = get_registry().analyze(ticker, context, exchange)
"""

import logging

logger = logging.getLogger(__name__)

# Import base classes
from .base_model import (
    BaseScoringModel,
    ModelInfo,
    ModelCategory,
    StandardSignal,
    SignalComponents,
    ExecutionParams,
    FibTargets,
)

# Import registry
from .registry import (
    ModelRegistry,
    get_registry,
    register_model,
    get_active_model,
    set_active_model,
)

# Import model implementations
from .mtf_engine_model import MTFEngineModel

from .external_models import (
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
    ALL_EXTERNAL_MODELS,
)

# Import user preset models (base class only, not fixed presets)
from .user_preset_model import (
    UserPresetModel,
    get_available_indicators,
    AVAILABLE_INDICATORS,
    CATEGORY_COLORS,
)


def register_all_models() -> None:
    """
    Register all available models with the global registry.
    This should be called during application startup.
    """
    registry = get_registry()
    
    # Register original MTF Engine
    registry.register(MTFEngineModel)
    
    # Note: User presets are now dynamically created and saved with custom names
    # They are registered when loaded from user_models_store, not as fixed presets
    
    # Register all external models
    for model_class in ALL_EXTERNAL_MODELS:
        registry.register(model_class)
    
    # Set MTF Engine as default active model
    registry.set_active('mtf_engine_v4')
    
    logger.info(f"Registered {len(registry.list_models())} models")
    logger.info(f"Active model: {registry.get_active_id()}")


def initialize_models(api_keys: dict = None) -> None:
    """
    Initialize models with API keys.
    
    Args:
        api_keys: Dictionary mapping model_id to API key
    """
    if api_keys is None:
        api_keys = {}
    
    registry = get_registry()
    
    for model_id, api_key in api_keys.items():
        if api_key:
            registry.set_api_key(model_id, api_key)
            logger.info(f"Set API key for model: {model_id}")


# Auto-register models on import
try:
    register_all_models()
except Exception as e:
    logger.error(f"Error registering models: {e}")


__all__ = [
    # Base classes
    'BaseScoringModel',
    'ModelInfo',
    'ModelCategory',
    'StandardSignal',
    'SignalComponents',
    'ExecutionParams',
    'FibTargets',
    
    # Registry
    'ModelRegistry',
    'get_registry',
    'register_model',
    'get_active_model',
    'set_active_model',
    
    # Models
    'MTFEngineModel',
    'TokenMetricsModel',
    'LunarCrushModel',
    'IntoTheBlockModel',
    'TradingViewRatingsModel',
    'FearGreedModel',
    'FCASModel',
    'GlassnodeMVRVModel',
    'CertiKModel',
    'WeissRatingsModel',
    'BaserankModel',
    
    # Utilities
    'register_all_models',
    'initialize_models',
]
