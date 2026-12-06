# Tests for input validation in POST /generate-workout: 401 before the body is read,
# 400 with an error message for bad preferences, and no plan saved on failure.
# Uses a temporary SQLite file, never the repo's myfitplan.db.

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # Backend/

from database.db import DB_PATH_ENV_VAR, connect, init_db

VALID_REQUEST = {"goal": "muscle_gain", "experience": "beginner", "days": 3, "duration": 30}


class GenerateValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp_dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp_dir.cleanup)
        cls.db_path = Path(temp_dir.name) / "test.db"

        # point the app at the temporary database before importing it
        env = patch.dict(os.environ, {DB_PATH_ENV_VAR: str(cls.db_path)})
        env.start()
        cls.addClassCleanup(env.stop)

        init_db(cls.db_path)
        with contextlib.redirect_stdout(io.StringIO()):  # app.py prints debug lines on import
            from app import app
        cls.app = app

    def setUp(self):
        self.client = self.app.test_client()
        response = self.client.post(
            "/create-user", json={"email": f"{self._testMethodName}@example.com", "password_hash": "test-password"}
        )
        self.assertEqual(response.status_code, 201)

    def plan_count(self):
        with connect(self.db_path) as conn:
            return conn.execute("SELECT COUNT(*) AS total FROM workout_plans").fetchone()["total"]

    def assert_rejected(self, request, message_part):
        before = self.plan_count()
        response = self.client.post("/generate-workout", json=request)
        self.assertEqual(response.status_code, 400, request)
        error = response.get_json().get("error")
        self.assertIsInstance(error, str)
        self.assertIn(message_part, error)
        self.assertEqual(self.plan_count(), before, "a plan was saved for invalid input")

    def test_generate_rejects_invalid_goal(self):
        for goal in ["bulk", "", None, 1]:
            self.assert_rejected({**VALID_REQUEST, "goal": goal}, "fitness goal")

    def test_generate_rejects_invalid_experience(self):
        for experience in ["expert", "", None, 2]:
            self.assert_rejected({**VALID_REQUEST, "experience": experience}, "experience level")

    def test_generate_rejects_invalid_days(self):
        for days in [4, 0, "3", 3.0, True, None]:
            self.assert_rejected({**VALID_REQUEST, "days": days}, "Workout days")

    def test_generate_rejects_invalid_duration(self):
        for duration in [20, 0, "30", 30.0, False, None]:
            self.assert_rejected({**VALID_REQUEST, "duration": duration}, "Workout duration")

    def test_generate_rejects_missing_fields(self):
        self.assert_rejected({}, "fitness goal")
        for field in VALID_REQUEST:
            request = {key: value for key, value in VALID_REQUEST.items() if key != field}
            response = self.client.post("/generate-workout", json=request)
            self.assertEqual(response.status_code, 400, field)

    def test_generate_rejects_malformed_body(self):
        before = self.plan_count()
        for body in ["not json", "[1, 2, 3]", ""]:
            response = self.client.post("/generate-workout", data=body, content_type="application/json")
            self.assertEqual(response.status_code, 400, body)
            self.assertIn("error", response.get_json())
        self.assertEqual(self.plan_count(), before)

    def test_unauthenticated_request_is_rejected_before_parsing_body(self):
        anonymous = self.app.test_client()
        response = anonymous.post("/generate-workout", data="{not valid json", content_type="application/json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json(), {"error": "You must be logged in to generate a workout"})

    def test_valid_request_still_succeeds(self):
        before = self.plan_count()
        response = self.client.post("/generate-workout", json=VALID_REQUEST)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["workout_plan"], ["Full Body"] * 3)
        self.assertEqual(self.plan_count(), before + 1)


if __name__ == "__main__":
    unittest.main()
