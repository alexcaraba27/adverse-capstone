# Adverse — Product Backlog

**Product:** Adverse is a dashcam for AI hiring. When a company's outside AI screening tool evaluates a job applicant, Adverse freezes an independent record of what the AI saw, what it decided, when, and which model version and settings produced the decision.

**User:** The company's in-house employment lawyer, who has to sign off on vendor AI they can't see into. Rejected candidates are **not** a v1 user (PRD §3: the buyer is the company).

**Hard product constraint:** No AI ever creates or changes a record. Records are written by deterministic capture at decision time and modified by no one afterward.

> **Confidence note:** No in-house employment lawyers have been interviewed yet. Items marked **[GUESS]** in the PRD are unverified assumptions.

Full acceptance criteria live in `docs/02-prd.md` §6. This file tracks priority and how each story changed.

---

## MVP slice (Must)

| ID | Story | Came from (Oct 26 backlog) | What changed |
|---|---|---|---|
| S1 | View a decision record | Story 1 | AC rewritten: one screen; vendor explanation shown verbatim; a late seal shows both times |
| S2 | Automatic capture | Story 2 (split) | Split out of Story 2. Decided that Adverse never blocks hiring; no record is created by hand |
| S3 | Verify a record hasn't changed | Story 2 (split) | Split out of Story 2. A third party can verify without an Adverse account |
| S4 | See who opened a record | Story 1, one AC | Promoted from an acceptance criterion ("every access is logged") to its own story; denied attempts logged too |

## Should

| ID | Story | Came from | What changed |
|---|---|---|---|
| S5 | Share a record with outside counsel | Story 4 | Handing counsel a file became access grants that expire on their own |
| S6 | Configuration history | Story 5 | User became the People Ops admin; each record links to the settings in effect |

## Could

| ID | Story | Came from | What changed |
|---|---|---|---|
| S7 | Export a record (PDF) | Story 4 | Moved down from Should; S5 covers the outside-counsel need |

## Won't (v1)

| Story | Why |
|---|---|
| Story 3: Candidate requests their own record | PRD §3: the buyer is the company; candidate access is a Won't for v1 |
| Story 8: Candidate attaches a dispute | Same reason as Story 3 |
| Story 6: Search and filter records | Not in the PRD's v1 scope; removed here so the backlog matches the PRD |
| Story 7: Alert on vendor model change | Not in the PRD's v1 scope; S6 history comes first |
| Story 9: Correct or void a record | Conflicts with S2 ("No user can create, edit, or delete a record by hand"): its first AC creates records by hand |

---

## Build status (final, Dec 11)

| ID | Status | Evidence |
|---|---|---|
| S1 | Done | `tests/test_s1_view_record.py`; record page at `/records/{id}/view` |
| S2 | Done | `tests/test_s2_capture.py`; capture proxy at `/capture/vireo`, late seal from the retry buffer |
| S3 | Done | `tests/test_s3_verify.py`; `/verify/{id}` + `python -m adverse.verify_cli` |
| S4 | Done | `tests/test_s4_access_log.py`; log written before the record is shown, append-only triggers |
| S5 | Partial | The access rule for outside-counsel grants and their expiry is built and tested. There's no UI to create or remove grants, and granting isn't logged yet |
| S6 | Not built | Should story outside the MVP slice |
| S7 | Not built | No PDF export. `/verify/{id}` returns a JSON bundle with the seal and verification data |
| Story 9 | Cut from final build | Built and tested on `feat/crud-prototype` (Nov 16, D11). Not carried into the CP-M4 rebuild (see Won't, and decision 002) |
