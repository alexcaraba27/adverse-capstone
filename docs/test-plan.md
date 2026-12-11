# CP-M4 Test Plan: Adverse

**MVP slice:** the four Must stories from the PRD (`docs/02-prd.md`): S1 View a decision record, S2 Automatic capture, S3 Verify a record hasn't changed, S4 See who opened a record.

**How the tests were written:** from the PRD acceptance criteria, not from the code. Each test names the AC it checks in a comment.

**Run them:** `pytest` (27 tests). See the README for setup.

## Acceptance criteria → tests

### S1. View a decision record (`tests/test_s1_view_record.py`)

| Acceptance criterion | Test |
|---|---|
| Record shows applicant reference, job, decision, score, threshold, capture time, model version, and settings fingerprint on one screen | `test_record_shows_all_required_fields_on_one_screen` |
| Vendor explanation is shown exactly as sent, labeled "Verbatim from vendor response" | `test_vendor_explanation_is_verbatim_and_labeled` (uses an explanation with quotes, symbols and a dash to catch any rewriting) |
| A late-sealed record says so and shows both the original capture time and the seal time | `test_sealed_late_record_shows_both_times`, `test_on_time_record_is_not_marked_late` |
| *(negative)* A record id that doesn't exist | `test_missing_record_returns_404` |

### S2. Automatic capture (`tests/test_s2_capture.py`)

| Acceptance criterion | Test |
|---|---|
| Every vendor response results in exactly one record | `test_each_vendor_response_creates_exactly_one_record`, `test_replaying_the_buffer_twice_does_not_duplicate` |
| No user can create, edit, or delete a record by hand | `test_no_user_can_edit_or_delete_a_record_through_the_api` (PUT, PATCH, DELETE), `test_no_manual_create_endpoint`, `test_database_refuses_update_and_delete` |
| If Adverse is unavailable, the hiring system still gets the vendor's response | `test_outage_still_returns_vendor_response_and_buffers` |
| The proxy never changes what the hiring system receives (R1) | `test_hiring_system_gets_vendor_response_unchanged` |
| *(negative)* A malformed capture request is refused and creates no record | `test_capture_rejects_request_missing_fields` |

### S3. Verify a record hasn't changed (`tests/test_s3_verify.py`)

| Acceptance criterion | Test |
|---|---|
| Each record shows its seal and whether it currently verifies | `test_record_shows_seal_and_verifies` |
| If any part no longer matches its seal, it shows "Failed verification" and is never hidden | `test_changed_decision_shows_failed_verification_not_hidden`, `test_changed_explanation_fails_verification` |
| Re-hashing an edited record doesn't fool the seal (the signature catches it) | `test_forged_hash_fails_on_signature` |
| A third party can verify without an Adverse account | `test_third_party_can_verify_without_an_account` (no-login `/verify` bundle, checked offline with `verify_cli`, plus a tampered copy that must fail) |

### S4. See who opened a record (`tests/test_s4_access_log.py`)

| Acceptance criterion | Test |
|---|---|
| Opening a record adds an entry with name, role, and time | `test_opening_a_record_logs_name_role_and_time`, `test_access_log_endpoint_shows_who_opened_it` |
| The entry is added *before* the record is shown | `test_log_entry_is_written_before_the_record_is_returned` (if logging fails, the record is not returned) |
| Denied attempts are also logged | `test_denied_attempts_are_logged` |
| No one can edit or delete log entries, including admins | `test_log_entries_cannot_be_edited_or_deleted` |
| *(negative)* No login or a bad token never sees the record | `test_no_login_means_no_record` |
| Access rule: outside counsel only sees granted records, until the grant expires | `test_outside_counsel_with_expired_grant_is_denied` |

## Proof the suite works (break-it check)

I broke the code on purpose on covered paths, ran the suite, confirmed it went red, then reverted. All seven breaks were caught:

| What I broke | Result |
|---|---|
| Seal check skips the hash comparison | 3 tests failed |
| Denied access attempts not logged | 2 tests failed |
| Record returned without logging the open | 4 tests failed |
| Store outage blocks the hiring system instead of buffering | 3 tests failed |
| Vendor explanation lightly "cleaned up" before storing | 1 test failed |
| Delete guard removed from the access log | 1 test failed |
| Outside-counsel expiry check reversed | 1 test failed |

After reverting: 27 passed.

## What I chose not to cover, and why

- **A real vendor (Vireo) connection.** There's no vendor account for a class build, so `src/adverse/vendor.py` stands in for Vireo with a deterministic scorer. The capture logic treats its response as opaque vendor data, which is what the tests check.
- **The outside witness (R7).** No witness service has been chosen yet (open question in CP-M3), so it isn't built or tested.
- **Resume file storage and 4-year retention (R4).** The resume's SHA-256 is sealed into every record and tested indirectly through verification. Storing the file itself and enforcing retention are not in this slice.
- **Configuration history (S6) and sharing with outside counsel through the UI (S5).** These are Should stories, outside the MVP slice. The access rule for outside-counsel grants is tested, but there's no UI to create grants yet.
- **Key management and rotation.** The signing key comes from `.env` for the class build. Production key storage is parked in CP-M3.
- **Real login provider.** Users log in with a demo token instead of Supabase Auth. The access rules are what the tests prove; swapping the login provider doesn't change them.
- **Performance targets** (finding a record in under a minute). Unvalidated assumption in the PRD.
- **FastAPI/Supabase.** The architecture doc plans FastAPI and Supabase. This slice uses Python's built-in HTTP server and SQLite so anyone can run it from a clean clone with one `pip install`. The layers and the append-only rules are the same.
