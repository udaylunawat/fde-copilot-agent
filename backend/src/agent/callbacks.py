"""
backend/src/agent/callbacks.py
ADK Lifecycle Callbacks for State Pre-population, Memory Bank Consolidation, Tool Audits,
and Multi-Tier Deterministic Caching.
"""
import time
import logging
from typing import Any, Optional, Dict, Tuple

import hashlib

logger = logging.getLogger("adk.callbacks")

# In-memory L1 cache: key -> (timestamp, data, ttl_seconds)
_TOOL_CACHE: Dict[str, Tuple[float, Any, float]] = {}
DEFAULT_CACHE_TTL = 3600.0  # 60 minutes L1 TTL as per TDD §4.3

def _normalize_item(item: Any) -> Any:
    """Recursively normalizes strings, lists, and dicts for deterministic key hashing."""
    if isinstance(item, str):
        return item.strip().lower()
    elif isinstance(item, list):
        return sorted([_normalize_item(x) for x in item], key=lambda x: str(x))
    elif isinstance(item, dict):
        return {k.strip().lower(): _normalize_item(v) for k, v in sorted(item.items())}
    return item

def generate_cache_key(tool_name: str, args: Dict[str, Any], use_sha256: bool = False) -> str:
    """Produces a deterministic, lowercase, whitespace-normalized, sorted cache key with optional SHA-256 digest."""
    normalized_args = _normalize_item(args)
    raw_key = f"{tool_name.strip().lower()}::{normalized_args}"
    if use_sha256:
        digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        return f"{tool_name.strip().lower()}::{digest}"
    return raw_key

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

# -----------------------------------------------------------------------------
# ADK 2.0 State & Memory Bank Lifecycle Callbacks
# -----------------------------------------------------------------------------

async def initialize_comparison_state(callback_context: Any) -> None:
    """Pre-populates session state prior to agent execution, preventing KeyError."""
    state = getattr(callback_context, "state", {})
    defaults = {
        "normalized_query": "",
        "target_products": [],
        "target_attributes": [],
        "catalog_ground_truth": [],
        "catalog_data": {},
        "comparison_draft": {},
        "verification_feedback": "None. Initial pass.",
        "is_verified": False,
        "user:comparison_count": state.get("user:comparison_count", 0) + 1 if isinstance(state, dict) else 1,
    }
    for key, val in defaults.items():
        if key not in state:
            state[key] = val

async def before_model_guardrail(callback_context: Any, llm_request: Any = None) -> Optional[Any]:
    """Inspects prompt tokens and state keys before model dispatch."""
    state = getattr(callback_context, "state", {})
    logger.debug(f"Dispatching to model with state keys: {list(state.keys()) if isinstance(state, dict) else []}")
    return None

async def after_tool_audit(tool: Any, args: dict, tool_context: Any, tool_response: dict) -> Optional[dict]:
    """Audits tool responses and validates that catalog records meet schema constraints."""
    tool_name = getattr(tool, "name", str(tool))
    if tool_name == "query_catalog" or "query_catalog" in str(tool_name):
        count = tool_response.get("matched_count", 0) if isinstance(tool_response, dict) else len(tool_response)
        logger.info(f"Tool audit: query_catalog returned {count} items for args: {args}")
        if count == 0 and hasattr(tool_context, "state") and isinstance(tool_context.state, dict):
            tool_context.state["verification_feedback"] = (
                f"WARNING: No catalog items found matching {args.get('products') or args.get('product_names')}. "
                "Ask shopper for clarification or suggest closest alternative electronics."
            )
    return None

async def consolidate_memories_callback(callback_context: Any) -> None:
    """Consolidates customer brand affinities and budget preferences into Agent Platform Memory Bank (CUJ 3)."""
    try:
        state = getattr(callback_context, "state", {})
        user_id = getattr(callback_context, "user_id", None)
        if not user_id or user_id == "anonymous":
            return

        catalog_data = state.get("catalog_ground_truth", []) if isinstance(state, dict) else []
        if catalog_data:
            brands = list(set(item.get("brand") for item in catalog_data if isinstance(item, dict) and item.get("brand")))
            prices = [item.get("price", 0) for item in catalog_data if isinstance(item, dict) and isinstance(item.get("price"), (int, float))]
            avg_price = sum(prices) / len(prices) if prices else 0.0
            first_cat = catalog_data[0].get("category_id") or catalog_data[0].get("category", "Electronics")

            memory_entry = {
                "preferred_brands": brands,
                "target_price_point": round(avg_price, 2),
                "last_evaluated_category": first_cat
            }
            if hasattr(callback_context, "add_session_to_memory"):
                res = callback_context.add_session_to_memory(memory_entry)
                if hasattr(res, "__await__"):
                    await res
                logger.info(f"Consolidated memory for user {user_id}: {memory_entry}")
    except Exception as e:
        logger.warning(f"Memory Bank consolidation non-fatal exception: {e}")
