"""Twilio voice outbound call helper (hardcoded config).

Prerequisites:
  pip install twilio

This helper initiates a voice call and plays a simple text-to-speech message using TwiML.
In production, host a real publicly reachable endpoint that returns dynamic TwiML.
Here we generate TwiML inline via the 'twiml' parameter (TwiML Bins style) using the 'voice' verb.
"""

from typing import Optional
from twilio.rest import Client
import html

# HARD-CODED (replace with secure storage in real usage)
TWILIO_CONFIG = {
    # WARNING: The following values were hardcoded per user request. Replace before sharing code.
    "ACCOUNT_SID": "", #ADD YOUR ACCOUNT SID
    "AUTH_TOKEN": "",  #Add YOUR AUTH
    "FROM_NUMBER": "Add YOUR FROM NUMBER",  # Twilio purchased number
    "VOICE_URL": "ADD YOUR VOICE URL"  # Default voice URL if using URL-based calls
}


def place_call(to_number: str, message: str) -> Optional[str]:
    """Place an outbound call and speak the provided message.

    Returns the Call SID if successful, else None.
    """
    account_sid = TWILIO_CONFIG["ACCOUNT_SID"]
    auth_token = TWILIO_CONFIG["AUTH_TOKEN"]
    from_number = TWILIO_CONFIG["FROM_NUMBER"]

    client = Client(account_sid, auth_token)
    safe_msg = html.escape(message[:300])  # limit length
    twiml = f"<Response><Say voice='alice'>{safe_msg}</Say></Response>"
    try:
        call = client.calls.create(
            to=to_number,
            from_=from_number,
            twiml=twiml
        )
        print(f"[Twilio] Call initiated SID={call.sid}")
        return call.sid
    except Exception as ex:
        print(f"[Twilio] Call failed: {ex}")
        return None


def place_call_via_url(to_number: str, voice_url: str = None) -> Optional[str]:
    """Place an outbound call using a TwiML URL (no inline message).

    voice_url: If None, uses TWILIO_CONFIG['VOICE_URL'].
    Returns Call SID or None.
    """
    account_sid = TWILIO_CONFIG["ACCOUNT_SID"]
    auth_token = TWILIO_CONFIG["AUTH_TOKEN"]
    from_number = TWILIO_CONFIG["FROM_NUMBER"]
    url = voice_url or TWILIO_CONFIG.get("VOICE_URL")
    client = Client(account_sid, auth_token)
    try:
        call = client.calls.create(
            to=to_number,
            from_=from_number,
            url=url
        )
        print(f"[Twilio] URL Call initiated SID={call.sid}")
        return call.sid
    except Exception as ex:
        print(f"[Twilio] URL Call failed: {ex}")
        return None


if __name__ == "__main__":
    # Example tests (comment out one as needed)
    place_call("+919814049856", "Test critical case notification via Twilio inline TwiML.")
    place_call_via_url("+919814049856")
