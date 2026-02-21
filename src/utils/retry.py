"""Exponential backoff retry decorator (Constitution Principle VI)."""
import logging
import time
from functools import wraps

logger = logging.getLogger(__name__)

TRANSIENT_ERRORS = (ConnectionError, TimeoutError, OSError)


def with_retry(max_attempts: int = 3, base_delay: float = 1, max_delay: float = 60):
    """Retry a function with exponential backoff on transient errors.

    Parameters
    ----------
    max_attempts : int
        Maximum number of attempts before re-raising the exception.
    base_delay : float
        Initial wait time in seconds (doubles each attempt).
    max_delay : float
        Upper cap on wait time in seconds.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except TRANSIENT_ERRORS as exc:
                    if attempt == max_attempts - 1:
                        raise
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    logger.warning(
                        "Attempt %d/%d failed (%s: %s), retrying in %.0fs",
                        attempt + 1,
                        max_attempts,
                        type(exc).__name__,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
        return wrapper
    return decorator
