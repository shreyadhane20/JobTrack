# JobTrack – Gmail-Based Job Application Tracker

A local Flask + SQLite project for tracking applications and reviewing job-related Gmail updates.

## Features
- User registration and login
- Add, edit, delete, search and filter job applications
- Dashboard counts
- Interview tracker
- Gmail OAuth connection with **read-only** permission
- Scan up to 50 recent matching emails from the last 90 days
- Rule-based email status suggestions
- Manual review before any application is changed
- Status history and CSV export
- Gmail OAuth credentials encrypted in SQLite using Fernet

## 1. Requirements
- Python 3.11+
- Google account
- Internet connection for Google OAuth and Gmail API

## 2. Open project in VS Code
Open the `JobTrack_Gmail` folder in VS Code. In the terminal:

```bash
python -m venv venv
```

Windows:
```bash
venv\\Scripts\\activate
```

Install packages:
```bash
pip install -r requirements.txt
```

## 3. Create environment file
Copy `.env.example` to `.env`.

Generate a Fernet key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
Put the generated value in `FERNET_KEY`. Set a long random `SECRET_KEY` too.

## 4. Configure Gmail API
1. Open https://console.cloud.google.com/
2. Create a Google Cloud project.
3. Enable **Gmail API**.
4. Configure OAuth consent screen. Add your Google account as a test user while the app is in Testing.
5. Create OAuth Client ID credentials. Choose **Web application**.
6. Add this authorized redirect URI exactly:
   `http://127.0.0.1:5000/gmail/callback`
7. Download the client JSON and save it in this folder as `credentials.json`.
8. In `.env`, set `GOOGLE_CLIENT_SECRETS_FILE=credentials.json`.

For local development the app uses HTTP loopback. Do not deploy this development setup publicly.

## 5. Run
```bash
python app.py
```
Open http://127.0.0.1:5000 and register a JobTrack account.

## 6. Use Gmail scanning
1. Open Gmail from the JobTrack navigation.
2. Click Connect Gmail and approve the read-only permission.
3. Open Review emails and click Scan Gmail.
4. Review each suggested status/company/role.
5. Select an existing application or enter company and role for a new one.
6. Click Approve update. No status changes happen before approval.

## Important limitations
- This is a local MVP. The app must be running when you scan Gmail; it does not run in the background while your computer is off.
- Email parsing uses keyword rules, not AI. It may miss unusual wording or misclassify an email. Always review before approval.
- Company is guessed from the sender's email domain. This can be wrong for recruiting agencies and shared mail providers.
- Role extraction only works when the email contains a clear label such as `Position: Python Developer`.
- Interview dates are extracted only from explicit `YYYY-MM-DD` dates in the message body.
- The app currently scans a maximum of 50 matching emails per scan from the last 90 days.
- Gmail token encryption depends on keeping `FERNET_KEY` secret and stable. If you lose it, saved Gmail connections cannot be decrypted; reconnect Gmail.
- This is a learning/demo application, not a production security-hardened service. Use a unique password and never upload `.env`, `credentials.json`, the database, or OAuth tokens to GitHub.

## Troubleshooting
- `credentials.json not found`: download the OAuth client JSON and place it beside `app.py`.
- `redirect_uri_mismatch`: ensure the Google Cloud redirect URI exactly matches `http://127.0.0.1:5000/gmail/callback`, and open the app using `127.0.0.1`, not `localhost`.
- `access_denied`: ensure your Gmail account is added as a test user in the OAuth consent screen.
- `FERNET_KEY is missing`: copy `.env.example` to `.env` and add a generated key.
- `python app.py` exits immediately: ensure you run it from this project folder and that the `if __name__ == "__main__"` section remains in `app.py`.
