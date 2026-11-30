"""S4. See who opened a record. Tests written from the PRD acceptance criteria."""

import sqlite3

import pytest

from adverse.service import AccessDenied
from conftest import APPLICANT, http


def log_rows(app):
    return [dict(r) for r in app.conn.execute("SELECT * FROM access_log ORDER BY id")]


def test_opening_a_record_logs_name_role_and_time(app, server):
    # AC: opening a record adds an entry with the person's name, role, and time.
    app.capture(APPLICANT)
    http("GET", f"{server}/records/1", token="lawyer-token")
    rows = log_rows(app)
    assert len(rows) == 1
    assert rows[0]["user_name"] == "Dana Reyes"
    assert rows[0]["user_role"] == "in_house_lawyer"
    assert rows[0]["action"] == "open"
    assert rows[0]["at"]


def test_log_entry_is_written_before_the_record_is_returned(app):
    # AC: the entry is added BEFORE the record is shown.
    # If logging fails, the record must not be returned.
    app.capture(APPLICANT)
    app.conn.execute("DROP TABLE access_log")
    with pytest.raises(sqlite3.OperationalError):
        app.open_record("lawyer-token", 1)


def test_denied_attempts_are_logged(app, server):
    # AC: denied attempts are also logged.
    app.capture(APPLICANT)
    status, _ = http("GET", f"{server}/records/1", token="counsel-token")
    assert status == 403
    rows = log_rows(app)
    assert len(rows) == 1
    assert rows[0]["action"] == "denied"
    assert rows[0]["user_name"] == "Jordan Lee"


def test_log_entries_cannot_be_edited_or_deleted(app):
    # AC: no one can edit or delete log entries, including admins.
    app.capture(APPLICANT)
    app.open_record("lawyer-token", 1)
    with pytest.raises(sqlite3.IntegrityError):
        app.conn.execute("UPDATE access_log SET user_name = 'Nobody' WHERE id = 1")
    with pytest.raises(sqlite3.IntegrityError):
        app.conn.execute("DELETE FROM access_log WHERE id = 1")


def test_access_log_endpoint_shows_who_opened_it(app, server):
    app.capture(APPLICANT)
    http("GET", f"{server}/records/1", token="lawyer-token")
    http("GET", f"{server}/records/1", token="counsel-token")
    status, log = http("GET", f"{server}/records/1/access-log", token="lawyer-token")
    assert status == 200
    assert [(r["user_name"], r["action"]) for r in log] == [("Dana Reyes", "open"), ("Jordan Lee", "denied")]


def test_no_login_means_no_record(app, server):
    # Negative case: missing or bad token gets 401 and never sees the record.
    app.capture(APPLICANT)
    status, body = http("GET", f"{server}/records/1")
    assert status == 401
    assert "decision" not in body
    status, _ = http("GET", f"{server}/records/1", token="made-up-token")
    assert status == 401


def test_outside_counsel_with_expired_grant_is_denied(app):
    # Access rule: outside counsel only sees records they were granted, until it expires.
    app.capture(APPLICANT)
    app.conn.execute("INSERT INTO record_access VALUES (1, 'u-counsel', '2000-01-01T00:00:00+00:00')")
    with pytest.raises(AccessDenied):
        app.open_record("counsel-token", 1)
    app.conn.execute("DELETE FROM record_access")
    app.conn.execute("INSERT INTO record_access VALUES (1, 'u-counsel', '2999-01-01T00:00:00+00:00')")
    assert app.open_record("counsel-token", 1)["id"] == 1
