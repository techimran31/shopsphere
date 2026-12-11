"""Practical decorators for request logging, execution-time monitoring, and rate limiting."""

import functools
import logging
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict

from fastapi import Request

from app.exceptions.custom_exceptions import RateLimitException

logger = logging.getLogger("shopsphere.performance")


def monitor_execution_time(operation_name: str = ""):
    """Decorator that logs execution time of async service/router functions."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            label = operation_name or func.__name__
            start = time.perf_counter()
            try:
                result = await func(*args, **kwargs)
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.info(f"[PERF] {label} completed in {elapsed_ms:.2f}ms")
                return result
            except Exception as exc:
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.warning(f"[PERF] {label} failed after {elapsed_ms:.2f}ms: {exc}")
                raise

        return wrapper

    return decorator


def log_request(action: str):
    """Decorator that logs key business actions with context."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            logger.info(f"[ACTION] {action} invoked ({func.__name__})")
            return await func(*args, **kwargs)

        return wrapper

    return decorator


class InMemoryRateLimiter:
    """Sliding-window in-memory rate limiter for sensitive endpoints."""

    def __init__(self) -> None:
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise RateLimitException(
                f"Rate limit exceeded ({max_requests} requests per {window_seconds}s). Please wait."
            )
        bucket.append(now)


rate_limiter = InMemoryRateLimiter()


def rate_limit(max_requests: int = 10, window_seconds: int = 60):
    """FastAPI dependency factory for per-IP endpoint rate limiting."""

    async def dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        key = f"{request.url.path}:{client_ip}"
        rate_limiter.check(key, max_requests=max_requests, window_seconds=window_seconds)

    return dependency
