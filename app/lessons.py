"""Lesson loading and validation. Content is data (JSON + code files); this module is the only reader."""
from __future__ import annotations

import json
import logging
from pathlib import Path

from .calendar_service import CalendarDay
from .errors import ApiError, NotFound

log = logging.getLogger(__name__)

# The one definition of lesson structure. Add/reorder sections here; validation and API follow.
SECTIONS: tuple[tuple[str, str], ...] = (
    ("big_idea", "The Big Idea"),
    ("why_it_matters", "Why It Matters"),
    ("under_the_hood", "Under the Hood"),
    ("real_world_applications", "Real-World Applications"),
    ("build_it", "Build It"),
    ("break_it", "Break It"),
    ("challenge", "Challenge"),
    ("go_deeper", "Go Deeper"),
)
RESOURCE_KINDS = ("documentation", "paper", "article", "repository", "tool")


class LessonInvalid(Exception):
    """Content problem. Message is for logs/validation tooling, never shown to API clients."""


def _safe_join(base: Path, relative: str) -> Path:
    base = base.resolve()
    target = (base / relative).resolve()
    if base != target and base not in target.parents:
        raise LessonInvalid(f"path escapes content directory: {relative!r}")
    return target


def _nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_and_resolve(raw: object, day_id: int, base: Path) -> dict:
    """Validate the lesson JSON shape and inline referenced code files. Returns the API representation."""
    if not isinstance(raw, dict) or raw.get("day_id") != day_id:
        raise LessonInvalid(f"lesson must be an object with day_id == {day_id}")
    sections = raw.get("sections")
    keys = [s.get("key") if isinstance(s, dict) else None for s in sections] if isinstance(sections, list) else None
    if keys != [k for k, _ in SECTIONS]:
        raise LessonInvalid(f"sections must be exactly, in order: {[k for k, _ in SECTIONS]}")

    out = []
    for (key, title), section in zip(SECTIONS, sections):
        item = {"key": key, "title": title}
        if not _nonempty_str(section.get("body")):
            raise LessonInvalid(f"{key}: 'body' must be a non-empty string")
        item["body"] = section["body"]

        if key == "build_it":
            code = section.get("code")
            if not isinstance(code, dict) or not all(_nonempty_str(code.get(f)) for f in ("language", "file", "run")):
                raise LessonInvalid("build_it: 'code' needs language, file, run")
            source_path = _safe_join(base, code["file"])
            try:
                source = source_path.read_text(encoding="utf-8")
            except OSError as exc:
                raise LessonInvalid(f"build_it: cannot read code file {code['file']}: {exc}") from exc
            item["code"] = {"language": code["language"], "filename": source_path.name, "run": code["run"], "source": source}
            if section.get("expected_output") is not None:
                if not _nonempty_str(section["expected_output"]):
                    raise LessonInvalid("build_it: expected_output must be a non-empty string")
                item["expected_output"] = section["expected_output"]
        elif key == "challenge":
            criteria = section.get("acceptance_criteria")
            if not isinstance(criteria, list) or not criteria or not all(_nonempty_str(c) for c in criteria):
                raise LessonInvalid("challenge: acceptance_criteria must be a non-empty list of strings")
            item["acceptance_criteria"] = criteria
        elif key == "go_deeper":
            resources = section.get("resources")
            if not isinstance(resources, list) or not resources:
                raise LessonInvalid("go_deeper: resources must be a non-empty list")
            for r in resources:
                if not (isinstance(r, dict) and _nonempty_str(r.get("title")) and r.get("kind") in RESOURCE_KINDS
                        and isinstance(r.get("url"), str) and r["url"].startswith("https://")):
                    raise LessonInvalid(f"go_deeper: bad resource {r!r}")
            item["resources"] = resources
        out.append(item)
    return {"day_id": day_id, "sections": out}


class LessonRepository:
    def __init__(self, lessons_dir: Path):
        self._dir = Path(lessons_dir)
        self._cache: dict[Path, tuple[tuple[int, ...], dict]] = {}

    def load(self, day: CalendarDay) -> dict:
        """Return validated lesson content. Reloads automatically when files change on disk."""
        try:
            path = _safe_join(self._dir, day.lesson_file)
        except LessonInvalid as exc:
            log.error("day %s: %s", day.id, exc)
            raise ApiError("lesson content is misconfigured", code="LESSON_INVALID") from exc
        try:
            stamp = self._stamp(path)
        except FileNotFoundError:
            raise NotFound("lesson content has not been published yet", code="LESSON_UNAVAILABLE",
                           details={"day_id": day.id}) from None
        cached = self._cache.get(path)
        if cached and cached[0] == stamp:
            return cached[1]
        try:
            lesson = _validate_and_resolve(json.loads(path.read_text(encoding="utf-8")), day.id, self._dir)
        except (LessonInvalid, json.JSONDecodeError, OSError) as exc:
            log.error("day %s: invalid lesson content: %s", day.id, exc)
            raise ApiError("lesson content is invalid", code="LESSON_INVALID") from exc
        self._cache[path] = (stamp, lesson)
        return lesson

    def _stamp(self, path: Path) -> tuple[int, ...]:
        """mtimes of the lesson file and the code files (cheap change detection). Raises FileNotFoundError."""
        code_dir = self._dir / "code"
        files = [path, *sorted(code_dir.glob("*"))] if code_dir.is_dir() else [path]
        return tuple(f.stat().st_mtime_ns for f in files)

    def check(self, day: CalendarDay) -> str | None:
        """Return an error message if the lesson cannot be served, else None."""
        try:
            self.load(day)
        except ApiError as exc:
            return f"{exc.code}: {exc.message}"
        return None

    def code_path(self, day: CalendarDay) -> Path:
        """Return the validated local path to the lesson's Build-It Python script."""
        lesson = self.load(day)
        build_it = next(s for s in lesson["sections"] if s["key"] == "build_it")
        return _safe_join(self._dir, f"code/{build_it['code']['filename']}")
