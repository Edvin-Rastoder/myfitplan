# Constraints on the twilio and resend:
# 
#   Since both are free trial, they only support linked developer emails and phone numbers
#   I will purchase tokens if needed later, according to our demonstration plan
#   Otherwise, if you want to test it out, use your RESEND and TWILIO API informaiton
#   or contact me on Discord

import html
import os
from datetime import date
from pathlib import Path

import resend
from twilio.rest import Client

from database.db import connect

ENV_PATH = Path(__file__).resolve().parent / ".env"

# Default account for development in Resend
DEFAULT_FROM_EMAIL = "MyFitPlan <onboarding@resend.dev>"
EMAIL_SUBJECT = "Your MyFitPlan workout is today"

# Where the email's link points; set MYFITPLAN_APP_URL in .env once the site is hosted
DEFAULT_APP_URL = "http://127.0.0.1:5500"


def load_env_file(path=ENV_PATH):
    # Copy KEY=value lines from Backend/.env into the environment
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def send_email(to, subject, text, html_body=None):
    # text is the plain version; mail apps that can't show HTML fall back to it
    resend.api_key = os.environ["RESEND_API_KEY"]
    params: resend.Emails.SendParams = {
        "from": os.environ.get("RESEND_FROM_EMAIL") or DEFAULT_FROM_EMAIL,
        "to": [to],
        "subject": subject,
        "text": text,
    }

    if html_body:
        params["html"] = html_body

    resend.Emails.send(params)


def send_sms(to, body):
    client = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
    client.messages.create(to=to, from_=os.environ["TWILIO_FROM_NUMBER"], body=body)


def get_todays_exercises(conn, user_id, today):
    # retrieves user exercises for today (if not a workout day -> empty)
    rows = conn.execute("""
        SELECT we.exercise_name, we.sets_count, we.repetitions_count
        FROM workout_exercises we
        JOIN workout_days wd ON wd.workout_day_id = we.workout_day_id
        WHERE wd.plan_id = (SELECT MAX(plan_id) FROM workout_plans WHERE user_id = ?)
        AND wd.weekday = ?
        ORDER BY we.workout_exercise_id
    """, (user_id, today.isoweekday())).fetchall()  # fills the ?s in order: user_id, then today's weekday (1 = Mon ... 7 = Sun)


    exercises = []
    for row in rows:
        exercises.append({
            "name": row["exercise_name"],
            "sets": row["sets_count"],
            "reps": row["repetitions_count"],
        })

    return exercises


def build_message(name, exercises):
    # plain text, used for SMS and as the fallback part of the email
    greeting = f"Hi {name}" if name else "Hi there"
    names = ", ".join(exercise["name"] for exercise in exercises)
    return f"{greeting}, you have the following workout planned for today: {names}. Open MyFitPlan to get started!"


def build_email_html(name, exercises):
    # HTML version of the reminder: greeting, list of exercises, link to start
    app_url = os.environ.get("MYFITPLAN_APP_URL") or DEFAULT_APP_URL
    greeting = f"Hi {html.escape(name)}" if name else "Hi there"

    items = ""
    for exercise in exercises:
        items += f"<li><b>{html.escape(exercise['name'])}</b>: {exercise['sets']} sets &times; {exercise['reps']} reps</li>\n"

    return f"""<div style="font-family: Helvetica, Arial, sans-serif;">
<p>{greeting}, here's your workout for today:</p>
<ul>
{items}</ul>
<p><a href="{app_url}/trackworkout.html" style="color: #D85A30;">Start your workout</a></p>
</div>"""


def send_workout_reminders():

    with connect() as conn:
        email_users = conn.execute("""
            SELECT user_id, name, email FROM users
            WHERE email_reminders_enabled = 1 AND email IS NOT NULL
        """).fetchall()
        
        sms_users = conn.execute("""
            SELECT user_id, name, phone FROM users
            WHERE sms_reminders_enabled = 1 AND phone IS NOT NULL
        """).fetchall()

        # collecting tuples (user + their workout) for each of the methods to go over
        email_reminders = []
        sms_reminders = []
        
        for user in email_users:
          email_reminders.append((user, get_todays_exercises(conn, user["user_id"], date.today())))
        
        for user in sms_users:
          sms_reminders.append((user, get_todays_exercises(conn, user["user_id"], date.today())))

    # first pass: emails
    for user, exercises in email_reminders:
        if not exercises:
            continue  # no workout today
        try:
            send_email(user["email"], EMAIL_SUBJECT, build_message(user["name"], exercises),
                       build_email_html(user["name"], exercises))
            print("Emailed", user["email"])
        except Exception as error:
            print(f"Could not email {user['email']}: {error}")

    # second pass: texts
    for user, exercises in sms_reminders:
        if not exercises:
            continue  # no workout today
        try:
            send_sms(user["phone"], build_message(user["name"], exercises))
            print("Texted", user["phone"])
        except Exception as error:
            print(f"Could not text {user['phone']}: {error}")

# sends out the workout reminders 
if __name__ == "__main__":
    load_env_file()
    send_workout_reminders()
