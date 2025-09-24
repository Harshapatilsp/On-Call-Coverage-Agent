import sys
import json
import os
import pytz
from datetime import datetime
import time
from typing import Optional

try:
    from twilio_call_helper import place_call as twilio_place_call, place_call_via_url as twilio_place_call_url
except ImportError as imp_err:
    # Provide explicit guidance if Twilio helper (and likely twilio pkg) not available
    print("[Init] Twilio helper import failed. Install dependency with: pip install twilio (error: {} )".format(imp_err))
    twilio_place_call = None
    twilio_place_call_url = None

# HARD-CODED CONFIG (Demo only - do NOT use in production)
CONFIG = {
    "TWILIO_ACCOUNT_SID": "",
    "TWILIO_AUTH_TOKEN": "",
    "TWILIO_PHONE_NUMBER": "",
    "EMAIL_SENDER": "alerts@example.com",
    "EMAIL_PASSWORD": "dummy_password",
    "TWILIO_VOICE_URL": "http://demo.twilio.com/docs/voice.xml"
}

TWILIO_ACCOUNT_SID = CONFIG["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH_TOKEN = CONFIG["TWILIO_AUTH_TOKEN"]
TWILIO_PHONE_NUMBER = CONFIG["TWILIO_PHONE_NUMBER"]
EMAIL_SENDER = CONFIG["EMAIL_SENDER"]
EMAIL_PASSWORD = CONFIG["EMAIL_PASSWORD"]
TWILIO_VOICE_URL = CONFIG["TWILIO_VOICE_URL"]

QUEUE_TIMEZONE = 'Asia/Kolkata'

# Retry decorator
def retry(func):
    def wrapper(*args, **kwargs):
        for attempt in range(3):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                print(f"Attempt {attempt+1} failed: {e}")
                time.sleep(2)
        print("All attempts failed.")
        return None
    return wrapper

@retry
def send_email(to_email: str, subject: str, body: str) -> bool:
    """Placeholder email sending.
    Future implementation: Use ACS Email (if enabled) or another SMTP service.
    """
    print(f"[Email Placeholder] to={to_email} subject={subject}\n{body}")
    return True

@retry
def make_call(phone: str, message: str) -> bool:
    """Twilio call attempt order: URL-based -> inline TwiML -> placeholder."""
    if twilio_place_call_url and TWILIO_VOICE_URL and TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER:
        print("[Call] Initiating Twilio URL-based call...")
        sid = twilio_place_call_url(phone, TWILIO_VOICE_URL)
        if sid:
            print(f"[Call] Twilio URL call SID={sid}")
            return True
        print("[Call] URL call failed, trying inline TwiML.")
    if twilio_place_call and TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER:
        print("[Call] Initiating Twilio inline TwiML call...")
        sid = twilio_place_call(phone, message)
        if sid:
            print(f"[Call] Twilio inline call SID={sid}")
            return True
        print("[Call] Inline call failed, using placeholder.")
    if TWILIO_PHONE_NUMBER:
        print(f"[Twilio Placeholder] from={TWILIO_PHONE_NUMBER} to={phone} msg='{message[:60]}...'")
        return True
    print(f"[NO PROVIDER CONFIGURED] Would call {phone} with message: {message}")
    return False

def get_current_time():
    tz = pytz.timezone(QUEUE_TIMEZONE)
    return datetime.now(tz)

def get_engineer_on_shift(engineers, now):
    """Return engineer whose shift covers 'now'. Supports overnight shifts (e.g. 17:00-01:00).

    Fallback order:
      1. Exact match of current time in shift window.
      2. If none, pick next upcoming shift (earliest start after now).
      3. Else default to first engineer (safety fallback).
    """
    tz = now.tzinfo

    def parse_shift(shift_str):
        start_s, end_s = shift_str.split('-')
        start_h, start_m = map(int, start_s.split(':'))
        end_h, end_m = map(int, end_s.split(':'))
        start_dt = now.replace(hour=start_h, minute=start_m, second=0, microsecond=0)
        end_dt = now.replace(hour=end_h, minute=end_m, second=0, microsecond=0)
        overnight = False
        if end_dt <= start_dt:  # crosses midnight
            end_dt = end_dt + timedelta(days=1)
            overnight = True
        return start_dt, end_dt, overnight

    from datetime import timedelta
    matches = []
    upcoming = []
    for eng in engineers:
        try:
            start_dt, end_dt, overnight = parse_shift(eng['shift'])
        except Exception as e:
            print(f"[ShiftParseError] engineer={eng.get('name')} shift={eng.get('shift')} err={e}")
            continue
        # Determine if current time falls in window (consider now maybe after midnight for overnight shift)
        in_window = start_dt <= now < end_dt
        if in_window:
            matches.append((start_dt, end_dt, eng))
        elif now < start_dt:
            upcoming.append((start_dt, eng))
    if matches:
        # If multiple (rare), choose one with earliest end (shortest remaining window)
        matches.sort(key=lambda x: x[1])
        chosen = matches[0][2]
        print(f"[ShiftSelect] Exact match: {chosen['name']} shift={chosen['shift']}")
        return chosen
    if upcoming:
        upcoming.sort(key=lambda x: x[0])
        chosen = upcoming[0][1]
        print(f"[ShiftSelect] No active shift; upcoming chosen: {chosen['name']} shift={chosen['shift']}")
        return chosen
    print("[ShiftSelect] Fallback to first engineer (no match / parse errors)")
    return engineers[0]


def build_notification_message(queue_name: str, case_id: str, sla_minutes_left: int, engineer_name: str) -> str:
    return (
        f"Critical Case Alert\n"
        f"Queue: {queue_name}\nCase ID: {case_id}\nEngineer: {engineer_name}\n"
        f"SLA minutes left: {sla_minutes_left}\nAction: Please acknowledge within 5 minutes."
    )

def main():
    if len(sys.argv) < 3:
        print("Usage: notify_engineer.py <queueName> <caseId> [engineerOverride]")
        sys.exit(1)
    queue_name = sys.argv[1]
    case_id = sys.argv[2]
    engineer_override = sys.argv[3] if len(sys.argv) > 3 else None
    print(f"Processing case {case_id} in queue {queue_name}")
    now = get_current_time()
    print(f"Current time in {QUEUE_TIMEZONE}: {now}")
    # Simulate SLA check
    sla_minutes_left = 25
    print(f"SLA minutes left: {sla_minutes_left}")
    if sla_minutes_left < 30:
        with open(os.path.join(os.path.dirname(__file__), 'engineers.json')) as f:
            engineers = json.load(f)
        if engineer_override:
            # Case-insensitive substring match on name
            lowered = engineer_override.lower()
            filtered = [e for e in engineers if lowered in e['name'].lower()]
            if filtered:
                engineer = filtered[0]
                print(f"[Override] Engineer forced to: {engineer['name']}")
            else:
                print(f"[Override] No engineer matched '{engineer_override}', falling back to shift selection")
                engineer = get_engineer_on_shift(engineers, now)
        else:
            engineer = get_engineer_on_shift(engineers, now)
        print(f"Engineer on shift: {engineer['name']}")
        subject = f"Critical Case {case_id} in {queue_name} (SLA {sla_minutes_left}m)"
        body = build_notification_message(queue_name, case_id, sla_minutes_left, engineer['name'])
        send_email(engineer['email'], subject, body)
        make_call(engineer['phone'], body)
    else:
        print("SLA > 30 mins, no notification sent.")

if __name__ == "__main__":
    main()
