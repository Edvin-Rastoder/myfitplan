# Demo file for sending a message to the specified user's phone number
# Pulls their workout infromation from the datbaseimport sys
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # Backend/, so database and reminders import
from database.db import connect
from reminders import build_message, get_todays_exercises, load_env_file, send_sms

TO_PHONE = ""  # who gets the text, using +14085551234 format 
USER_ID = 1    # whose workout plan to send (users.user_id)


if "X" in TO_PHONE:
    raise SystemExit("Set TO_PHONE at the top of this file to your phone number first.")

load_env_file()

with connect() as conn:
    user = conn.execute("SELECT name FROM users WHERE user_id = ?", (USER_ID,)).fetchone()
    if user is None:
        raise SystemExit(f"No user with user_id {USER_ID}")
    exercises = get_todays_exercises(conn, USER_ID, date.today())

if not exercises:
    raise SystemExit("No workout planned for today, so no text was sent.")

send_sms(TO_PHONE, build_message(user["name"], exercises))
print(f"Texted today's workout ({len(exercises)} exercises) to {TO_PHONE}")
