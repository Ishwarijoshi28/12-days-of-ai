"""Production WSGI entry point for Gunicorn / Render."""
import logging

from app import create_app
from app.config import Config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

application = create_app(Config.from_env())
app = application
