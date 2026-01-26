"""
MODEL REGISTRY & MANAGER
========================
Central registry for all scoring models.
Handles model registration, selection, and lifecycle management.
"""

import os
import logging
from typing import Dict, List, Optional, Type, Any
from threading import Lock

from .base_model import BaseScoringModel, ModelInfo, ModelCategory

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Singleton registry for managing scoring models.
    
    Features:
    - Register/unregister models
    - Switch between models at runtime
    - Ensure only one model is active at a time
    - Lazy initialization of models
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._models: Dict[str, Type[BaseScoringModel]] = {}  # model_id -> model class
        self._instances: Dict[str, BaseScoringModel] = {}      # model_id -> model instance
        self._active_model_id: Optional[str] = None
        self._api_keys: Dict[str, str] = {}  # model_id -> api_key
        self._config: Dict[str, Dict[str, Any]] = {}  # model_id -> config
        self._initialized = True
        
        logger.info("ModelRegistry initialized")
    
    def register(self, model_class: Type[BaseScoringModel]) -> bool:
        """
        Register a model class with the registry.
        
        Args:
            model_class: Class that extends BaseScoringModel
            
        Returns:
            True if registration successful
        """
        try:
            if not issubclass(model_class, BaseScoringModel):
                logger.error(f"Cannot register {model_class}: not a BaseScoringModel subclass")
                return False
            
            if model_class.MODEL_INFO is None:
                logger.error(f"Cannot register {model_class}: MODEL_INFO not set")
                return False
            
            model_id = model_class.MODEL_INFO.id
            
            if model_id in self._models:
                logger.warning(f"Model {model_id} already registered, replacing")
            
            self._models[model_id] = model_class
            logger.info(f"Registered model: {model_id} ({model_class.MODEL_INFO.name})")
            return True
            
        except Exception as e:
            logger.error(f"Error registering model: {e}")
            return False
    
    def unregister(self, model_id: str) -> bool:
        """
        Unregister a model from the registry.
        
        Args:
            model_id: ID of the model to unregister
            
        Returns:
            True if unregistration successful
        """
        if model_id not in self._models:
            logger.warning(f"Model {model_id} not registered")
            return False
        
        # Don't allow unregistering active model
        if model_id == self._active_model_id:
            logger.error(f"Cannot unregister active model {model_id}")
            return False
        
        # Clean up instance if exists
        if model_id in self._instances:
            del self._instances[model_id]
        
        del self._models[model_id]
        logger.info(f"Unregistered model: {model_id}")
        return True
    
    def get_model(self, model_id: str) -> Optional[BaseScoringModel]:
        """
        Get or create a model instance.
        
        Args:
            model_id: ID of the model to get
            
        Returns:
            Model instance or None if not found
        """
        if model_id not in self._models:
            logger.error(f"Model {model_id} not registered")
            return None
        
        # Create instance if not exists
        if model_id not in self._instances:
            try:
                config = self._config.get(model_id, {})
                self._instances[model_id] = self._models[model_id](config)
                
                # Initialize with API key if available
                api_key = self._api_keys.get(model_id) or os.environ.get(
                    self._models[model_id].MODEL_INFO.api_key_name or ''
                )
                self._instances[model_id].initialize(api_key)
                
                logger.info(f"Created instance of model: {model_id}")
            except Exception as e:
                logger.error(f"Error creating model instance {model_id}: {e}")
                return None
        
        return self._instances[model_id]
    
    def set_active(self, model_id: str) -> bool:
        """
        Set the active model. Only one model can be active at a time.
        
        Args:
            model_id: ID of the model to activate
            
        Returns:
            True if activation successful
        """
        if model_id not in self._models:
            logger.error(f"Cannot activate unregistered model: {model_id}")
            return False
        
        # Get or create the model instance
        model = self.get_model(model_id)
        if model is None:
            return False
        
        # Check if model is ready
        ready, status = model.is_ready()
        if not ready:
            logger.warning(f"Model {model_id} not fully ready: {status}")
            # Still allow activation, model might become ready later
        
        old_active = self._active_model_id
        self._active_model_id = model_id
        
        logger.info(f"Active model changed: {old_active} -> {model_id}")
        return True
    
    def get_active(self) -> Optional[BaseScoringModel]:
        """
        Get the currently active model instance.
        
        Returns:
            Active model instance or None if no model is active
        """
        if self._active_model_id is None:
            return None
        return self.get_model(self._active_model_id)
    
    def get_active_id(self) -> Optional[str]:
        """Get the ID of the currently active model"""
        return self._active_model_id
    
    def get_active_name(self) -> Optional[str]:
        """Get the name of the currently active model"""
        if self._active_model_id is None:
            return None
        if self._active_model_id in self._models:
            return self._models[self._active_model_id].MODEL_INFO.name
        return None
    
    def set_api_key(self, model_id: str, api_key: str) -> bool:
        """
        Set API key for a model.
        
        Args:
            model_id: ID of the model
            api_key: API key string
            
        Returns:
            True if set successfully
        """
        self._api_keys[model_id] = api_key
        
        # If instance exists, reinitialize with new key
        if model_id in self._instances:
            return self._instances[model_id].initialize(api_key)
        
        return True
    
    def set_config(self, model_id: str, config: Dict[str, Any]) -> bool:
        """
        Set configuration for a model.
        
        Args:
            model_id: ID of the model
            config: Configuration dictionary
            
        Returns:
            True if set successfully
        """
        self._config[model_id] = config
        
        # If instance exists, recreate it with new config
        if model_id in self._instances:
            del self._instances[model_id]
            return self.get_model(model_id) is not None
        
        return True
    
    def list_models(self) -> List[Dict[str, Any]]:
        """
        List all registered models with their info.
        
        Returns:
            List of model info dictionaries
        """
        models = []
        for model_id, model_class in self._models.items():
            info = {
                'id': model_class.MODEL_INFO.id,
                'name': model_class.MODEL_INFO.name,
                'description': model_class.MODEL_INFO.description,
                'version': model_class.MODEL_INFO.version,
                'category': model_class.MODEL_INFO.category.value,
                'requires_api_key': model_class.MODEL_INFO.requires_api_key,
                'api_key_name': model_class.MODEL_INFO.api_key_name,
                'data_sources': model_class.MODEL_INFO.data_sources,
                'is_active': model_id == self._active_model_id,
            }
            
            # Add ready status if instance exists
            if model_id in self._instances:
                ready, status = self._instances[model_id].is_ready()
                info['ready'] = ready
                info['status'] = status
            else:
                info['ready'] = None
                info['status'] = 'Not initialized'
            
            models.append(info)
        
        return models
    
    def list_by_category(self, category: ModelCategory) -> List[Dict[str, Any]]:
        """
        List models filtered by category.
        
        Args:
            category: ModelCategory to filter by
            
        Returns:
            List of model info dictionaries
        """
        return [
            m for m in self.list_models()
            if m['category'] == category.value
        ]
    
    def get_model_info(self, model_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed info about a specific model.
        
        Args:
            model_id: ID of the model
            
        Returns:
            Model info dictionary or None
        """
        if model_id not in self._models:
            return None
        
        model = self.get_model(model_id)
        if model:
            return model.get_info()
        
        # Return basic info from class if instance creation failed
        return {
            'id': self._models[model_id].MODEL_INFO.id,
            'name': self._models[model_id].MODEL_INFO.name,
            'description': self._models[model_id].MODEL_INFO.description,
            'ready': False,
            'status': 'Instance creation failed',
        }
    
    def analyze(
        self,
        ticker: str,
        context: Dict[str, Any],
        exchange: Any = None,
        run_backtest: bool = False,
        **kwargs
    ) -> Optional[Dict[str, Any]]:
        """
        Run analysis using the active model.
        
        Args:
            ticker: Trading pair symbol
            context: Market context data
            exchange: CCXT exchange instance
            run_backtest: Whether to run backtest
            **kwargs: Additional arguments for model
            
        Returns:
            Signal dictionary or None
        """
        model = self.get_active()
        if model is None:
            logger.error("No active model set")
            return None
        
        try:
            signal = model.analyze(
                ticker=ticker,
                context=context,
                exchange=exchange,
                run_backtest=run_backtest,
                **kwargs
            )
            
            if signal:
                return signal.to_dict()
            return None
            
        except Exception as e:
            logger.error(f"Error in model analysis: {e}")
            import traceback
            traceback.print_exc()
            return None


# Global registry instance
registry = ModelRegistry()


def get_registry() -> ModelRegistry:
    """Get the global model registry instance"""
    return registry


def register_model(model_class: Type[BaseScoringModel]) -> bool:
    """Convenience function to register a model"""
    return registry.register(model_class)


def get_active_model() -> Optional[BaseScoringModel]:
    """Convenience function to get active model"""
    return registry.get_active()


def set_active_model(model_id: str) -> bool:
    """Convenience function to set active model"""
    return registry.set_active(model_id)
