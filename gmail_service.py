import os
import json
from cryptography.fernet import Fernet, InvalidToken
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from database import get_db

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def _fernet():
    key = os.getenv("FERNET_KEY")
    if not key:
        raise RuntimeError("FERNET_KEY is missing from .env")
    return Fernet(key.encode())

def make_flow(redirect_uri):
    client_file = os.getenv("GOOGLE_CLIENT_SECRETS_FILE", "credentials.json")
    if not os.path.exists(client_file):
        raise FileNotFoundError("credentials.json not found. Add your Google OAuth Desktop/Web client file.")
    flow = Flow.from_client_secrets_file(client_file, scopes=SCOPES)
    flow.redirect_uri = redirect_uri
    return flow

def save_credentials(user_id, credentials):
    encrypted = _fernet().encrypt(credentials.to_json().encode()).decode()
    with get_db() as db:
        db.execute("""
            INSERT INTO gmail_accounts(user_id, encrypted_credentials)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET encrypted_credentials=excluded.encrypted_credentials,
            connected_at=CURRENT_TIMESTAMP
        """, (user_id, encrypted))

def load_credentials(user_id):
    with get_db() as db:
        row = db.execute("SELECT encrypted_credentials FROM gmail_accounts WHERE user_id=?", (user_id,)).fetchone()
    if not row:
        return None
    try:
        raw = _fernet().decrypt(row["encrypted_credentials"].encode()).decode()
        info = json.loads(raw)
        creds = Credentials.from_authorized_user_info(info, SCOPES)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            save_credentials(user_id, creds)
        return creds
    except (InvalidToken, ValueError, KeyError):
        return None

def disconnect_gmail(user_id):
    with get_db() as db:
        db.execute("DELETE FROM gmail_accounts WHERE user_id=?", (user_id,))


def fetch_recent_messages(user_id, max_results=100):
    creds = load_credentials(user_id)

    if not creds:
        raise RuntimeError("Gmail is not connected. Connect Gmail first.")

    service = build(
        "gmail",
        "v1",
        credentials=creds,
        cache_discovery=False
    )

    # Fetch recent emails without restricting by keywords.
    result = service.users().messages().list(
        userId="me",
        q="newer_than:90d",
        maxResults=max_results
    ).execute()

    messages = result.get("messages", [])
    output = []

    for item in messages:
        msg = service.users().messages().get(
            userId="me",
            id=item["id"],
            format="full"
        ).execute()

        headers = msg.get("payload", {}).get("headers", [])

        header_map = {
            h["name"].lower(): h["value"]
            for h in headers
        }

        labels = msg.get("labelIds", [])

        direction = (
            "sent" if "SENT" in labels else "received"
        )

        output.append({
            "id": item["id"],
            "subject": header_map.get("subject", "(No subject)"),
            "sender": header_map.get("from", ""),
            "recipient": header_map.get("to", ""),
            "cc": header_map.get("cc", ""),
            "date": header_map.get("date", ""),
            "snippet": msg.get("snippet", ""),
            "direction": direction,
            "body": _extract_body(msg.get("payload", {}))
        })

    return output

def _extract_body(payload):
    import base64
    data = payload.get("body", {}).get("data")
    if data:
        try:
            return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore")
        except Exception:
            pass
    chunks = []
    for part in payload.get("parts", []) or []:
        chunks.append(_extract_body(part))
    return "\n".join(chunks)
