"""Development entry point:  python run.py   (production: see README for a WSGI server)."""
import logging
import sys

from app import create_app
from app.calendar_service import CalendarConfigError
from app.config import Config, ConfigError

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        cfg = Config.from_env()
        application = create_app(cfg)
    except (ConfigError, CalendarConfigError) as exc:
        sys.exit(f"Configuration error: {exc}")
    application.run(host=cfg.host, port=cfg.port, debug=False)
