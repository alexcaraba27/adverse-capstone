"""S3. Verify a record hasn't changed. Tests written from the PRD acceptance criteria."""

import json

from adverse import seal
from adverse.verify_cli import main as verify_cli
from conftest import APPLICANT, http


def tamper(app, sql):
    """Simulate someone with raw database access: drop the guard trigger, then edit."""
    app.conn.execute("DROP TRIGGER records_no_update")
    app.conn.execute(sql)
    app.conn.commit()


def test_record_shows_seal_and_verifies(app, server):
    # AC: each record shows its seal and whether it currently verifies.
    app.capture(APPLICANT)
    status, record = http("GET", f"{server}/records/1", token="lawyer-token")
    assert status == 200
    assert record["record_hash"] and record["signature"]
    assert record["verification"]["status"] == "Verified"


def test_changed_decision_shows_failed_verification_not_hidden(app, server):
    # AC: if any part no longer matches its seal, it's shown as "Failed verification", never hidden.
    app.capture(APPLICANT)
    tamper(app, "UPDATE decision_records SET decision = 'advance', score = 0.99 WHERE id = 1")
    status, record = http("GET", f"{server}/records/1", token="lawyer-token")
    assert status == 200  # still shown
    assert record["verification"]["status"] == "Failed verification"
    _, page = http("GET", f"{server}/records/1/view?token=lawyer-token")
    assert "Failed verification" in page


def test_changed_explanation_fails_verification(app):
    app.capture(APPLICANT)
    tamper(app, "UPDATE decision_records SET vendor_explanation = 'Strong candidate.' WHERE id = 1")
    record = dict(app.conn.execute("SELECT * FROM decision_records WHERE id = 1").fetchone())
    ok, _ = seal.verify(record)
    assert not ok


def test_forged_hash_fails_on_signature(app):
    # Someone edits the record AND recomputes the hash; the signature still won't match.
    app.capture(APPLICANT)
    row = dict(app.conn.execute("SELECT * FROM decision_records WHERE id = 1").fetchone())
    row["decision"] = "advance"
    row["record_hash"] = seal.record_hash(row)
    ok, reason = seal.verify(row)
    assert not ok
    assert "Signature" in reason


def test_third_party_can_verify_without_an_account(app, server, tmp_path):
    # AC: a third party can verify the record without an Adverse account.
    app.capture(APPLICANT)
    status, bundle = http("GET", f"{server}/verify/1")  # no token
    assert status == 200
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps(bundle))
    assert verify_cli(["verify", str(path)]) == 0

    bundle["score"] = 0.99  # tampered copy must fail offline too
    path.write_text(json.dumps(bundle))
    assert verify_cli(["verify", str(path)]) == 1
