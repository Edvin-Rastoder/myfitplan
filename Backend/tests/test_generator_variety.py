# Tests for exercise selection in POST /generate-workout: random picks (seedable),
# no repeats within a day or across days when the pool allows, compound exercises first.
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

from database.db import DB_PATH_ENV_VAR, init_db

FULL_BODY_REQUEST = {"goal": "muscle_gain", "experience": "beginner", "days": 3, "duration": 60}


class GeneratorVarietyTest(unittest.TestCase):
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
        cls.app_module = app_module
        cls.app = app_module.app

    def setUp(self):
        self.client = self.app.test_client()
        response = self.client.post(
            "/create-user", json={"email": f"{self._testMethodName}@example.com", "password_hash": "test-password"}
        )
        self.assertEqual(response.status_code, 201)

    def generate(self, request=FULL_BODY_REQUEST, seed=None):
        if seed is not None:
            self.app_module.exercise_rng.seed(seed)
        response = self.client.post("/generate-workout", json=request)
        self.assertEqual(response.status_code, 200)
        return response.get_json()["weekly_workouts"]

    def names(self, weekly_workouts):
        return [[exercise["name"] for exercise in day["exercises"]] for day in weekly_workouts]

    def test_seeded_generator_is_deterministic(self):
        self.assertEqual(self.names(self.generate(seed=42)), self.names(self.generate(seed=42)))

    def test_different_seeds_can_produce_different_plans(self):
        self.assertNotEqual(self.names(self.generate(seed=1)), self.names(self.generate(seed=2)))

    def test_full_body_plan_does_not_repeat_exercises_across_days(self):
        for seed in range(10):
            days = self.names(self.generate(seed=seed))
            self.assertEqual(len(days), 3)
            for day in days:
                self.assertEqual(len(day), 4)  # one per Full Body muscle group
                self.assertEqual(len(day), len(set(day)), "exercise repeated within a day")
            all_names = [name for day in days for name in day]
            self.assertEqual(len(all_names), len(set(all_names)), f"exercise repeated across days (seed {seed})")

    def test_no_repeats_within_a_day_for_doubled_muscle_groups(self):
        # "Push" lists chest and shoulders twice each
        request = {"goal": "muscle_gain", "experience": "intermediate", "days": 5, "duration": 60}
        for seed in range(5):
            for day in self.names(self.generate(request, seed=seed)):
                self.assertEqual(len(day), len(set(day)))

    def test_generator_prefers_compound_exercises(self):
        # every Full Body muscle has unused compound exercises for beginners on day 1
        for seed in range(10):
            first_day = self.generate(seed=seed)[0]
            self.assertTrue(all(exercise["mechanic"] == "compound" for exercise in first_day["exercises"]))


if __name__ == "__main__":
    unittest.main()
