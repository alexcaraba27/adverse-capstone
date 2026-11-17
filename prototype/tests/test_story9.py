"""D11 — Story 9: Correct or void a decision record without erasing the original.

Each test is named for the acceptance criterion (AC1–AC4) it checks.
Expected results come from the backlog criteria in docs/backlog.md.
"""
from datetime import datetime

import pytest

from tests.conftest import payload

REQUIRED_FIELDS = ["candidate_id", "job_role", "ai_tool", "decision", "decision_date", "reviewer_name"]


def _create(client, **over):
    r = client.post("/records", json=payload(**over))
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _correct(client, rid, **body):
    body.setdefault("reason", "Typo in original entry")
    body.setdefault("actor_name", "HR Admin")
    return client.patch(f"/records/{rid}", json=body)


# ---------- AC1: creation requires all fields; rejects missing or unknown ----------

def test_ac1_complete_record_is_accepted(client):
    r = client.post("/records", json=payload())
    assert r.status_code == 201
    body = r.json()
    for f in REQUIRED_FIELDS:
        assert body[f] == payload()[f]


@pytest.mark.parametrize("missing", REQUIRED_FIELDS)
def test_ac1_missing_required_field_is_rejected(client, missing):
    data = payload()
    del data[missing]
    r = client.post("/records", json=data)
    assert r.status_code == 422
    assert client.get("/records").json() == []  # nothing was stored


def test_ac1_unrecognized_field_is_rejected(client):
    r = client.post("/records", json=payload(ai_score=0.97))
    assert r.status_code == 422
    assert client.get("/records").json() == []


def test_ac1_decision_outside_allowed_values_is_rejected(client):
    r = client.post("/records", json=payload(decision="maybe"))
    assert r.status_code == 422


# ---------- AC2: correction needs reason + author; original survives ----------

@pytest.mark.parametrize("missing", ["reason", "actor_name"])
def test_ac2_correction_without_reason_or_author_is_rejected(client, missing):
    rid = _create(client)
    body = {"decision": "reject", "reason": "Wrong outcome", "actor_name": "HR Admin"}
    del body[missing]
    r = client.patch(f"/records/{rid}", json=body)
    assert r.status_code == 422
    rec = client.get(f"/records/{rid}").json()
    assert rec["current"]["decision"] == "advance"
    assert rec["corrections"] == []


def test_ac2_correction_changes_current_but_original_is_unchanged(client):
    rid = _create(client, decision="advance", job_role="SWE II")
    r = _correct(client, rid, decision="reject", job_role="SWE III")
    assert r.status_code == 200
    rec = client.get(f"/records/{rid}").json()
    assert rec["current"]["decision"] == "reject"
    assert rec["current"]["job_role"] == "SWE III"
    assert rec["original"]["decision"] == "advance"
    assert rec["original"]["job_role"] == "SWE II"


# ---------- AC3: ordered history with reason/author/timestamp; no deletes ----------

def test_ac3_history_is_ordered_with_reason_author_and_timestamp(client):
    rid = _create(client)
    _correct(client, rid, job_role="Role v2", reason="first fix", actor_name="Ana")
    _correct(client, rid, job_role="Role v3", reason="second fix", actor_name="Ben")
    history = client.get(f"/records/{rid}").json()["corrections"]
    assert [c["reason"] for c in history] == ["first fix", "second fix"]
    assert [c["actor_name"] for c in history] == ["Ana", "Ben"]
    stamps = [datetime.fromisoformat(c["created_at"].replace("Z", "+00:00")) for c in history]
    assert stamps == sorted(stamps)


def test_ac3_records_and_history_cannot_be_deleted(client):
    rid = _create(client)
    cid = _correct(client, rid, job_role="Role v2").json()["corrections"][0]["id"]
    assert client.delete(f"/records/{rid}").status_code in (404, 405)
    assert client.delete(f"/records/{rid}/corrections/{cid}").status_code in (404, 405)
    rec = client.get(f"/records/{rid}")
    assert rec.status_code == 200
    assert len(rec.json()["corrections"]) == 1


# ---------- AC4: void keeps everything, is marked, blocks further changes ----------

def _void(client, rid, reason="Entered for wrong candidate", actor="HR Admin"):
    return client.post(f"/records/{rid}/void", json={"reason": reason, "actor_name": actor})


def test_ac4_void_keeps_original_and_history_and_is_marked(client):
    rid = _create(client)
    _correct(client, rid, job_role="Role v2")
    r = _void(client, rid, reason="Duplicate entry", actor="Ana")
    assert r.status_code == 200
    rec = client.get(f"/records/{rid}").json()
    assert rec["voided"] is True
    assert rec["void"]["reason"] == "Duplicate entry"
    assert rec["void"]["actor_name"] == "Ana"
    assert rec["original"]["job_role"] == "SWE II"
    assert len(rec["corrections"]) == 1


def test_ac4_voided_record_rejects_corrections(client):
    rid = _create(client)
    _void(client, rid)
    r = _correct(client, rid, decision="reject")
    assert r.status_code == 409
    rec = client.get(f"/records/{rid}").json()
    assert rec["current"]["decision"] == "advance"
    assert rec["corrections"] == []


def test_ac4_voided_record_rejects_second_void(client):
    rid = _create(client)
    _void(client, rid, reason="first void", actor="Ana")
    r = _void(client, rid, reason="second void", actor="Ben")
    assert r.status_code == 409
    rec = client.get(f"/records/{rid}").json()
    assert rec["void"]["reason"] == "first void"
