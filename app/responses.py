"""Single place that defines the JSON envelope: {success, data|error, meta?}."""
from __future__ import annotations

from typing import Any

from flask import Response, jsonify


def success(data: Any, status: int = 200, meta: dict | None = None) -> tuple[Response, int]:
    body: dict[str, Any] = {"success": True, "data": data}
    if meta:
        body["meta"] = meta
    return jsonify(body), status


def failure(code: str, message: str, status: int, details: Any = None) -> tuple[Response, int]:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return jsonify({"success": False, "error": error}), status
