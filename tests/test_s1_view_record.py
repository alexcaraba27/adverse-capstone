"""S1. View a decision record. Tests written from the PRD acceptance criteria."""

from conftest import APPLICANT, http


def test_record_shows_all_required_fields_on_one_screen(app, server):
    # AC: applicant reference, job, decision, score, threshold, capture time,
    # model version, and settings fingerprint on one screen.
    response = app.capture(APPLICANT)
    status, page = http("GET", f"{server}/records/1/view?token=lawyer-token")
    assert status == 200
    for label in ("Applicant reference", "Job", "Decision", "Score", "Threshold",
                  "Capture time", "Model version", "Settings fingerprint"):
        assert label in page
    assert APPLICANT["candidate_ref"] in page
    assert response["model_version"] in page
    assert response["settings_fingerprint"] in page
    assert response["decision"] in page


def test_vendor_explanation_is_verbatim_and_labeled(app, server):
    # AC: explanation shown exactly as the vendor sent it, labeled "Verbatim from vendor response".
    odd_explanation = "Score 0.41 < 0.70 — \"limited overlap\"; see rule #3."
    app.vendor_screen = lambda req: {
        "response_id": "resp-verbatim", "candidate_ref": req["candidate_ref"], "job_id": req["job_id"],
        "decision": "reject", "score": 0.41, "threshold": 0.70, "explanation": odd_explanation,
        "model_version": "vireo-screen-2.3.1", "settings_fingerprint": "abc123",
    }
    app.capture(APPLICANT)
    status, record = http("GET", f"{server}/records/1", token="lawyer-token")
    assert status == 200
    assert record["vendor_explanation"] == odd_explanation  # byte-for-byte, not paraphrased
    _, page = http("GET", f"{server}/records/1/view?token=lawyer-token")
    assert "Verbatim from vendor response" in page


def test_sealed_late_record_shows_both_times(app, server):
    # AC: a late-sealed record says so and shows the original capture time and the seal time.
    times = iter(["2026-11-29T10:00:00+00:00", "2026-11-29T10:45:00+00:00", "2026-11-29T10:45:00+00:00"])
    app.clock = lambda: next(times, "2026-11-29T11:00:00+00:00")
    app.store_available = False
    app.capture(APPLICANT)
    app.store_available = True
    app.replay_buffer()
    status, page = http("GET", f"{server}/records/1/view?token=lawyer-token")
    assert status == 200
    assert "Sealed late" in page
    assert "2026-11-29T10:00:00+00:00" in page  # original capture time
    assert "2026-11-29T10:45:00+00:00" in page  # seal time


def test_on_time_record_is_not_marked_late(app, server):
    app.capture(APPLICANT)
    _, page = http("GET", f"{server}/records/1/view?token=lawyer-token")
    assert "Sealed late" not in page


def test_missing_record_returns_404(app, server):
    # Negative case: a record id that doesn't exist.
    status, body = http("GET", f"{server}/records/999", token="lawyer-token")
    assert status == 404
