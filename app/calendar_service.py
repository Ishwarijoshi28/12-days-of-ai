"""Calendar loading, validation and date-based unlock logic."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path

from .clock import Clock
from .errors import BadRequest, NotFound

DIFFICULTIES = ("beginner", "intermediate", "advanced")


class CalendarConfigError(RuntimeError):
    """The calendar file is missing or invalid. Raised at startup so we fail fast."""


@dataclass(frozen=True)
class CalendarDay:
    id: int
    date: date
    title: str
    description: str
    difficulty: str
    lesson_file: str


class CalendarService:
    def __init__(self, days: list[CalendarDay], clock: Clock, enforce_locks: bool = False):
        self._days = {d.id: d for d in sorted(days, key=lambda d: d.date)}
        self._clock = clock
        self._enforce_locks = enforce_locks

    # ---- loading -------------------------------------------------------
    @classmethod
    def from_file(cls, path: Path, clock: Clock, enforce_locks: bool = False) -> "CalendarService":
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CalendarConfigError(f"calendar file not found: {path}") from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise CalendarConfigError(f"calendar file unreadable: {exc}") from exc
        items = raw.get("days") if isinstance(raw, dict) else None
        if not isinstance(items, list) or not items:
            raise CalendarConfigError("calendar file must contain a non-empty 'days' list")

        days, seen_ids, seen_dates = [], set(), set()
        for index, item in enumerate(items):
            where = f"days[{index}]"
            try:
                day = CalendarDay(
                    id=_require(item, "id", int, where),
                    date=date.fromisoformat(_require(item, "date", str, where)),
                    title=_require(item, "title", str, where),
                    description=_require(item, "description", str, where),
                    difficulty=_require(item, "difficulty", str, where),
                    lesson_file=_require(item, "lesson_file", str, where),
                )
            except ValueError as exc:
                raise CalendarConfigError(f"{where}: invalid date ({exc})") from exc
            if day.difficulty not in DIFFICULTIES:
                raise CalendarConfigError(f"{where}: difficulty must be one of {DIFFICULTIES}")
            if day.id in seen_ids or day.date in seen_dates:
                raise CalendarConfigError(f"{where}: duplicate id or date")
            seen_ids.add(day.id)
            seen_dates.add(day.date)
            days.append(day)
        return cls(days, clock, enforce_locks=enforce_locks)

    # ---- queries -------------------------------------------------------
    def all(self) -> list[CalendarDay]:
        return list(self._days.values())

    def __len__(self) -> int:
        return len(self._days)

    def get(self, raw_id: str) -> CalendarDay:
        """Resolve a path segment to a day. Malformed -> 400, well-formed but unknown -> 404."""
        if not (raw_id.isascii() and raw_id.isdigit()):
            raise BadRequest("day_id must be a positive integer", code="INVALID_DAY_ID", details={"day_id": raw_id})
        return self.get_by_int(int(raw_id))

    def get_by_int(self, day_id: int) -> CalendarDay:
        day = self._days.get(day_id)
        if day is None:
            raise NotFound(f"no calendar day with id {day_id}", code="DAY_NOT_FOUND", details={"day_id": day_id})
        return day

    def unlock_at(self, day: CalendarDay) -> datetime:
        """Days unlock at 00:00 on their date in the configured timezone."""
        return datetime.combine(day.date, time(0, 0), tzinfo=self._clock.tz)

    def is_unlocked(self, day: CalendarDay) -> bool:
        if not self._enforce_locks:
            return True
        return self._clock.now() >= self.unlock_at(day)

    def serialize(self, day: CalendarDay) -> dict:
        unlocked = self.is_unlocked(day)
        return {
            "id": day.id,
            "date": day.date.isoformat(),
            "title": day.title,
            "description": day.description,
            "difficulty": day.difficulty,
            "unlocked": unlocked,
            "status": "unlocked" if unlocked else "locked",
            "unlocks_at": self.unlock_at(day).isoformat(),
        }


def _require(item: object, key: str, typ: type, where: str):
    if not isinstance(item, dict) or key not in item:
        raise CalendarConfigError(f"{where}: missing '{key}'")
    value = item[key]
    if isinstance(value, bool) or not isinstance(value, typ) or (typ is str and not value.strip()):
        raise CalendarConfigError(f"{where}: '{key}' must be a non-empty {typ.__name__}")
    return value
