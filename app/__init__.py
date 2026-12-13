"""Application factory."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask, request
from werkzeug.exceptions import HTTPException

from .calendar_service import CalendarService
from .clock import Clock, FixedClock
from .config import Config, ConfigError
from .errors import ApiError
from .lessons import LessonRepository
from .progress import ProgressStore
from .responses import failure
from .routes import api

log = logging.getLogger(__name__)

HTTP_ERROR_CODES = {404: "ROUTE_NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "PAYLOAD_TOO_LARGE", 415: "UNSUPPORTED_MEDIA_TYPE"}


@dataclass
class Services:
    config: Config
    clock: Clock
    calendar: CalendarService
    lessons: LessonRepository
    progress: ProgressStore


def create_app(config: Config | None = None, clock: Clock | None = None) -> Flask:
    config = config or Config()
    try:
        tz = ZoneInfo(config.timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ConfigError(f"unknown timezone {config.timezone!r}") from exc
    if clock is None:
        clock = FixedClock.on_date(tz, config.simulated_date) if config.simulated_date else Clock(tz)

    calendar = CalendarService.from_file(config.calendar_file, clock, enforce_locks=config.enforce_date_locks)  # fails fast if broken
    services = Services(config, clock, calendar, LessonRepository(config.lessons_dir), ProgressStore(config.progress_file, clock))

    app = Flask(__name__)
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    app.url_map.strict_slashes = False
    app.config["MAX_CONTENT_LENGTH"] = config.max_body_bytes
    app.extensions["tdai"] = services
    app.register_blueprint(api)
    _register_error_handlers(app)
    _register_cors(app, config)

    for day in calendar.all():  # warn early about content problems; do not crash the API
        problem = services.lessons.check(day)
        if problem:
            log.warning("day %s lesson not servable: %s", day.id, problem)
    if config.simulated_date:
        log.warning("SIMULATED_DATE=%s is active - not for production", config.simulated_date)
    return app


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def _api_error(exc: ApiError):
        return failure(exc.code, exc.message, exc.status, exc.details)

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException):
        status = exc.code or 500
        body, _ = failure(HTTP_ERROR_CODES.get(status, f"HTTP_{status}"), exc.description or exc.name, status)
        if status == 405 and getattr(exc, "valid_methods", None):
            body.headers["Allow"] = ", ".join(exc.valid_methods)
        return body, status

    @app.errorhandler(Exception)
    def _unexpected(exc: Exception):
        log.exception("unhandled error on %s %s", request.method, request.path)
        return failure("INTERNAL_ERROR", "an unexpected error occurred", 500)


def _register_cors(app: Flask, config: Config) -> None:
    allow_all = "*" in config.cors_origins

    @app.after_request
    def _cors(response):
        origin = request.headers.get("Origin")
        if origin and (allow_all or origin in config.cors_origins):
            response.headers["Access-Control-Allow-Origin"] = "*" if allow_all else origin
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Client-Id"
            response.headers["Access-Control-Max-Age"] = "600"
            if not allow_all:
                response.vary.add("Origin")
        return response
