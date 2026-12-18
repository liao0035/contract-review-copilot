"""A cap on how many analyses the whole service runs per calendar day."""

import threading
from collections.abc import Callable
from datetime import date, datetime
from zoneinfo import ZoneInfo


class DailyLimit:
    """Counts analyses per day in one timezone; held in memory only.

    The count restarts from zero when the process restarts, so this is a
    guard against runaway use, not an exact quota.
    """

    def __init__(
        self,
        limit: int,
        timezone: str,
        clock: Callable[[ZoneInfo], datetime] = datetime.now,
    ):
        self.limit = limit
        self.timezone = timezone
        self._zone = ZoneInfo(timezone)
        self._clock = clock
        self._lock = threading.Lock()
        self._day: date | None = None
        self._count = 0

    def try_acquire(self) -> bool:
        """Use one of today's analyses; False when none are left."""
        with self._lock:
            today = self._clock(self._zone).date()
            if today != self._day:
                self._day = today
                self._count = 0
            if self._count >= self.limit:
                return False
            self._count += 1
            return True
