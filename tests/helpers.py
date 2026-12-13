import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app import create_app
from app.clock import FixedClock
from app.config import BASE_DIR, Config

IST = ZoneInfo("Asia/Kolkata")


def ist(*args) -> datetime:
    return datetime(*args, tzinfo=IST)


class AppTestCase(unittest.TestCase):
    """Builds an isolated app per test: temp progress file, settable clock, optional private data copy."""

    start = ist(2026, 12, 12, 12, 0)   # everything unlocked unless a test says otherwise
    private_data = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tdai-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        data_dir = BASE_DIR / "data"
        if self.private_data:
            data_dir = self.tmp / "data"
            shutil.copytree(BASE_DIR / "data", data_dir)
        self.data_dir = data_dir
        self.clock = FixedClock(IST, self.start)
        self.config = Config(calendar_file=data_dir / "calendar.json", lessons_dir=data_dir / "lessons",
                             progress_file=self.tmp / "var" / "progress.json", **self.config_overrides())
        self.app = create_app(self.config, clock=self.clock)
        self.client = self.app.test_client()

    def config_overrides(self) -> dict:
        return {}

    def get(self, url, **kw):
        return self.client.get(url, **kw)

    def post(self, url, body=None, **kw):
        return self.client.post(url, json=body, **kw)

    def ok(self, response, status=200):
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        payload = response.get_json()
        self.assertTrue(payload["success"])
        return payload["data"]

    def err(self, response, status, code):
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        payload = response.get_json()
        self.assertFalse(payload["success"])
        self.assertEqual(payload["error"]["code"], code)
        self.assertIn("message", payload["error"])
        return payload["error"]
