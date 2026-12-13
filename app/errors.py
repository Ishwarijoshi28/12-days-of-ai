"""One exception type for every anticipated failure, carrying its HTTP status and a stable error code."""
from __future__ import annotations

from typing import Any


class ApiError(Exception):
    status = 500
    code = "INTERNAL_ERROR"

    def __init__(self, message: str, *, details: Any = None, status: int | None = None, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.details = details
        if status is not None:
            self.status = status
        if code is not None:
            self.code = code


class BadRequest(ApiError):
    status, code = 400, "BAD_REQUEST"


class NotFound(ApiError):
    status, code = 404, "NOT_FOUND"


class Forbidden(ApiError):
    status, code = 403, "FORBIDDEN"
