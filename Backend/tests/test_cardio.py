# Tests for cardio exercises: the is_cardio flag in GET /my-workouts, and swapping
# cardio exercises with POST /swap-exercise. Uses a temporary SQLite file, never the repo's myfitplan.db.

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

# Full Body, Cardio, Full Body with 3 exercises a day
WEIGHT_LOSS_REQUEST = {"goal": "weight_loss", "experience": "beginner", "days": 3, "duration": 30}
CARDIO_ERROR = "Cardio exercises can only be swapped for other cardio exercises"


class CardioTest(unittest.TestCase):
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
            import app as app_module
        cls.app = app_module.app
        cls.cardio_names = app_module.CARDIO_EXERCISES

    def setUp(self):
        self.client = self.app.test_client()
        response = self.client.post(
            "/create-user", json={"email": f"{self._testMethodName}@example.com", "password_hash": "test-password"}
        )
        self.assertEqual(response.status_code, 201)
        response = self.client.post("/generate-workout", json=WEIGHT_LOSS_REQUEST)
        self.assertEqual(response.status_code, 200)

    # helpers

    def days_by_type(self):
        response = self.client.get("/my-workouts")
        self.assertEqual(response.status_code, 200)
        days = {}
        for day in response.get_json()["workouts"]:
            days.setdefault(day["workout_type"], []).append(day)
        return days

    def cardio_exercise(self):
        return self.days_by_type()["Cardio"][0]["exercises"][0]

    def strength_exercise(self):
        return self.days_by_type()["Full Body"][0]["exercises"][0]

    def saved_name(self, workout_exercise_id):
        with connect(self.db_path) as conn:
            return conn.execute(
                "SELECT exercise_name FROM workout_exercises WHERE workout_exercise_id = ?", (workout_exercise_id,)
            ).fetchone()["exercise_name"]

    def swap(self, workout_exercise_id, new_name):
        return self.client.post(
            "/swap-exercise", json={"workout_exercise_id": workout_exercise_id, "new_exercise_name": new_name}
        )

    # tests

    def test_my_workouts_flags_cardio_exercises(self):
        days = self.days_by_type()
        self.assertEqual(sorted(days), ["Cardio", "Full Body"])

        cardio_day = days["Cardio"][0]["exercises"]
        self.assertEqual(len(cardio_day), 3)
        for exercise in cardio_day:
            self.assertIs(exercise["is_cardio"], True)
            self.assertIn(exercise["exercise_name"], self.cardio_names)

        for day in days["Full Body"]:
            self.assertTrue(day["exercises"])
            for exercise in day["exercises"]:
                self.assertIs(exercise["is_cardio"], False)
                self.assertNotIn(exercise["exercise_name"], self.cardio_names)

    def test_swap_cardio_for_cardio_succeeds(self):
        exercise = self.cardio_exercise()
        on_day = {e["exercise_name"] for e in self.days_by_type()["Cardio"][0]["exercises"]}
        new_name = next(name for name in self.cardio_names if name not in on_day)

        response = self.swap(exercise["workout_exercise_id"], new_name)
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(self.saved_name(exercise["workout_exercise_id"]), new_name)

        swapped = next(
            e for e in self.days_by_type()["Cardio"][0]["exercises"]
            if e["workout_exercise_id"] == exercise["workout_exercise_id"]
        )
        self.assertEqual(swapped["exercise_name"], new_name)
        self.assertIs(swapped["is_cardio"], True)

    def test_swap_cardio_for_strength_is_rejected(self):
        cardio = self.cardio_exercise()
        strength = self.strength_exercise()

        response = self.swap(cardio["workout_exercise_id"], strength["exercise_name"])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {"error": CARDIO_ERROR})
        self.assertEqual(self.saved_name(cardio["workout_exercise_id"]), cardio["exercise_name"])

    def test_swap_strength_for_cardio_is_rejected(self):
        strength = self.strength_exercise()

        response = self.swap(strength["workout_exercise_id"], "Jogging")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {"error": CARDIO_ERROR})
        self.assertEqual(self.saved_name(strength["workout_exercise_id"]), strength["exercise_name"])


if __name__ == "__main__":
    unittest.main()
