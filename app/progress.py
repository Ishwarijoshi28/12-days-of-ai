"""Progress persistence (JSON file, atomic writes) and summary computation. No authentication: clients are
identified by an opaque, self-chosen id sent in the X-Client-Id header."""
from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import tempfile
import threading
from pathlib import Path

from .calendar_service import CalendarService
from .clock import Clock
from .errors import ApiError, BadRequest

try:  # cross-process lock on POSIX; threads are always covered by the in-process lock
    import fcntl
except ImportError:  # pragma: no cover (Windows)
    fcntl = None

log = logging.getLogger(__name__)
KINDS = ("lessons", "challenges")
CLIENT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
DEFAULT_CLIENT_ID = "default"


def validate_client_id(value: str | None) -> str:
    if value is None or value == "":
        return DEFAULT_CLIENT_ID
    if not CLIENT_ID_RE.fullmatch(value):
        raise BadRequest("X-Client-Id must be 1-64 characters of letters, digits, '_' or '-'", code="INVALID_CLIENT_ID")
    return value


class ProgressStore:
    def __init__(self, path: Path, clock: Clock):
        self._path = Path(path)
        self._clock = clock
        self._thread_lock = threading.Lock()

    @contextlib.contextmanager
    def _locked(self):
        with self._thread_lock:
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                lock_file = open(self._path.with_suffix(".lock"), "a") if fcntl else None
            except OSError as exc:
                log.error("progress storage unavailable: %s", exc)
                raise ApiError("progress storage is unavailable", code="STORAGE_UNAVAILABLE", status=503) from exc
            try:
                if lock_file:
                    fcntl.flock(lock_file, fcntl.LOCK_EX)
                yield
            finally:
                if lock_file:
                    lock_file.close()  # releases the flock

    def _read(self) -> dict:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("clients"), dict):
                raise ValueError("unexpected structure")
            return data
        except FileNotFoundError:
            return {"version": 1, "clients": {}}
        except (ValueError, OSError) as exc:  # corrupt: keep the evidence, start clean
            backup = self._path.with_name(f"{self._path.name}.corrupt-{self._clock.now():%Y%m%dT%H%M%S}")
            log.error("progress file unreadable (%s); moved to %s", exc, backup.name)
            with contextlib.suppress(OSError):
                os.replace(self._path, backup)
            return {"version": 1, "clients": {}}

    def _write(self, data: dict) -> None:
        fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".progress-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self._path)
        except OSError as exc:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            log.error("could not write progress: %s", exc)
            raise ApiError("progress could not be saved", code="STORAGE_UNAVAILABLE", status=503) from exc

    @staticmethod
    def _record(data: dict, client_id: str) -> dict:
        rec = data["clients"].setdefault(client_id, {})
        for kind in KINDS:
            rec.setdefault(kind, {})
        return rec

    def get(self, client_id: str) -> dict:
        with self._locked():
            return self._record(self._read(), client_id)

    def mark(self, client_id: str, kind: str, day_id: int) -> tuple[bool, str]:
        """Record completion once. Returns (created, completed_at_iso); repeat calls return the original time."""
        assert kind in KINDS
        with self._locked():
            data = self._read()
            bucket = self._record(data, client_id)[kind]
            key = str(day_id)
            if key in bucket:
                return False, bucket[key]
            bucket[key] = self._clock.now().isoformat()
            self._write(data)
            return True, bucket[key]


def summarize(client_id: str, record: dict, calendar: CalendarService) -> dict:
    days = calendar.all()
    total = len(days)
    lessons, challenges = record["lessons"], record["challenges"]
    done_l = sorted(int(k) for k in lessons)
    done_c = sorted(int(k) for k in challenges)

    def pct(n: int, d: int) -> float:
        return round(100 * n / d, 1) if d else 0.0

    return {
        "client_id": client_id,
        "total_days": total,
        "lessons_completed": done_l,
        "challenges_completed": done_c,
        "lessons_completed_count": len(done_l),
        "challenges_completed_count": len(done_c),
        "lessons_percent": pct(len(done_l), total),
        "challenges_percent": pct(len(done_c), total),
        "overall_percent": pct(len(done_l) + len(done_c), 2 * total),
        "days": [
            {
                "day_id": d.id,
                "unlocked": calendar.is_unlocked(d),
                "lesson_completed_at": lessons.get(str(d.id)),
                "challenge_completed_at": challenges.get(str(d.id)),
            }
            for d in days
        ],
    }
