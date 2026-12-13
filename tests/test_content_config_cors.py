import json
import os
import subprocess
import sys
from datetime import date

from app import create_app
from app.calendar_service import CalendarConfigError, CalendarService
from app.clock import Clock
from app.config import BASE_DIR, Config, ConfigError
from tests.helpers import IST, AppTestCase, ist


class BrokenContentTests(AppTestCase):
    private_data = True

    def test_missing_lesson_file_is_404_unavailable(self):
        (self.data_dir / "lessons" / "day-02.json").unlink()
        self.err(self.get("/api/days/2/lesson"), 404, "LESSON_UNAVAILABLE")
        self.ok(self.get("/api/days/1/lesson"))   # other days unaffected
        self.ok(self.get("/api/days/2"))           # metadata still served

    def test_invalid_lesson_json_is_500_without_leaking_details(self):
        (self.data_dir / "lessons" / "day-03.json").write_text("{ broken")
        response = self.get("/api/days/3/lesson")
        error = self.err(response, 500, "LESSON_INVALID")
        self.assertNotIn("day-03", response.get_data(as_text=True))
        self.assertNotIn("Expecting", error["message"])

    def test_lesson_with_missing_section_is_rejected(self):
        path = self.data_dir / "lessons" / "day-04.json"
        lesson = json.loads(path.read_text())
        lesson["sections"] = [s for s in lesson["sections"] if s["key"] != "break_it"]
        path.write_text(json.dumps(lesson))
        self.err(self.get("/api/days/4/lesson"), 500, "LESSON_INVALID")

    def test_lesson_for_wrong_day_is_rejected(self):
        path = self.data_dir / "lessons" / "day-05.json"
        lesson = json.loads(path.read_text())
        lesson["day_id"] = 6
        path.write_text(json.dumps(lesson))
        self.err(self.get("/api/days/5/lesson"), 500, "LESSON_INVALID")

    def test_missing_code_file_is_rejected(self):
        (self.data_dir / "lessons" / "code" / "day-06.py").unlink()
        self.err(self.get("/api/days/6/lesson"), 500, "LESSON_INVALID")

    def test_bad_resource_url_is_rejected(self):
        path = self.data_dir / "lessons" / "day-07.json"
        lesson = json.loads(path.read_text())
        lesson["sections"][-1]["resources"][0]["url"] = "javascript:alert(1)"
        path.write_text(json.dumps(lesson))
        self.err(self.get("/api/days/7/lesson"), 500, "LESSON_INVALID")

    def test_path_traversal_in_calendar_is_blocked(self):
        cal_path = self.data_dir / "calendar.json"
        cal = json.loads(cal_path.read_text())
        cal["days"][0]["lesson_file"] = "../../../../etc/passwd"
        cal_path.write_text(json.dumps(cal))
        app = create_app(self.config, clock=self.clock)
        response = app.test_client().get("/api/days/1/lesson")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json()["error"]["code"], "LESSON_INVALID")
        self.assertNotIn("root:", response.get_data(as_text=True))

    def test_content_edits_are_picked_up_without_restart(self):
        path = self.data_dir / "lessons" / "day-08.json"
        lesson = json.loads(path.read_text())
        lesson["sections"][0]["body"] = "EDITED BODY " * 10
        path.write_text(json.dumps(lesson))
        os.utime(path, (path.stat().st_atime, path.stat().st_mtime + 5))
        body = self.ok(self.get("/api/days/8/lesson"))["lesson"]["sections"][0]["body"]
        self.assertTrue(body.startswith("EDITED BODY"))

    def test_server_still_boots_when_a_lesson_is_broken(self):
        (self.data_dir / "lessons" / "day-09.json").write_text("nope")
        app = create_app(self.config, clock=self.clock)
        self.assertEqual(app.test_client().get("/api/health").status_code, 200)


class CalendarFileTests(AppTestCase):
    private_data = True

    def load(self, mutate=None, raw=None):
        path = self.tmp / "cal.json"
        if raw is not None:
            path.write_text(raw)
        else:
            cal = json.loads((self.data_dir / "calendar.json").read_text())
            mutate(cal)
            path.write_text(json.dumps(cal))
        return CalendarService.from_file(path, Clock(IST))

    def test_missing_file_fails_fast(self):
        with self.assertRaises(CalendarConfigError):
            CalendarService.from_file(self.tmp / "absent.json", Clock(IST))

    def test_invalid_variants_fail_fast(self):
        cases = {
            "not json": dict(raw="{{"),
            "empty days": dict(mutate=lambda c: c.update(days=[])),
            "bad date": dict(mutate=lambda c: c["days"][0].update(date="2026-13-45")),
            "duplicate id": dict(mutate=lambda c: c["days"][1].update(id=1)),
            "duplicate date": dict(mutate=lambda c: c["days"][1].update(date="2026-12-01")),
            "bad difficulty": dict(mutate=lambda c: c["days"][0].update(difficulty="godlike")),
            "missing title": dict(mutate=lambda c: c["days"][0].pop("title")),
            "string id": dict(mutate=lambda c: c["days"][0].update(id="1")),
            "bool id": dict(mutate=lambda c: c["days"][0].update(id=True)),
        }
        for name, kwargs in cases.items():
            with self.subTest(name), self.assertRaises(CalendarConfigError):
                self.load(**kwargs)

    def test_app_refuses_to_start_with_broken_calendar(self):
        bad = self.tmp / "bad.json"
        bad.write_text("{}")
        with self.assertRaises(CalendarConfigError):
            create_app(Config(calendar_file=bad, progress_file=self.tmp / "p.json"))

    def test_unknown_timezone_rejected(self):
        with self.assertRaises(ConfigError):
            create_app(Config(timezone="Mars/Olympus", progress_file=self.tmp / "p.json"))

    def test_calendar_can_be_extended_without_code_changes(self):
        def add_day(cal):
            cal["days"].append({"id": 13, "date": "2026-12-13", "title": "Bonus", "description": "x",
                                "difficulty": "beginner", "lesson_file": "day-13.json"})
        service = self.load(add_day)
        self.assertEqual(len(service), 13)


