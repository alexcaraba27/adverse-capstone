"""S2. Automatic capture. Tests written from the PRD acceptance criteria."""

import sqlite3

import pytest

from conftest import APPLICANT, http


def count(app):
    return app.conn.execute("SELECT COUNT(*) FROM decision_records").fetchone()[0]


def test_each_vendor_response_creates_exactly_one_record(app, server):
    # AC: every response the vendor sends results in exactly one record.
    for i in range(3):
        body = dict(APPLICANT, candidate_ref=f"APP-{i}")
        status, _ = http("POST", f"{server}/capture/vireo", body=body)
        assert status == 200
    assert count(app) == 3


def test_replaying_the_buffer_twice_does_not_duplicate(app):
    # AC (exactly one): a buffered response replayed more than once is still one record.
    app.store_available = False
    app.capture(APPLICANT)
    app.store_available = True
    assert app.replay_buffer() == 1
    assert app.replay_buffer() == 0
    assert count(app) == 1


def test_hiring_system_gets_vendor_response_unchanged(app, server):
    # The capture proxy must not alter what the hiring system receives.
    expected = app.vendor_screen(APPLICANT)
    app.vendor_screen = lambda req: dict(expected)
    status, body = http("POST", f"{server}/capture/vireo", body=APPLICANT)
    assert status == 200
    assert body == expected


def test_outage_still_returns_vendor_response_and_buffers(app, server):
    # AC: if Adverse is unavailable, the hiring system still receives the vendor's response.
    app.store_available = False
    status, body = http("POST", f"{server}/capture/vireo", body=APPLICANT)
    assert status == 200
    assert body["decision"] in ("advance", "reject")
    assert count(app) == 0  # nothing saved yet...
    app.store_available = True
    app.replay_buffer()
    assert count(app) == 1  # ...but captured once Adverse is back


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_no_user_can_edit_or_delete_a_record_through_the_api(app, server, method):
    # AC: no user can create, edit, or delete a record by hand.
    app.capture(APPLICANT)
    status, _ = http(method, f"{server}/records/1", token="lawyer-token", body={"decision": "advance"})
    assert status == 405
    assert count(app) == 1


def test_no_manual_create_endpoint(app, server):
    status, _ = http("POST", f"{server}/records", token="lawyer-token", body={"decision": "advance"})
    assert status == 405
    assert count(app) == 0


def test_database_refuses_update_and_delete(app):
    # Even with direct database access through the app, records can't be changed.
    app.capture(APPLICANT)
    with pytest.raises(sqlite3.IntegrityError):
        app.conn.execute("UPDATE decision_records SET decision = 'advance' WHERE id = 1")
    with pytest.raises(sqlite3.IntegrityError):
        app.conn.execute("DELETE FROM decision_records WHERE id = 1")


def test_capture_rejects_request_missing_fields(app, server):
    # Negative case: a malformed request is refused and creates no record.
    status, body = http("POST", f"{server}/capture/vireo", body={"candidate_ref": "APP-1"})
    assert status == 400
    assert "resume_text" in body["error"]
    assert count(app) == 0
