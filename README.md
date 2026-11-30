# Adverse

An independent, tamper-evident record of AI hiring decisions, like a dashcam for AI screening, so an in-house employment lawyer can prove what happened without relying on the vendor.

IST 300 capstone by Alex Caraballo. Product docs are in [`docs/`](docs/): PRD (`02-prd.md`), architecture (`03-architecture.md`), and the CP-M4 test plan (`test-plan.md`).

## What works (MVP slice)

- **Automatic capture (S2):** the hiring system sends screening requests through Adverse. Adverse passes the vendor's response back unchanged and seals a copy. If the record store is down, the response still goes through and is sealed later, marked "sealed late".
- **Sealed records (S3):** every record is hashed (SHA-256) and signed (Ed25519) at capture. Anyone can verify a record offline with no Adverse account.
- **Record page (S1):** a lawyer opens one decision and sees the applicant, job, decision, score, threshold, capture time, model version, settings fingerprint, and the vendor's explanation word for word.
- **Access log (S4):** every open, and every denied attempt, is logged before the record is shown. Records and log entries can't be edited or deleted.

## Run it

Requires Python 3.10+.

```bash
git clone https://github.com/alexcaraba27/adverse-capstone.git
cd adverse-capstone
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export PYTHONPATH=src            # Windows (PowerShell): $env:PYTHONPATH="src"

cp .env.example .env
python -m adverse.keygen         # copy the printed line into .env, replacing the placeholder

python -m adverse.seed           # demo users + three captured decisions
python -m adverse.server         # http://127.0.0.1:8000
```

Then open the record page in a browser (the seed command prints the exact link):

```
http://127.0.0.1:8000/records/1/view?token=lawyer-demo-token
```

### Demo users

| Name | Role | Token | Can see |
|---|---|---|---|
| Dana Reyes | in-house lawyer | `lawyer-demo-token` | all records |
| Sam Ortiz | People Ops | `peopleops-demo-token` | only records granted to them |
| Jordan Lee | outside counsel | `counsel-demo-token` | only records granted to them, until the grant expires |

Open the page as Jordan Lee to see a denied attempt land in the access log.

### Try the API

```bash
# Hiring system sends a screening request through Adverse
curl -X POST http://127.0.0.1:8000/capture/vireo \
  -H "Content-Type: application/json" \
  -d '{"candidate_ref":"APP-2001","job_id":"JOB-SWE-02","resume_text":"Python developer, 2 years"}'

# Lawyer opens a record (logged first)
curl -H "Authorization: Bearer lawyer-demo-token" http://127.0.0.1:8000/records/1

# Who opened it
curl -H "Authorization: Bearer lawyer-demo-token" http://127.0.0.1:8000/records/1/access-log

# Anyone can verify, no login
curl http://127.0.0.1:8000/verify/1 > bundle.json
python -m adverse.verify_cli bundle.json
```

## Run the tests

```bash
pytest
```

27 tests, written from the PRD acceptance criteria. The test plan maps each criterion to its test and lists what isn't covered: [`docs/test-plan.md`](docs/test-plan.md).

## Secrets

| Variable | What it is |
|---|---|
| `ADVERSE_SIGNING_KEY` | Ed25519 private key seed (base64). Signs every record. Generate with `python -m adverse.keygen`. Never commit it. |
| `ADVERSE_DATA_DIR` | Optional. Where the database and retry buffer live. Defaults to `data/`. |
| `ADVERSE_PORT` | Optional. Server port. Defaults to `8000`. |

## Project layout

```
src/adverse/
  server.py      HTTP API + lawyer record page
  service.py     capture, seal, open record, access log, verification (business logic)
  seal.py        hashing and Ed25519 signing
  db.py          SQLite schema with append-only triggers
  vendor.py      stand-in for the Vireo screening vendor
  verify_cli.py  offline verification for third parties
  seed.py        demo data
  keygen.py      generate a signing key
tests/           one file per MVP story (S1–S4)
docs/            PRD, architecture, test plan
```
