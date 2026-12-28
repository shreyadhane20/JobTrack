import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = "jobtrack.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            job_link TEXT DEFAULT '',
            location TEXT DEFAULT '',
            applied_date TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Applied',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            application_id INTEGER,
            interview_date TEXT DEFAULT '',
            interview_type TEXT DEFAULT '',
            details TEXT DEFAULT '',
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE SET NULL
        );
        CREATE TABLE IF NOT EXISTS status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            application_id INTEGER NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            source TEXT DEFAULT 'Manual',
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS processed_emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            gmail_message_id TEXT NOT NULL,
            subject TEXT,
            sender TEXT,
            received_at TEXT,
            application_id INTEGER,
            suggested_status TEXT,
            suggested_company TEXT,
            suggested_role TEXT,
            suggested_interview_date TEXT,
            snippet TEXT,
            decision TEXT DEFAULT 'Pending',
            UNIQUE(user_id, gmail_message_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE SET NULL
        );
        CREATE TABLE IF NOT EXISTS gmail_accounts (
            user_id INTEGER PRIMARY KEY,
            encrypted_credentials TEXT NOT NULL,
            connected_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)
