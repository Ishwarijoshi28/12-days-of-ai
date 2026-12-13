"""Runtime configuration. Everything environment-specific lives here, nothing else reads os.environ."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Mapping

BASE_DIR = Path(__file__).resolve().parent.parent


class ConfigError(ValueError):
    """Raised when an environment variable holds an unusable value."""


def _csv(value: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in value.split(",") if item.strip())


def _path(value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else BASE_DIR / p


@dataclass(frozen=True)
class Config:
    calendar_file: Path = BASE_DIR / "data" / "calendar.json"
    lessons_dir: Path = BASE_DIR / "data" / "lessons"
    progress_file: Path = BASE_DIR / "var" / "progress.json"
    timezone: str = "Asia/Kolkata"
    cors_origins: tuple[str, ...] = ("*",)
    simulated_date: date | None = None  # non-production preview switch
    enforce_date_locks: bool = False  # permanent self-paced access by default; set ENFORCE_DATE_LOCKS=true for seasonal locking
    enable_experiment_runner: bool = False  # disabled by default for public deployments; set ENABLE_EXPERIMENT_RUNNER=true locally
    host: str = "127.0.0.1"
    port: int = 5000
    max_body_bytes: int = 16 * 1024

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Config":
        env = os.environ if env is None else env
        defaults = cls()
        simulated = env.get("SIMULATED_DATE", "").strip()
        try:
            simulated_date = date.fromisoformat(simulated) if simulated else None
        except ValueError as exc:
            raise ConfigError(f"SIMULATED_DATE must be YYYY-MM-DD, got {simulated!r}") from exc
        try:
            port = int(env.get("PORT", defaults.port))
        except ValueError as exc:
            raise ConfigError("PORT must be an integer") from exc
        return cls(
            calendar_file=_path(env["CALENDAR_FILE"]) if "CALENDAR_FILE" in env else defaults.calendar_file,
            lessons_dir=_path(env["LESSONS_DIR"]) if "LESSONS_DIR" in env else defaults.lessons_dir,
            progress_file=_path(env["PROGRESS_FILE"]) if "PROGRESS_FILE" in env else defaults.progress_file,
            timezone=env.get("APP_TIMEZONE", defaults.timezone),
            cors_origins=_csv(env["CORS_ORIGINS"]) if "CORS_ORIGINS" in env else defaults.cors_origins,
            simulated_date=simulated_date,
            enforce_date_locks=env.get("ENFORCE_DATE_LOCKS", "").strip().lower() in ("1", "true", "yes"),
            enable_experiment_runner=env.get("ENABLE_EXPERIMENT_RUNNER", "").strip().lower() in ("1", "true", "yes"),
            host=env.get("HOST", defaults.host),
            port=port,
        )
