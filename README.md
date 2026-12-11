# Adverse

An independent, tamper-evident record of AI hiring decisions, like a dashcam for AI screening, so an in-house employment lawyer can prove what happened without relying on the vendor.

IST 300 capstone by Alex Caraballo. Product docs are in [`docs/`](docs/): PRD (`02-prd.md`), architecture (`03-architecture.md`), and the CP-M4 test plan (`test-plan.md`).

## What works (MVP slice)

- **Automatic capture (S2):** the hiring system sends screening requests through Adverse. Adverse passes the vendor's response back unchanged and seals a copy. If the record store is down, the response still goes through and is sealed later, marked "sealed late".
- **Sealed records (S3):** every record is hashed (SHA-256) and signed (Ed25519) at capture. Anyone can verify a record offline with no Adverse account.
- **Record page (S1):** a lawyer opens one decision and sees the applicant, job, decision, score, threshold, capture time, model version, settings fingerprint, and the vendor's explanation word for word.
- **Access log (S4):** every open, and every denied attempt, is logged before the record is shown. Records and log entries can't be edited or deleted.

## Requirements

| Software | Version |
|---|---|
| Python | 3.9 or newer. The test suite passes on 3.9.6, 3.13.18 and 3.14.8. |
| Git | any recent version, to clone the repo |
| Python packages | installed by `pip install -r requirements.txt`: `cryptography>=42` (tested with 50.0.2) and `pytest>=8` (tested with 9.2.0) |

No database server, Node.js or other services are needed. The app uses SQLite, which is built into Python.
## Quick start (read this first)

**You need Python 3.12.** Check with `python3 --version` (Mac) or `python --version` (Windows).
If you have a different version: `pip install uv`, then `uv python install 3.12`,
and use `uv venv --python 3.12 .venv` instead of the venv line below.

This app runs on your own computer. You don't deploy it anywhere.

### Mac (Terminal)
```
git clone https://github.com/alexcaraba27/adverse-capstone.git
cd adverse-capstone
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH=src
cp .env.example .env
python -m adverse.keygen
```
Open `.env` and replace the whole `ADVERSE_SIGNING_KEY=...` line with the line keygen printed. Then:
```
python -m adverse.seed
python -m adverse.server
```

### Windows (PowerShell)
```
git clone https://github.com/alexcaraba27/adverse-capstone.git
cd adverse-capstone
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:PYTHONPATH="src"
copy .env.example .env
python -m adverse.keygen
notepad .env
python -m adverse.seed
python -m adverse.server
```
If activate says scripts are disabled, run `Set-ExecutionPolicy -Scope Process Bypass` first.

### What working looks like
- http://localhost:8000 shows a mostly blank page that says "Adverse". **That's normal.**
- To see a real record, open http://localhost:8000/records/3/view?token=lawyer-demo-token
  You should see "Decision record #3", "Seal: Verified" and an access log.
- Tests: with the venv active, run `pytest` from the repo root.
## Run it

```bash
# 1. Get the code
git clone https://github.com/alexcaraba27/adverse-capstone.git
cd adverse-capstone

# 2. Create a virtual environment and install dependencies
python3 -m venv .venv            # Windows: python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export PYTHONPATH=src            # Windows (PowerShell): $env:PYTHONPATH="src"

# 3. Configure the signing key (the only secret)
cp .env.example .env             # Windows: copy .env.example .env
python -m adverse.keygen         # prints ADVERSE_SIGNING_KEY=...
```

Open `.env` and replace the whole `ADVERSE_SIGNING_KEY=replace-with-...` line with the line `keygen` printed.

```bash
# 4. Load demo data, then start the server
python -m adverse.seed           # demo users + three captured decisions
python -m adverse.server         # serves http://127.0.0.1:8000; Ctrl+C to stop
```

Stopping with Ctrl+C prints a `KeyboardInterrupt` traceback. That's normal, not a crash.

**Database:** no setup step. `data/adverse.db` (SQLite) is created automatically the first time `seed` or `server` runs. To start over, stop the server and delete the `data/` folder.

**New terminal?** Run `source .venv/bin/activate` and `export PYTHONPATH=src` again before any `python -m adverse...` command.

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

With the virtual environment active, from the repo root:

```bash
pytest
```

Tests don't need `.env` or a running server. They create their own temporary database and signing key.

27 tests, written from the PRD acceptance criteria. The test plan maps each criterion to its test and lists what isn't covered: [`docs/test-plan.md`](docs/test-plan.md).

## Secrets

| Variable | What it is |
|---|---|
| `ADVERSE_SIGNING_KEY` | Ed25519 private key seed (base64). Signs every record. Generate with `python -m adverse.keygen`. Never commit it. |
| `ADVERSE_DATA_DIR` | Optional. Where the database and retry buffer live. Defaults to `data/`. |
| `ADVERSE_PORT` | Optional. Server port. Defaults to `8000`. |

The signing key is the only secret, and it lives in `.env`. `.env` and other `.env.*` files are excluded by `.gitignore`; only `.env.example`, which holds placeholders, is committed. The demo tokens in the table above are fake values hard-coded in `seed.py` for the demo, not credentials.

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
