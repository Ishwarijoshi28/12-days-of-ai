"""Time source. Injected everywhere so date-based unlocking is testable and previewable."""
from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo


class Clock:
    def __init__(self, tz: ZoneInfo):
        self.tz = tz

    def now(self) -> datetime:
        return datetime.now(self.tz)


class FixedClock(Clock):
    """A settable clock: used by tests and by the SIMULATED_DATE preview switch."""

    def __init__(self, tz: ZoneInfo, moment: datetime):
        super().__init__(tz)
        self.set(moment)

    def set(self, moment: datetime) -> None:
        self._moment = moment.astimezone(self.tz) if moment.tzinfo else moment.replace(tzinfo=self.tz)

    def now(self) -> datetime:
        return self._moment

    @classmethod
    def on_date(cls, tz: ZoneInfo, day: date) -> "FixedClock":
        return cls(tz, datetime.combine(day, time(12, 0), tzinfo=tz))
