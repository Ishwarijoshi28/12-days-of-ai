from datetime import datetime, timezone

from tests.helpers import AppTestCase, ist


class SelfPacedCalendarTests(AppTestCase):
    start = ist(2026, 11, 15, 9, 0)

    def test_all_twelve_days_unlocked_regardless_of_date(self):
        days = self.ok(self.get("/api/days"))
        self.assertEqual([d["id"] for d in days if d["unlocked"]], list(range(1, 13)))
        self.ok(self.get("/api/days/12/lesson"))


class CalendarTests(AppTestCase):
    def config_overrides(self) -> dict:
        return {"enforce_date_locks": True}
    def test_twelve_days_with_expected_dates_and_fields(self):
        days = self.ok(self.get("/api/days"))
        self.assertEqual([d["id"] for d in days], list(range(1, 13)))
        self.assertEqual(days[0]["date"], "2026-12-01")
        self.assertEqual(days[11]["date"], "2026-12-12")
        for d in days:
            self.assertEqual(set(d), {"id", "date", "title", "description", "difficulty", "unlocked", "status", "unlocks_at"})
            self.assertIn(d["difficulty"], ("beginner", "intermediate", "advanced"))
            self.assertTrue(d["unlocks_at"].endswith("+05:30"), "unlock times must be in Asia/Kolkata")

    def test_curriculum_titles_match_brief(self):
        titles = [d["title"] for d in self.ok(self.get("/api/days"))]
        self.assertEqual(titles, [
            "Context Engineering", "Tool Calling & Function Execution", "Multi-Agent Orchestration",
            "AI Evaluations & Benchmarking", "AI Observability", "Harness Engineering", "Agentic Memory Systems",
            "Model Context Protocol (MCP)", "Inference-Time Scaling", "Semantic Caching",
            "Agent Trajectory Evaluation", "Sandboxed Agent Execution"])

    def unlocked_ids(self):
        return [d["id"] for d in self.ok(self.get("/api/days")) if d["unlocked"]]

    def test_nothing_unlocked_before_december_1(self):
        self.clock.set(ist(2026, 11, 29, 9, 0))
        self.assertEqual(self.unlocked_ids(), [])

    def test_exact_midnight_boundary_in_ist(self):
        self.clock.set(ist(2026, 11, 30, 23, 59, 59))
        self.assertEqual(self.unlocked_ids(), [])
        self.clock.set(ist(2026, 12, 1, 0, 0, 0))
        self.assertEqual(self.unlocked_ids(), [1])
        self.clock.set(ist(2026, 12, 2, 0, 0, 0))
        self.assertEqual(self.unlocked_ids(), [1, 2])

    def test_utc_instants_are_converted_to_ist(self):
        self.clock.set(datetime(2026, 11, 30, 18, 29, 59, tzinfo=timezone.utc))  # 23:59:59 IST
        self.assertEqual(self.unlocked_ids(), [])
        self.clock.set(datetime(2026, 11, 30, 18, 30, 0, tzinfo=timezone.utc))   # 00:00:00 IST Dec 1
        self.assertEqual(self.unlocked_ids(), [1])

    def test_progressive_unlock_and_final_day(self):
        self.clock.set(ist(2026, 12, 5, 15, 0))
        self.assertEqual(self.unlocked_ids(), [1, 2, 3, 4, 5])
        self.clock.set(ist(2026, 12, 12, 0, 0))
        self.assertEqual(self.unlocked_ids(), list(range(1, 13)))
        self.clock.set(ist(2027, 1, 30))
        self.assertEqual(self.unlocked_ids(), list(range(1, 13)))

    def test_meta_counts_and_status_field(self):
        self.clock.set(ist(2026, 12, 3, 8, 0))
        payload = self.get("/api/days").get_json()
        self.assertEqual(payload["meta"], {"total": 12, "unlocked": 3})
        self.assertEqual([d["status"] for d in payload["data"][:4]], ["unlocked"] * 3 + ["locked"])


class LockedContentTests(AppTestCase):
    start = ist(2026, 12, 2, 10, 0)

    def config_overrides(self) -> dict:
        return {"enforce_date_locks": True}

    def test_locked_lesson_is_blocked_with_403_and_no_content(self):
        response = self.get("/api/days/3/lesson")
        error = self.err(response, 403, "LESSON_LOCKED")
        self.assertEqual(error["details"]["day_id"], 3)
        self.assertEqual(error["details"]["unlocks_at"], "2026-12-03T00:00:00+05:30")
        body = response.get_data(as_text=True)
        self.assertNotIn("sections", body)
        self.assertNotIn("big_idea", body)

    def test_unlocked_lesson_is_served(self):
        for day_id in (1, 2):
            data = self.ok(self.get(f"/api/days/{day_id}/lesson"))
            self.assertEqual(data["lesson"]["day_id"], day_id)
            self.assertTrue(data["day"]["unlocked"])

    def test_every_future_day_is_locked_via_direct_request(self):
        for day_id in range(3, 13):
            self.err(self.get(f"/api/days/{day_id}/lesson"), 403, "LESSON_LOCKED")

    def test_day_metadata_remains_visible_when_locked(self):
        data = self.ok(self.get("/api/days/9"))
        self.assertFalse(data["unlocked"])
        self.assertEqual(data["title"], "Inference-Time Scaling")

    def test_lesson_unlocks_when_clock_advances(self):
        self.err(self.get("/api/days/3/lesson"), 403, "LESSON_LOCKED")
        self.clock.set(ist(2026, 12, 3, 0, 0, 1))
        self.ok(self.get("/api/days/3/lesson"))

    def test_url_tricks_do_not_bypass_lock(self):
        for url in ("/api/days/3/lesson/", "/api/days/03/lesson", "/api/days/%33/lesson"):
            self.assertIn(self.get(url).status_code, (403, 404), url)
            self.assertNotIn("sections", self.get(url).get_data(as_text=True))
