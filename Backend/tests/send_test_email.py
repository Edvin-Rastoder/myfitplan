
# Demo file for sending a message to the specified user's email
# Pulls their workout infromation from the datbase
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # Backend/, so database and reminders import
from database.db import connect
from reminders import (EMAIL_SUBJECT, build_email_html, build_message,
                       get_todays_exercises, load_env_file, send_email)

TO_EMAIL = "onopkoiurii@gmail.com"  # who gets the email
USER_ID = 1                         # whose workout plan to send (users.user_id)


load_env_file()

with connect() as conn:
    user = conn.execute("SELECT name FROM users WHERE user_id = ?", (USER_ID,)).fetchone()
    if user is None:
        raise SystemExit(f"No user with user_id {USER_ID}")
    exercises = get_todays_exercises(conn, USER_ID, date.today())

if not exercises:
    raise SystemExit("No workout planned for today, so no email was sent.")

send_email(TO_EMAIL, EMAIL_SUBJECT, build_message(user["name"], exercises),
           build_email_html(user["name"], exercises))
print(f"Sent today's workout ({len(exercises)} exercises) to {TO_EMAIL}")
