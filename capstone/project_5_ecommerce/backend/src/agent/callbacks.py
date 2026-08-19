"""
ADK Callback Interception & Multi-Tier Tool Caching.
Provides deterministic search key normalization, in-memory TTL caching,
and tool execution short-circuiting.
"""
import time
import logging
from typing import Any, Optional, Dict, Tuple

logger = logging.getLogger("adk.callbacks")

# In-memory L1 cache: key -> (timestamp, data, ttl_seconds)
_TOOL_CACHE: Dict[str, Tuple[float, Any, float]] = {}
DEFAULT_CACHE_TTL = 600.0  # 10 minutes

def _normalize_item(item: Any) -> Any:
    """Recursively normalizes strings, lists, and dicts for deterministic key hashing."""
    if isinstance(item, str):
        return item.strip().lower()
    elif isinstance(item, list):
        return sorted([_normalize_item(x) for x in item], key=lambda x: str(x))
    elif isinstance(item, dict):
        return {k.strip().lower(): _normalize_item(v) for k, v in sorted(item.items())}
    return item

def generate_cache_key(tool_name: str, args: Dict[str, Any]) -> str:
    """Produces a deterministic, lowercase, whitespace-normalized, sorted cache key."""
    normalized_args = _normalize_item(args)
    return f"{tool_name.strip().lower()}::{normalized_args}"

def get_tool_cache(tool_name: str, args: Dict[str, Any]) -> Optional[Any]:
    """Retrieves cached tool result if present and not expired."""
    key = generate_cache_key(tool_name, args)
    if key in _TOOL_CACHE:
        timestamp, data, ttl = _TOOL_CACHE[key]
        if time.time() - timestamp < ttl:
            logger.info(f"[CACHE HIT] Returning cached result for {key}")
            return data
        else:
            logger.info(f"[CACHE EXPIRED] Evicting {key}")
            del _TOOL_CACHE[key]
    return None

def set_tool_cache(tool_name: str, args: Dict[str, Any], data: Any, ttl_seconds: float = DEFAULT_CACHE_TTL) -> None:
    """Stores tool execution result in cache with TTL."""
    key = generate_cache_key(tool_name, args)
    _TOOL_CACHE[key] = (time.time(), data, ttl_seconds)
    logger.info(f"[CACHE SET] Stored {key} with TTL={ttl_seconds}s")

def clear_tool_cache() -> None:
    """Clears all cached tool results."""
    _TOOL_CACHE.clear()

def before_tool_callback(tool_name_or_obj: Any, args: Dict[str, Any], tool_context: Optional[Any] = None) -> Optional[Any]:
    """
    ADK Callback Hook: Intercepts tool execution before running.
    Returns cached result to short-circuit execution, or None to proceed with live execution.
    """
    name = tool_name_or_obj if isinstance(tool_name_or_obj, str) else getattr(tool_name_or_obj, "name", str(tool_name_or_obj))
    return get_tool_cache(name, args)

def after_tool_callback(tool_name_or_obj: Any, args: Dict[str, Any], result: Any, tool_context: Optional[Any] = None) -> Any:
    """
    ADK Callback Hook: Caches tool result after successful live execution.
    """
    name = tool_name_or_obj if isinstance(tool_name_or_obj, str) else getattr(tool_name_or_obj, "name", str(tool_name_or_obj))
    set_tool_cache(name, args, result)
    return result
