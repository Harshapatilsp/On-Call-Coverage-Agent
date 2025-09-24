"""ACS Call Automation helper (hardcoded config variant).

Prerequisites:
  pip install azure-communication-callautomation

This module provides a simple function to place an outbound PSTN call to an engineer
and play (text-to-speech) a notification message.

Note: In production you must expose a callback URL to handle events (call connected, media completed,
call ended, etc.). Here we assume fire-and-forget for demo purposes.
"""

from typing import Optional
from azure.communication.callautomation import (
    CallAutomationClient,
    CallInvite,
    PhoneNumberIdentifier,
    CallMediaRecognizeChoiceOptions,
)

# Hardcoded configuration placeholder (replace with secure mechanism for real use)
CALL_AUTOMATION_CONFIG = {
    "ACS_CONNECTION_STRING": "endpoint=https://example.communication.azure.com/;accesskey=HARDCODED_KEY",
    "CALLBACK_URL": "https://example.com/api/call-events"  # placeholder - not actually invoked in this demo
}


def _client() -> CallAutomationClient:
    return CallAutomationClient.from_connection_string(CALL_AUTOMATION_CONFIG["ACS_CONNECTION_STRING"])


def start_outbound_call(from_phone: str, to_phone: str, message: str) -> Optional[str]:
    """Initiate an outbound call and attempt to play a TTS message.

    Returns call connection id on success, None on failure.
    """
    try:
        client = _client()
        invite = CallInvite(target=PhoneNumberIdentifier(to_phone), source_caller_id=PhoneNumberIdentifier(from_phone))
        call_poller = client.create_call(invite=invite, callback_url=CALL_AUTOMATION_CONFIG["CALLBACK_URL"])
        call_connection = call_poller.result()
        call_connection_id = call_connection.call_connection_id
        print(f"[ACS CallAutomation] Call initiated. Connection ID: {call_connection_id}")

        # Basic TTS playback (simple approach using play_text)
        try:
            content = f"Alert. {message}"[:250]  # limit length
            call_connection.get_call_media().play_text_to_all(content)
            print("[ACS CallAutomation] Text-to-speech playback requested.")
        except Exception as media_ex:
            print(f"[ACS CallAutomation] Media playback error: {media_ex}")
        return call_connection_id
    except Exception as ex:
        print(f"[ACS CallAutomation] Failed to start call: {ex}")
        return None


if __name__ == "__main__":
    # Simple manual test placeholder
    start_outbound_call("+18005550199", "+18005550111", "Test critical case notification.")
