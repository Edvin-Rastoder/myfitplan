# Demo file for sending a text message to the specified phone number
# Looks up the user by that phone number and pulls their workout information from the database
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # Backend/, so database and reminders import
from database.db import connect
from reminders import build_message, get_todays_exercises, load_env_file, send_sms

TO_PHONE = ""         # who gets the text, in +14085551234 format
FALLBACK_USER_ID = 1  # whose plan to send if no user has phone = TO_PHONE

load_env_file()

with connect() as conn:
    user = conn.execute("SELECT user_id, name FROM users WHERE phone = ?", (TO_PHONE,)).fetchone()
    if user is None:
        print(f"No user with phone {TO_PHONE}, sending user_id {FALLBACK_USER_ID}'s plan instead") 
        user = conn.execute("SELECT user_id, name FROM users WHERE user_id = ?", (FALLBACK_USER_ID,)).fetchone()
        if user is None:
            raise SystemExit(f"No user with user_id {FALLBACK_USER_ID} either") # shouldn't happen
    exercises = get_todays_exercises(conn, user["user_id"], date.today())

if not exercises:
    raise SystemExit("No workout planned for today, so no text was sent.")

send_sms(TO_PHONE, build_message(user["name"], exercises))
print(f"Texted today's workout ({len(exercises)} exercises) to {TO_PHONE}")
