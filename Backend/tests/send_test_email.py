# Demo file for sending a message to the specified user's email
# Looks up the user by that email and pulls their workout information from the database
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # Backend/, so database and reminders import
from database.db import connect
from reminders import (EMAIL_SUBJECT, build_email_html, build_message,
                       get_todays_exercises, load_env_file, send_email)

TO_EMAIL = ""         # who gets the email; their workout plan is looked up by this email
FALLBACK_USER_ID = 1  # whose plan to send if no user has email = TO_EMAIL

load_env_file()

with connect() as conn:
    user = conn.execute("SELECT user_id, name FROM users WHERE email = ?", (TO_EMAIL,)).fetchone()
    if user is None:
        print(f"No user with email {TO_EMAIL}, sending user_id {FALLBACK_USER_ID}'s plan instead")
        user = conn.execute("SELECT user_id, name FROM users WHERE user_id = ?", (FALLBACK_USER_ID,)).fetchone()
        if user is None:
            raise SystemExit(f"No user with user_id {FALLBACK_USER_ID} either")
    exercises = get_todays_exercises(conn, user["user_id"], date.today())

if not exercises:
    raise SystemExit("No workout planned for today, so no email was sent.")

send_email(TO_EMAIL, EMAIL_SUBJECT, build_message(user["name"], exercises),
           build_email_html(user["name"], exercises))
print(f"Sent today's workout ({len(exercises)} exercises) to {TO_EMAIL}")
