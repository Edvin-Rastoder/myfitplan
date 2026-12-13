# Project MyFitPlan

## Team 7

- Edvin Rastoder
- Rohan Khatri
- Iurii Onopko
- Maria Belmont

### Information

- Assets folder here in the repo is under ~/Frontend/images

## Open Source Material

### Exercise Database

- https://github.com/yuhonas/free-exercise-db

## Extra Tools Used

### Reminder Tools

- Resend (email)
- Twilio (SMS) (https://www.twilio.com/en-us)

### Internal Database

- SQLite

## Start-up Instructions

### Prerequisites

- Python 3.9 or newer
- Modules: flask, flask-cors, resend, and twilio
- To install modules in a virtual environment on a macOS/Linux machine use the following from the project folder:
  ```
  python3 -m venv .venv
  source .venv/bin/activate
  pip install flask flask-cors resend twilio
  ```
- For Windows:
  ```
  python -m venv .venv
  .venv\Scripts\activate
  pip install flask flask-cors resend twilio
  ```

### 1. Create and initialize the database

- `python Backend/database/db.py init`
- `python Backend/database/db.py migrate`

### 2. Start the app

- The app starts in two parts, using two terminal windows _(each new terminal window needs the virtual environment activated before running these commands)_:

1. Start the server on port 5000:
   `python Backend/app.py`
2. Serve the pages on port 5500:
   `python -m http.server 5500 -d Frontend`

The website should now be deployed at `http://127.0.0.1:5500`. _Note that using localhost:5500 will prevent login from persisting_

### 3. (Optional) .env parameters

To test and utilize reminders functionality, create a .env file in the Backend directory with your own Resend and Twilio keys. You must set the following:

```
RESEND_API_KEY=...
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_FROM_NUMBER=...
```

Then run `python Backend/reminders.py`.

Alternatively you can utilize the following two tests, to create a custom message to specified email and phone number based on the schedule of the registered user with the email or phone number used in the test file _(user with ID 1 is used as fallback)_:

- `python Backend/tests/send_test_email.py`
- `python Backend/tests/send_test_sms.py`

Set the recipient first: `TO_EMAIL` at the top of `send_test_email.py`, and `TO_PHONE` (in `+14085551234` format) at the top of `send_test_sms.py`. Nothing is sent if that user has no workout planned for today.

### (Optional) Run the unit-tests

- `python -m unittest discover -s Backend/tests`
