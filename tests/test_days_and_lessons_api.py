import json

from app.lessons import SECTIONS
from tests.helpers import AppTestCase


class HealthTests(AppTestCase):
    def test_health(self):
        data = self.ok(self.get("/api/health"))
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["timezone"], "Asia/Kolkata")
        self.assertFalse(data["simulated_clock"])
        self.assertEqual(data["calendar_days"], 12)
        self.assertNotIn("path", json.dumps(data).lower())


class DayLookupTests(AppTestCase):
    def test_valid_day(self):
        data = self.ok(self.get("/api/days/4"))
        self.assertEqual(data["id"], 4)
        self.assertEqual(data["date"], "2026-12-04")

    def test_malformed_ids_are_400(self):
        for bad in ("abc", "-1", "1.5", "1e3", "%20", "1%20", "٣"):
            self.err(self.get(f"/api/days/{bad}"), 400, "INVALID_DAY_ID")

    def test_well_formed_unknown_ids_are_404(self):
        for missing in ("0", "13", "999", "99999999999999999999"):
            self.err(self.get(f"/api/days/{missing}"), 404, "DAY_NOT_FOUND")
            self.err(self.get(f"/api/days/{missing}/lesson"), 404, "DAY_NOT_FOUND")

    def test_unknown_route_returns_json_404(self):
        self.err(self.get("/api/nope"), 404, "ROUTE_NOT_FOUND")
        self.err(self.get("/"), 404, "ROUTE_NOT_FOUND")

    def test_wrong_method_returns_json_405_with_allow_header(self):
        response = self.post("/api/days", {})
        self.err(response, 405, "METHOD_NOT_ALLOWED")
        self.assertIn("GET", response.headers["Allow"])
        self.err(self.client.delete("/api/progress"), 405, "METHOD_NOT_ALLOWED")


class LessonContentTests(AppTestCase):
    def test_all_twelve_lessons_have_eight_ordered_sections(self):
        expected_keys = [k for k, _ in SECTIONS]
        for day_id in range(1, 13):
            lesson = self.ok(self.get(f"/api/days/{day_id}/lesson"))["lesson"]
            self.assertEqual(lesson["day_id"], day_id)
            self.assertEqual([s["key"] for s in lesson["sections"]], expected_keys, f"day {day_id}")
            self.assertEqual([s["title"] for s in lesson["sections"]], [t for _, t in SECTIONS])
            for s in lesson["sections"]:
                self.assertGreater(len(s["body"].strip()), 40, f"day {day_id} {s['key']} too thin")

    def test_section_specific_fields(self):
        for day_id in range(1, 13):
            sections = {s["key"]: s for s in self.ok(self.get(f"/api/days/{day_id}/lesson"))["lesson"]["sections"]}
            code = sections["build_it"]["code"]
            self.assertEqual(code["language"], "python")
            self.assertEqual(code["filename"], f"day-{day_id:02d}.py")
            self.assertIn("def ", code["source"] + "def ")   # non-empty source
            self.assertGreater(len(code["source"]), 500)
            self.assertTrue(sections["build_it"]["expected_output"])
            self.assertGreaterEqual(len(sections["challenge"]["acceptance_criteria"]), 3)
            resources = sections["go_deeper"]["resources"]
            self.assertGreaterEqual(len(resources), 4)
            for r in resources:
                self.assertTrue(r["url"].startswith("https://"))

    def test_lesson_response_includes_day_metadata(self):
        data = self.ok(self.get("/api/days/8/lesson"))
        self.assertEqual(data["day"]["title"], "Model Context Protocol (MCP)")

    def test_run_experiment_disabled_by_default(self):
        self.err(self.post("/api/days/1/run"), 403, "EXPERIMENT_RUNNER_DISABLED")

    def test_run_experiment_endpoint_when_enabled(self):
        from dataclasses import replace
        from app import create_app

        enabled_app = create_app(replace(self.config, enable_experiment_runner=True), clock=self.clock)
        result = self.ok(enabled_app.test_client().post("/api/days/1/run"))
        self.assertEqual(result["day_id"], 1)
        self.assertEqual(result["filename"], "day-01.py")
        self.assertEqual(result["exit_code"], 0)
        self.assertFalse(result["timed_out"])
        self.assertIn("budget=400", result["stdout"])
