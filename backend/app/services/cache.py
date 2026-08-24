import json
import redis
from typing import Any, Optional

# Redis Connection
REDIS_URL = "redis://localhost:6379/0"

try:
    redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    # Ping to check if Redis is actually up
    redis_client.ping()
except redis.ConnectionError:
    print("Warning: Redis is not running. Caching will be disabled/stubbed.")
    redis_client = None

def _get_key(key: str) -> Optional[Any]:
    if not redis_client:
        return None
    try:
        val = redis_client.get(key)
        return json.loads(val) if val else None
    except redis.ConnectionError:
        return None

def _set_key(key: str, value: Any, ttl_seconds: int = 3600):
    if not redis_client:
        return
    try:
        redis_client.setex(key, ttl_seconds, json.dumps(value))
    except redis.ConnectionError:
        pass

def get_cached_prediction(issue_id: str, model_version: str) -> Optional[dict]:
    return _get_key(f"prediction:issue:{issue_id}:model:{model_version}")

def set_cached_prediction(issue_id: str, model_version: str, prediction: dict):
    _set_key(f"prediction:issue:{issue_id}:model:{model_version}", prediction, ttl_seconds=3600)

def invalidate_issue_cache(issue_id: str):
    """
    Invalidates predictions when new events occur.
    In a real app, this would use SCAN to find keys, but for now we'll delete common patterns
    if we tracked active versions. Alternatively, rely on TTL.
    """
    if not redis_client:
        return
    try:
        # Simplistic invalidation for all model versions for an issue
        for key in redis_client.scan_iter(f"prediction:issue:{issue_id}:model:*"):
            redis_client.delete(key)
    except redis.ConnectionError:
        pass

def get_cached_dashboard_summary() -> Optional[dict]:
    return _get_key("analytics:dashboard_summary")

def set_cached_dashboard_summary(summary: dict):
    _set_key("analytics:dashboard_summary", summary, ttl_seconds=300) # 5 minutes

def get_cached_bottlenecks() -> Optional[list]:
    return _get_key("analytics:bottlenecks")

def set_cached_bottlenecks(bottlenecks: list):
    _set_key("analytics:bottlenecks", bottlenecks, ttl_seconds=3600) # 1 hour

def get_cached_resolution_times() -> Optional[list]:
    return _get_key("analytics:resolution_times")

def set_cached_resolution_times(stats: list):
    _set_key("analytics:resolution_times", stats, ttl_seconds=3600)
