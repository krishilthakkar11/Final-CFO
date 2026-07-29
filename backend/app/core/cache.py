import time
import threading
import functools
from typing import Any, Dict, Set, Tuple, Callable

class CFOInflightCache:
    def __init__(self, default_ttl: int | None = None):
        self.default_ttl = default_ttl
        self._store: Dict[str, Tuple[float | None, Any]] = {}
        self._company_index: Dict[str, Set[str]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            exp_time, value = entry
            if exp_time is not None and time.time() > exp_time:
                # Expired key cleanup
                del self._store[key]
                return None
            return value

    def set(self, key: str, company_id: str, value: Any, ttl_seconds: int | None = None):
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        exp_time = time.time() + ttl if ttl is not None else None
        with self._lock:
            self._store[key] = (exp_time, value)
            if company_id:
                if company_id not in self._company_index:
                    self._company_index[company_id] = set()
                self._company_index[company_id].add(key)

    def invalidate_company(self, company_id: str) -> int:
        """
        Purges ALL compound cache keys across every date range and endpoint associated with company_id.
        """
        with self._lock:
            keys_to_purge = self._company_index.pop(company_id, set())
            purged_count = 0
            for k in keys_to_purge:
                if k in self._store:
                    del self._store[k]
                    purged_count += 1
            return purged_count

    def clear_all(self):
        with self._lock:
            self._store.clear()
            self._company_index.clear()

cfo_cache = CFOInflightCache()

import inspect

def cache_response(ttl_seconds: int | None = None):
    """
    Decorator for FastAPI endpoint functions.
    Constructs a compound key `cfo_cache:{company_id}:{path}:{params}` and caches response JSON.
    """
    def decorator(func: Callable):
        sig = inspect.signature(func)
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            bound = sig.bind_partial(*args, **kwargs)
            bound.apply_defaults()
            bound_args = bound.arguments

            company_id = bound_args.get("company_id")
            if not company_id:
                return func(*args, **kwargs)

            func_name = func.__name__
            param_items = [
                f"{k}={v}" for k, v in sorted(bound_args.items()) 
                if k not in ("db", "current_user") and v is not None
            ]
            param_str = "&".join(param_items)
            cache_key = f"cfo_cache:{company_id}:{func_name}:{param_str}"

            cached_val = cfo_cache.get(cache_key)
            if cached_val is not None:
                return cached_val

            result = func(*args, **kwargs)
            cfo_cache.set(cache_key, str(company_id), result, ttl_seconds=ttl_seconds)
            return result
        return wrapper
    return decorator
