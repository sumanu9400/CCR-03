"""
retry_manager.py — Exponential Backoff Retry Manager
"""

import asyncio
import logging
import time
from typing import Callable, Any

logger = logging.getLogger("ccr.retry")


class RetryManager:
    """
    Manages retry logic with exponential backoff for URL fetching.
    
    Backoff sequence: 1s → 2s → 4s (for 3 retries)
    """

    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self._retry_counts: dict[str, int] = {}
        self._failed: dict[str, str] = {}

    def should_retry(self, url: str, attempt: int) -> bool:
        return attempt < self.max_retries

    def get_delay(self, attempt: int) -> float:
        """Exponential backoff: base * 2^attempt"""
        return self.base_delay * (2 ** attempt)

    def mark_failed(self, url: str, reason: str):
        self._failed[url] = reason
        logger.warning(f"Permanently failed: {url} | Reason: {reason}")

    def get_failed(self) -> dict:
        return self._failed

    async def execute_with_retry(
        self,
        url: str,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute an async function with retry logic.
        Returns result on success, None on permanent failure.
        """
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                result = await func(*args, **kwargs)
                if attempt > 0:
                    logger.info(f"Retry {attempt} succeeded for: {url}")
                self._retry_counts[url] = attempt
                return result
            except Exception as e:
                last_error = e
                if self.should_retry(url, attempt):
                    delay = self.get_delay(attempt)
                    logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries} failed for {url} "
                        f"| Error: {e} | Retrying in {delay:.1f}s"
                    )
                    await asyncio.sleep(delay)
                else:
                    self.mark_failed(url, str(last_error))
                    return None

        self.mark_failed(url, str(last_error))
        return None

    def get_stats(self) -> dict:
        return {
            "total_retried": len(self._retry_counts),
            "permanently_failed": len(self._failed),
            "retry_counts": self._retry_counts,
        }
