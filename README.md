# OnCall Notification System

A simple Node.js + Python solution to notify engineers of critical cases in a queue.

## Features
- Node.js Express API `/new-case` triggers Python notification script
- Python script checks SLA, finds engineer, sends email and makes Twilio voice call
- Static engineer schedule JSON
- HARD-CODED configuration (demo only)
- Modular, error-handling, logging, future-ready

## Setup Instructions

### 1. Install dependencies
```
cd node
npm install express dotenv
cd ../python
pip install requests pytz twilio
```

### 2. (Skipped) Environment variables
Project uses hardcoded values inside `python/notify_engineer.py` and `python/twilio_call_helper.py` (NOT FOR PRODUCTION).

### 3. Run the server
```
cd ../node
node server.js
```

### 4. Test the API
```
curl -X POST http://localhost:3000/new-case -H "Content-Type: application/json" -d '{"queueName":"CHD India","caseId":"CASE12345"}'
```

## File Structure
- `node/server.js`: Express API server
- `node/.env.example`: Example environment variables
- `python/notify_engineer.py`: Notification logic
- `python/engineers.json`: Sample engineer schedule
- `.github/copilot-instructions.md`: Project checklist

## Notes
- Twilio voice implemented (`twilio_call_helper.py`).
- Hardcoded config is for demo only; replace with env vars before production.
- Error handling and logging included for debugging.
- Ready for future DB integration and cloud migration.

### Twilio Voice Call Flow
Two modes are supported:

1. URL-based voice prompt (preferred for production):
	- Set `VOICE_URL` in `twilio_call_helper.py` (currently `http://demo.twilio.com/docs/voice.xml`).
	- `notify_engineer.py` will first attempt `place_call_via_url`.
2. Inline TwiML fallback:
	- If URL call fails, it generates TwiML with `<Say voice='alice'>` and retries.

Order of attempts: URL -> Inline TwiML -> Placeholder log.
Configure hardcoded credentials in `python/twilio_call_helper.py` (ACCOUNT_SID, AUTH_TOKEN, FROM_NUMBER, VOICE_URL).
On success it logs the Call SID; otherwise it falls back progressively.

To test Twilio helper directly:
```
cd python
python twilio_call_helper.py
```

To trigger via full flow:
```
curl -X POST http://localhost:3000/new-case -H "Content-Type: application/json" -d '{"queueName":"CHD India","caseId":"CASE12345"}'
```

## Removing Azure Dependencies
Azure Communication Services artifacts were removed to simplify the project. If you previously installed Azure SDK packages and want to prune them:
```
pip uninstall azure-communication-phonenumbers azure-identity azure-communication-callautomation -y
```
You can safely delete any lingering Azure-related files if still present.

## Security Warning
Hardcoding credentials is unsafe. Before sharing or deploying:
1. Move secrets to environment variables.
2. Add a `config.py` or `.env` + `python-dotenv` loader.
3. Rotate any credentials used during testing.

## Troubleshooting

### I only see `[Twilio Placeholder]` and no real call
Cause: The `twilio` Python package wasn't installed or the helper import failed.
Fix:
```
cd python
pip install twilio
```
Re-run:
```
python notify_engineer.py "CHD India" "CASE12345"
```
You should now see lines starting with `[Call] Initiating Twilio URL-based call...` and a `SID=` value.

### Got a Call SID but phone never rang
If you're on a Twilio trial account:
- Verify the destination number is verified in the Twilio Console.
- Trial calls may have a preamble and require answering; check device volume/network.
- Confirm the `FROM_NUMBER` matches a purchased (not released) Twilio number.

### Inline TwiML not attempted
The script first tries URL-based call. If that succeeds, it won't attempt inline.
To force inline TwiML for a test, temporarily change `VOICE_URL` to an invalid URL so the first attempt fails.

### Multiple Python environments
Ensure the server uses the same interpreter where you installed dependencies. Current venv path shown in logs: `.venv/` under project root. If Node runs `python` that resolves to system Python, adjust `server.js` to call the full path of `.venv\\Scripts\\python.exe`.

### Rotate credentials
If calls suddenly fail, credentials may have been rotated or revoked. Update both `notify_engineer.py` and `twilio_call_helper.py` hardcoded values (temporary demo approach) or migrate to environment variables.