class ConfigTests(AppTestCase):
    def test_defaults(self):
        cfg = Config.from_env({})
        self.assertEqual(cfg.timezone, "Asia/Kolkata")
        self.assertEqual(cfg.cors_origins, ("*",))
        self.assertIsNone(cfg.simulated_date)

    def test_env_overrides(self):
        cfg = Config.from_env({"CORS_ORIGINS": "https://a.com, https://b.com ,", "PORT": "8123",
                               "APP_TIMEZONE": "UTC", "SIMULATED_DATE": "2026-12-05"})
        self.assertEqual(cfg.cors_origins, ("https://a.com", "https://b.com"))
        self.assertEqual(cfg.port, 8123)
        self.assertEqual(cfg.simulated_date, date(2026, 12, 5))

    def test_bad_env_values(self):
        for env in ({"PORT": "abc"}, {"SIMULATED_DATE": "tomorrow"}):
            with self.assertRaises(ConfigError):
                Config.from_env(env)

    def test_simulated_date_unlocks_and_is_flagged_in_health(self):
        cfg = Config(progress_file=self.tmp / "p.json", simulated_date=date(2026, 12, 4), enforce_date_locks=True)
        client = create_app(cfg).test_client()
        health = client.get("/api/health").get_json()["data"]
        self.assertTrue(health["simulated_clock"])
        days = client.get("/api/days").get_json()["data"]
        self.assertEqual([d["id"] for d in days if d["unlocked"]], [1, 2, 3, 4])

    def test_real_clock_is_used_by_default_and_is_ist(self):
        client = create_app(Config(progress_file=self.tmp / "p.json")).test_client()
        server_time = client.get("/api/health").get_json()["data"]["server_time"]
        self.assertTrue(server_time.endswith("+05:30"))


class CorsTests(AppTestCase):
    def test_wildcard_default(self):
        response = self.get("/api/health", headers={"Origin": "https://anything.example"})
        self.assertEqual(response.headers["Access-Control-Allow-Origin"], "*")

    def test_no_origin_no_cors_headers(self):
        self.assertNotIn("Access-Control-Allow-Origin", self.get("/api/health").headers)

    def test_preflight(self):
        response = self.client.options("/api/progress/complete", headers={
            "Origin": "https://x.example", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-client-id"})
        self.assertIn(response.status_code, (200, 204))
        self.assertIn("X-Client-Id", response.headers["Access-Control-Allow-Headers"])
        self.assertIn("POST", response.headers["Access-Control-Allow-Methods"])

    def test_cors_headers_present_on_errors_too(self):
        for url, status in (("/api/nope", 404), ("/api/days/99", 404), ("/api/days/x", 400)):
            response = self.get(url, headers={"Origin": "https://x.example"})
            self.assertEqual(response.status_code, status)
            self.assertEqual(response.headers["Access-Control-Allow-Origin"], "*")

    def test_restricted_origins(self):
        cfg = Config(progress_file=self.tmp / "q.json", cors_origins=("https://app.example",))
        client = create_app(cfg, clock=self.clock).test_client()
        ok = client.get("/api/health", headers={"Origin": "https://app.example"})
        self.assertEqual(ok.headers["Access-Control-Allow-Origin"], "https://app.example")
        self.assertIn("Origin", ok.headers["Vary"])
        denied = client.get("/api/health", headers={"Origin": "https://evil.example"})
        self.assertNotIn("Access-Control-Allow-Origin", denied.headers)


class BuildItProgramsTests(AppTestCase):
    """Every Build It program shipped in a lesson must actually run, offline, and print something."""

    def test_each_program_runs_cleanly(self):
        code_dir = BASE_DIR / "data" / "lessons" / "code"
        programs = sorted(code_dir.glob("day-*.py"))
        self.assertEqual(len(programs), 12)
        for program in programs:
            with self.subTest(program.name):
                result = subprocess.run([sys.executable, program.name], cwd=code_dir, capture_output=True,
                                        text=True, timeout=90)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.strip())


class ValidatorToolTests(AppTestCase):
    def test_validate_content_tool_passes_on_shipped_content(self):
        result = subprocess.run([sys.executable, "tools/validate_content.py"], cwd=BASE_DIR, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("12/12 lessons valid", result.stdout)
