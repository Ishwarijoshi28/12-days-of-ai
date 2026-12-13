"""Validate the calendar and every lesson file without starting the server.

    python tools/validate_content.py        # exit code 0 = all good, 1 = problems found
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from zoneinfo import ZoneInfo  # noqa: E402

from app.calendar_service import CalendarConfigError, CalendarService  # noqa: E402
from app.clock import Clock  # noqa: E402
from app.config import Config  # noqa: E402
from app.lessons import LessonRepository  # noqa: E402


def main() -> int:
    cfg = Config.from_env()
    try:
        calendar = CalendarService.from_file(cfg.calendar_file, Clock(ZoneInfo(cfg.timezone)))
    except CalendarConfigError as exc:
        print(f"calendar: {exc}")
        return 1
    repo = LessonRepository(cfg.lessons_dir)
    problems = 0
    for day in calendar.all():
        problem = repo.check(day)
        print(f"day {day.id:>2} {day.title:<36} {'OK' if problem is None else 'FAIL ' + problem}")
        problems += problem is not None
    print(f"\n{len(calendar) - problems}/{len(calendar)} lessons valid")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
