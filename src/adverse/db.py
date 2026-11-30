"""Data layer: SQLite database with append-only tables.

Records and access-log entries can be inserted but never updated or deleted.
That rule is enforced by database triggers, not just by the app, so no user
(or admin with app access) can edit or remove them (S2, S4, R3, R8).
"""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id      TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    role    TEXT NOT NULL CHECK (role IN ('in_house_lawyer', 'people_ops', 'outside_counsel')),
    token   TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS decision_records (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    vendor_response_id   TEXT NOT NULL UNIQUE,
    candidate_ref        TEXT NOT NULL,
    job_id               TEXT NOT NULL,
    decision             TEXT NOT NULL,
    score                REAL NOT NULL,
    threshold            REAL NOT NULL,
    vendor_explanation   TEXT NOT NULL,
    model_version        TEXT NOT NULL,
    settings_fingerprint TEXT NOT NULL,
    resume_sha256        TEXT NOT NULL,
    captured_at          TEXT NOT NULL,
    sealed_at            TEXT NOT NULL,
    sealed_late          INTEGER NOT NULL DEFAULT 0,
    record_hash          TEXT NOT NULL,
    signature            TEXT NOT NULL,
    signer_public_key    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS access_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id  INTEGER NOT NULL,
    user_id    TEXT,
    user_name  TEXT,
    user_role  TEXT,
    action     TEXT NOT NULL CHECK (action IN ('open', 'denied')),
    at         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS record_access (
    record_id  INTEGER NOT NULL,
    user_id    TEXT NOT NULL,
    expires_at TEXT,
    PRIMARY KEY (record_id, user_id)
);

CREATE TRIGGER IF NOT EXISTS records_no_update
BEFORE UPDATE ON decision_records
BEGIN SELECT RAISE(ABORT, 'decision_records is append-only'); END;

CREATE TRIGGER IF NOT EXISTS records_no_delete
BEFORE DELETE ON decision_records
BEGIN SELECT RAISE(ABORT, 'decision_records is append-only'); END;

CREATE TRIGGER IF NOT EXISTS access_log_no_update
BEFORE UPDATE ON access_log
BEGIN SELECT RAISE(ABORT, 'access_log is append-only'); END;

CREATE TRIGGER IF NOT EXISTS access_log_no_delete
BEFORE DELETE ON access_log
BEGIN SELECT RAISE(ABORT, 'access_log is append-only'); END;
"""


def connect(path):
    """Open the database and make sure the schema exists."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
