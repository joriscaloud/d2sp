"""Caching utilities for the application."""
import json
import pickle
from pathlib import Path
from typing import Optional, Any
from datetime import datetime, timedelta
from .config import config
from .logger import logger


class Cache:
    """Simple file-based cache with expiration."""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        """
        Initialize cache.
        
        Args:
            cache_dir: Directory for cache files. Defaults to config cache directory.
        """
        self.cache_dir = cache_dir or config.cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_path(self, key: str) -> Path:
        safe_key = key.replace("/", "_").replace(":", "_")
        return self.cache_dir / f"{safe_key}.cache"
    
    def get(self, key: str, max_age_days: Optional[int] = None) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            max_age_days: Maximum age in days. Defaults to config setting.
            
        Returns:
            Cached value or None if not found or expired
        """
        cache_path = self._get_cache_path(key)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'rb') as f:
                cached_data = pickle.load(f)
            
            timestamp = cached_data.get('timestamp')
            value = cached_data.get('value')
            
            if timestamp and value is not None:
                max_age = max_age_days or config.cache_duration_days
                age = datetime.now() - timestamp
                
                if age < timedelta(days=max_age):
                    logger.debug(f"Cache hit for key: {key}")
                    return value
                else:
                    logger.debug(f"Cache expired for key: {key}")
                    cache_path.unlink()
        
        except Exception as e:
            logger.warning(f"Error reading cache for key {key}: {e}")
        
        return None
    
    def set(self, key: str, value: Any) -> None:
        """
        Store value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
        """
        cache_path = self._get_cache_path(key)
        
        try:
            cached_data = {
                'timestamp': datetime.now(),
                'value': value
            }
            
            with open(cache_path, 'wb') as f:
                pickle.dump(cached_data, f)
            
            logger.debug(f"Cached value for key: {key}")
        
        except Exception as e:
            logger.warning(f"Error writing cache for key {key}: {e}")
    
    def clear(self, key: Optional[str] = None) -> None:
        """
        Clear cache.
        
        Args:
            key: Specific key to clear. If None, clears all cache.
        """
        if key:
            cache_path = self._get_cache_path(key)
            if cache_path.exists():
                cache_path.unlink()
                logger.info(f"Cleared cache for key: {key}")
        else:
            for cache_file in self.cache_dir.glob("*.cache"):
                cache_file.unlink()
            logger.info("Cleared all cache")


cache = Cache()

