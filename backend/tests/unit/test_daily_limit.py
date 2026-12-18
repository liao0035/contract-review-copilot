from datetime import datetime, timezone

from app.core.daily_limit import DailyLimit


class Clock:
    """A settable UTC time, shown in whatever zone the limit asks for."""

    def __init__(self, utc: datetime):
        self.utc = utc

    def __call__(self, zone):
        return self.utc.astimezone(zone)


def _utc(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


def test_allows_up_to_the_limit_then_refuses():
    limit = DailyLimit(2, "America/Toronto", Clock(_utc(18, 15)))

    assert [limit.try_acquire() for _ in range(4)] == [True, True, False, False]


def test_the_day_changes_at_midnight_in_toronto_not_in_utc():
    # December: Toronto is UTC-5, so its midnight is 05:00 UTC.
    clock = Clock(_utc(19, 4, 59))  # 23:59 on the 18th in Toronto
    limit = DailyLimit(1, "America/Toronto", clock)
    assert limit.try_acquire() is True

    clock.utc = _utc(19, 4, 59)  # still the 18th: no analyses left
    assert limit.try_acquire() is False

    clock.utc = _utc(19, 5)  # 00:00 on the 19th: a new day
    assert limit.try_acquire() is True
    assert limit.try_acquire() is False
