"""REST endpoints. Handlers stay thin: parse -> call a service -> wrap in the response envelope."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from typing import Any

from flask import Blueprint, current_app, request

from ..errors import BadRequest, Forbidden
from ..progress import summarize, validate_client_id
from ..responses import success

api = Blueprint("api", __name__, url_prefix="/api")


def _svc():
    return current_app.extensions["tdai"]


def _enforce_unlocked(day) -> None:
    """The one unlock gate. Lesson content and progress writes both go through here."""
    svc = _svc()
    if not svc.calendar.is_unlocked(day):
        raise Forbidden(
            f"day {day.id} is locked until {svc.calendar.unlock_at(day).isoformat()}",
            code="LESSON_LOCKED",
            details={"day_id": day.id, "unlocks_at": svc.calendar.unlock_at(day).isoformat()},
        )


def _json_body() -> dict[str, Any]:
    if request.mimetype != "application/json":
        raise BadRequest("Content-Type must be application/json", code="UNSUPPORTED_MEDIA_TYPE", status=415)
    try:
        body = json.loads(request.get_data(as_text=True) or "")
    except (ValueError, UnicodeDecodeError):
        raise BadRequest("request body is not valid JSON", code="MALFORMED_JSON") from None
    if not isinstance(body, dict):
        raise BadRequest("request body must be a JSON object", code="INVALID_BODY")
    return body


def _day_id_from_body(body: dict):
    day_id = body.get("day_id")
    if "day_id" not in body:
        raise BadRequest("'day_id' is required", code="VALIDATION_ERROR", details={"field": "day_id"})
    if isinstance(day_id, bool) or not isinstance(day_id, int):
        raise BadRequest("'day_id' must be an integer", code="VALIDATION_ERROR", details={"field": "day_id"})
    return _svc().calendar.get_by_int(day_id)


@api.get("/health")
def health():
    svc = _svc()
    now = svc.clock.now()
    return success({
        "status": "ok",
        "service": "12-days-of-ai",
        "timezone": svc.config.timezone,
        "server_time": now.isoformat(),
        "simulated_clock": svc.config.simulated_date is not None,
        "experiment_runner_enabled": svc.config.enable_experiment_runner,
        "calendar_days": len(svc.calendar),
    })


@api.get("/days")
def list_days():
    cal = _svc().calendar
    days = [cal.serialize(d) for d in cal.all()]
    return success(days, meta={"total": len(days), "unlocked": sum(d["unlocked"] for d in days)})


@api.get("/days/<day_id>")
def get_day(day_id: str):
    svc = _svc()
    day = svc.calendar.get(day_id)  # metadata is public; lesson content is not
    return success(svc.calendar.serialize(day))


@api.get("/days/<day_id>/lesson")
def get_lesson(day_id: str):
    svc = _svc()
    day = svc.calendar.get(day_id)
    _enforce_unlocked(day)
    return success({"day": svc.calendar.serialize(day), "lesson": svc.lessons.load(day)})


@api.post("/days/<day_id>/run")
def run_day_experiment(day_id: str):
    """Execute the shipped Build-It Python experiment when explicitly enabled (disabled in public prod)."""
    svc = _svc()
    if not svc.config.enable_experiment_runner:
        raise Forbidden(
            "Live server-side experiment execution is disabled in this environment. Copy the code or run it locally.",
            code="EXPERIMENT_RUNNER_DISABLED",
        )
    day = svc.calendar.get(day_id)
    _enforce_unlocked(day)
    script_path = svc.lessons.code_path(day)
    started = time.perf_counter()
    timed_out = False
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(script_path.parent),
            capture_output=True,
            text=True,
            timeout=10,
        )
        exit_code = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = -1
        stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        stderr = "Execution timed out after 10 seconds."
    duration_ms = round((time.perf_counter() - started) * 1000)
    return success({
        "day_id": day.id,
        "filename": script_path.name,
        "exit_code": exit_code,
        "stdout": stdout,
        "stderr": stderr,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
    })


@api.get("/progress")
def get_progress():
    svc = _svc()
    client_id = validate_client_id(request.headers.get("X-Client-Id"))
    return success(summarize(client_id, svc.progress.get(client_id), svc.calendar))


def _complete(kind: str):
    svc = _svc()
    client_id = validate_client_id(request.headers.get("X-Client-Id"))
    day = _day_id_from_body(_json_body())
    _enforce_unlocked(day)
    created, completed_at = svc.progress.mark(client_id, kind, day.id)
    payload = {
        "day_id": day.id,
        "type": "lesson" if kind == "lessons" else "challenge",
        "completed_at": completed_at,
        "already_completed": not created,
        "progress": summarize(client_id, svc.progress.get(client_id), svc.calendar),
    }
    return success(payload, status=201 if created else 200)


@api.post("/progress/complete")
def complete_lesson():
    return _complete("lessons")


@api.post("/progress/challenge")
def complete_challenge():
    return _complete("challenges")
