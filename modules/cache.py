"""
Redis Caching Module
Provides caching layer for improved performance
"""
import os
import json
import pickle
import hashlib
from typing import Any, Optional
from datetime import timedelta

# Redis configuration from environment
REDIS_HOST = os.environ.get("DDE_REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("DDE_REDIS_PORT", "6379"))
REDIS_PASSWORD = os.environ.get("DDE_REDIS_PASSWORD", None)
REDIS_DB = int(os.environ.get("DDE_REDIS_DB", "0"))

class CacheManager:
    """Manages caching using Redis or in-memory fallback."""
    
    def __init__(self):
        self.redis_client = None
        self.in_memory_cache = {}
        self._connect()
    
    def _connect(self):
        """Attempt to connect to Redis."""
        try:
            import redis
            self.redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                password=REDIS_PASSWORD,
                db=REDIS_DB,
                socket_connect_timeout=5,
                decode_responses=False
            )
            # Test connection
            self.redis_client.ping()
            print(f"[Cache] Redis connected: {REDIS_HOST}:{REDIS_PORT}")
        except Exception as e:
            print(f"[Cache] Redis not available, using in-memory cache: {e}")
            self.redis_client = None
    
    def _generate_key(self, prefix: str, identifier: Any) -> str:
        """Generate cache key from prefix and identifier."""
        if isinstance(identifier, str):
            key = identifier
        else:
            key = hashlib.md5(pickle.dumps(identifier)).hexdigest()
        return f"dde:{prefix}:{key}"
    
    def get(self, prefix: str, identifier: Any, default: Any = None) -> Any:
        """Get value from cache."""
        key = self._generate_key(prefix, identifier)
        
        if self.redis_client:
            try:
                value = self.redis_client.get(key)
                if value:
                    return pickle.loads(value)
            except Exception:
                pass
        else:
            # In-memory fallback
            if key in self.in_memory_cache:
                return self.in_memory_cache[key]['value']
        
        return default
    
    def set(self, prefix: str, identifier: Any, value: Any, ttl_seconds: int = 3600):
        """Set value in cache with TTL."""
        key = self._generate_key(prefix, identifier)
        
        if self.redis_client:
            try:
                serialized = pickle.dumps(value)
                self.redis_client.setex(key, ttl_seconds, serialized)
            except Exception:
                pass
        else:
            # In-memory fallback
            self.in_memory_cache[key] = {
                'value': value,
                'ttl': ttl_seconds
            }
    
    def delete(self, prefix: str, identifier: Any):
        """Delete value from cache."""
        key = self._generate_key(prefix, identifier)
        
        if self.redis_client:
            try:
                self.redis_client.delete(key)
            except Exception:
                pass
        else:
            # In-memory fallback
            self.in_memory_cache.pop(key, None)
    
    def clear_pattern(self, pattern: str):
        """Clear all keys matching pattern."""
        if self.redis_client:
            try:
                for key in self.redis_client.scan_iter(match=f"dde:{pattern}:*"):
                    self.redis_client.delete(key)
            except Exception:
                pass
        else:
            # In-memory fallback
            keys_to_delete = [k for k in self.in_memory_cache.keys() if k.startswith(f"dde:{pattern}:")]
            for key in keys_to_delete:
                self.in_memory_cache.pop(key, None)
    
    def clear_all(self):
        """Clear all cache."""
        if self.redis_client:
            try:
                for key in self.redis_client.scan_iter(match="dde:*"):
                    self.redis_client.delete(key)
            except Exception:
                pass
        else:
            self.in_memory_cache.clear()
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        if self.redis_client:
            try:
                info = self.redis_client.info()
                return {
                    "connected": True,
                    "used_memory": info.get("used_memory_human", "N/A"),
                    "total_keys": len(list(self.redis_client.scan_iter(match="dde:*"))),
                    "hit_rate": info.get("keyspace_hits", 0) / max(1, info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0))
                }
            except Exception as e:
                return {"connected": False, "error": str(e)}
        else:
            return {
                "connected": False,
                "mode": "in-memory",
                "total_keys": len(self.in_memory_cache)
            }

# Global cache instance
cache = CacheManager()

# Decorator for function result caching
def cached(prefix: str, ttl_seconds: int = 3600):
    """Decorator to cache function results."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Generate cache key from function arguments
            cache_key = {
                "func": func.__name__,
                "args": args,
                "kwargs": kwargs
            }
            
            # Try to get from cache
            result = cache.get(prefix, cache_key)
            if result is not None:
                return result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache.set(prefix, cache_key, result, ttl_seconds)
            return result
        
        return wrapper
    return decorator
