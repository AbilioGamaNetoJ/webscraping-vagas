"""Human-like delays and exponential backoff with cancellation support."""
from __future__ import annotations

import random
import threading
import time
from typing import Callable


def delay_humano(
    min_s: float = 2.0,
    max_s: float = 5.0,
    cancel_event: threading.Event | None = None,
    on_log: Callable[[str], None] | None = None,
) -> bool:
    """Sleep for a random interval, returning False if cancelled early."""
    wait = random.uniform(min_s, max_s)
    if cancel_event is not None:
        cancelled = cancel_event.wait(timeout=wait)
        return not cancelled
    time.sleep(wait)
    return True


def exponential_backoff(
    attempt: int,
    base: int = 2,
    max_wait: int = 60,
    cancel_event: threading.Event | None = None,
) -> bool:
    """Backoff after HTTP 429/503. Returns False if cancelled."""
    wait = min(base**attempt, max_wait) + random.uniform(0, 1)
    if cancel_event is not None:
        return not cancel_event.wait(timeout=wait)
    time.sleep(wait)
    return True
