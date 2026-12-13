import json
import threading

from app.progress import ProgressStore
from tests.helpers import AppTestCase, ist


class ProgressTests(AppTestCase):
    def test_initial_progress_is_empty(self):
        data = self.ok(self.get("/api/progress"))
        self.assertEqual(data["client_id"], "default")
        self.assertEqual(data["total_days"], 12)
        self.assertEqual(data["lessons_completed"], [])
        self.assertEqual(data["challenges_completed"], [])
        self.assertEqual(data["overall_percent"], 0.0)
        self.assertEqual(len(data["days"]), 12)

    def test_complete_lesson_then_duplicate_is_idempotent(self):
        first = self.ok(self.post("/api/progress/complete", {"day_id": 1}), 201)
        self.assertEqual(first["type"], "lesson")
        self.assertFalse(first["already_completed"])
        self.clock.set(ist(2026, 12, 12, 18, 0))   # time passes; a repeat must not rewrite the timestamp
        second = self.ok(self.post("/api/progress/complete", {"day_id": 1}), 200)
        self.assertTrue(second["already_completed"])
        self.assertEqual(second["completed_at"], first["completed_at"])
        progress = self.ok(self.get("/api/progress"))
        self.assertEqual(progress["lessons_completed"], [1])
        self.assertEqual(progress["lessons_completed_count"], 1)

    def test_complete_challenge_and_duplicate(self):
        self.ok(self.post("/api/progress/challenge", {"day_id": 2}), 201)
        again = self.ok(self.post("/api/progress/challenge", {"day_id": 2}), 200)
        self.assertTrue(again["already_completed"])
        progress = self.ok(self.get("/api/progress"))
        self.assertEqual(progress["challenges_completed"], [2])
        self.assertEqual(progress["lessons_completed"], [])

    def test_percentages_and_per_day_entries(self):
        for day_id in (1, 2, 3):
            self.ok(self.post("/api/progress/complete", {"day_id": day_id}), 201)
        self.ok(self.post("/api/progress/challenge", {"day_id": 1}), 201)
        data = self.ok(self.get("/api/progress"))
        self.assertEqual(data["lessons_percent"], 25.0)
        self.assertEqual(data["challenges_percent"], 8.3)
        self.assertEqual(data["overall_percent"], 16.7)   # 4 of 24 items
        day1 = data["days"][0]
        self.assertTrue(day1["lesson_completed_at"] and day1["challenge_completed_at"])
        self.assertIsNone(data["days"][3]["lesson_completed_at"])

    def test_full_completion_reaches_100_percent(self):
        for day_id in range(1, 13):
            self.post("/api/progress/complete", {"day_id": day_id})
            self.post("/api/progress/challenge", {"day_id": day_id})
        self.assertEqual(self.ok(self.get("/api/progress"))["overall_percent"], 100.0)

    def test_cannot_complete_locked_day(self):
        from app import create_app
        from dataclasses import replace
        locked_app = create_app(replace(self.config, enforce_date_locks=True), clock=self.clock)
        client = locked_app.test_client()
        self.clock.set(ist(2026, 12, 2, 9, 0))
        for url in ("/api/progress/complete", "/api/progress/challenge"):
            error = self.err(client.post(url, json={"day_id": 5}), 403, "LESSON_LOCKED")
            self.assertEqual(error["details"]["day_id"], 5)
        data = self.ok(client.get("/api/progress"))
        self.assertEqual(data["lessons_completed"], [])
        self.assertEqual(data["challenges_completed"], [])

    def test_unknown_day_is_404(self):
        for day_id in (0, 13, -4, 10**12):
            self.err(self.post("/api/progress/complete", {"day_id": day_id}), 404, "DAY_NOT_FOUND")

    def test_clients_are_isolated(self):
        self.ok(self.post("/api/progress/complete", {"day_id": 1}, headers={"X-Client-Id": "alice"}), 201)
        self.ok(self.post("/api/progress/complete", {"day_id": 1}, headers={"X-Client-Id": "bob"}), 201)  # not a duplicate for bob
        self.ok(self.post("/api/progress/complete", {"day_id": 2}, headers={"X-Client-Id": "bob"}), 201)
        alice = self.ok(self.get("/api/progress", headers={"X-Client-Id": "alice"}))
        bob = self.ok(self.get("/api/progress", headers={"X-Client-Id": "bob"}))
        self.assertEqual(alice["lessons_completed"], [1])
        self.assertEqual(bob["lessons_completed"], [1, 2])
        self.assertEqual(self.ok(self.get("/api/progress"))["lessons_completed"], [])

    def test_invalid_client_ids_rejected(self):
        for bad in ("a b", "x" * 65, "../etc", "id;drop", "ünï"):
            headers = {"X-Client-Id": bad}
            self.err(self.get("/api/progress", headers=headers), 400, "INVALID_CLIENT_ID")
            self.err(self.post("/api/progress/complete", {"day_id": 1}, headers=headers), 400, "INVALID_CLIENT_ID")

    def test_progress_persists_across_app_restarts(self):
        from app import create_app
        self.ok(self.post("/api/progress/complete", {"day_id": 4}), 201)
        restarted = create_app(self.config, clock=self.clock).test_client()
        data = restarted.get("/api/progress").get_json()["data"]
        self.assertEqual(data["lessons_completed"], [4])

    def test_corrupt_progress_file_is_quarantined_not_fatal(self):
        self.ok(self.post("/api/progress/complete", {"day_id": 1}), 201)
        self.config.progress_file.write_text("{ this is not json")
        data = self.ok(self.get("/api/progress"))
        self.assertEqual(data["lessons_completed"], [])
        backups = list(self.config.progress_file.parent.glob("progress.json.corrupt-*"))
        self.assertEqual(len(backups), 1)
        self.ok(self.post("/api/progress/complete", {"day_id": 1}), 201)   # service keeps working

    def test_progress_file_is_valid_json_with_no_stray_temp_files(self):
        self.ok(self.post("/api/progress/complete", {"day_id": 1}), 201)
        stored = json.loads(self.config.progress_file.read_text())
        self.assertIn("1", stored["clients"]["default"]["lessons"])
        self.assertEqual(list(self.config.progress_file.parent.glob(".progress-*")), [])

    def test_concurrent_duplicate_completions_record_once(self):
        store = ProgressStore(self.tmp / "race" / "p.json", self.clock)
        results = []

        def attempt():
            results.append(store.mark("default", "lessons", 3)[0])

        threads = [threading.Thread(target=attempt) for _ in range(25)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(results.count(True), 1)
        self.assertEqual(results.count(False), 24)


class RequestValidationTests(AppTestCase):
    URLS = ("/api/progress/complete", "/api/progress/challenge")

    def test_malformed_json(self):
        for url in self.URLS:
            response = self.client.post(url, data="{not json", content_type="application/json")
            self.err(response, 400, "MALFORMED_JSON")

    def test_empty_body_is_malformed(self):
        for url in self.URLS:
            self.err(self.client.post(url, data="", content_type="application/json"), 400, "MALFORMED_JSON")

    def test_wrong_content_type(self):
        for url in self.URLS:
            self.err(self.client.post(url, data='{"day_id": 1}', content_type="text/plain"), 415, "UNSUPPORTED_MEDIA_TYPE")
            self.err(self.client.post(url, data="day_id=1"), 415, "UNSUPPORTED_MEDIA_TYPE")

    def test_body_must_be_an_object(self):
        for url in self.URLS:
            for raw in ("[1]", '"1"', "1", "null", "true"):
                self.err(self.client.post(url, data=raw, content_type="application/json"), 400, "INVALID_BODY")

    def test_day_id_required_and_typed(self):
        for url in self.URLS:
            self.err(self.post(url, {}), 400, "VALIDATION_ERROR")
            self.err(self.post(url, {"dayId": 1}), 400, "VALIDATION_ERROR")
            for bad in ("1", 1.0, 1.5, True, None, [1], {"a": 1}):
                error = self.err(self.post(url, {"day_id": bad}), 400, "VALIDATION_ERROR")
                self.assertEqual(error["details"]["field"], "day_id")
        self.assertEqual(self.ok(self.get("/api/progress"))["lessons_completed"], [])

    def test_oversized_body_rejected(self):
        response = self.client.post(self.URLS[0], data=json.dumps({"day_id": 1, "pad": "x" * 40000}),
                                    content_type="application/json")
        self.err(response, 413, "PAYLOAD_TOO_LARGE")

    def test_no_internal_details_leak_in_errors(self):
        text = self.client.post(self.URLS[0], data="{bad", content_type="application/json").get_data(as_text=True)
        for needle in ("Traceback", "/home/", ".py", "Werkzeug"):
            self.assertNotIn(needle, text)

