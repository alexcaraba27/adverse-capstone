"""Stand-in for Vireo Talent AI, the screening vendor.

There's no real vendor account for a class build, so this module plays the
vendor: it takes a screening request and returns a decision response shaped
like a real vendor's. Adverse treats the response as opaque vendor data and
never changes it.
"""

import hashlib
import json
import uuid

MODEL_VERSION = "vireo-screen-2.3.1"
THRESHOLD = 0.70


def settings_fingerprint(model_version=MODEL_VERSION, threshold=THRESHOLD):
    settings = json.dumps({"model_version": model_version, "threshold": threshold}, sort_keys=True)
    return hashlib.sha256(settings.encode()).hexdigest()[:16]


def screen(request):
    """Score a candidate. Deterministic so demos and tests are repeatable."""
    resume = request["resume_text"]
    digest = hashlib.sha256((request["job_id"] + resume).encode()).digest()
    score = round(digest[0] / 255, 2)
    decision = "advance" if score >= THRESHOLD else "reject"
    if decision == "advance":
        explanation = (
            f"Candidate score {score:.2f} meets the {THRESHOLD:.2f} threshold for "
            f"{request['job_id']}. Skills overlap with the job profile."
        )
    else:
        explanation = (
            f"Candidate score {score:.2f} is below the {THRESHOLD:.2f} threshold for "
            f"{request['job_id']}. Limited overlap with required skills."
        )
    return {
        "response_id": str(uuid.uuid4()),
        "candidate_ref": request["candidate_ref"],
        "job_id": request["job_id"],
        "decision": decision,
        "score": score,
        "threshold": THRESHOLD,
        "explanation": explanation,
        "model_version": MODEL_VERSION,
        "settings_fingerprint": settings_fingerprint(),
    }
