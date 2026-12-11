# CLAUDE.md — Adverse (IST 300 capstone)

Adverse is a tamper-evident record of AI hiring decisions for in-house employment lawyers. The app lives in `src/adverse/`. The PRD, architecture, backlog, decisions and test plan are in `docs/`.

## Commands (run from the repo root, venv active)

- Setup: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Every new terminal: `source .venv/bin/activate && export PYTHONPATH=src` before any `python -m adverse...` command.
- Signing key: `cp .env.example .env`, then `python -m adverse.keygen` and paste its line into `.env`.
- Demo data: `python -m adverse.seed`. Server: `python -m adverse.server` (http://127.0.0.1:8000).
- Tests: `pytest` (pytest.ini already sets `pythonpath = src tests`; tests need no `.env` and no server).
- Reset the data: stop the server and delete `data/`.

## Product rules (never break these)

- No AI and no user ever creates, edits or deletes a decision record. Records only come from capture (`/capture/vireo`).
- `decision_records` and `access_log` are append-only, enforced by SQLite triggers in `db.py`. Don't remove or work around the triggers, not even in tests.
- The access log entry is written **before** a record is shown, and denied attempts are logged too.
- The vendor's explanation is stored and shown word for word. Never clean it up, trim it or summarize it.
- Adverse never blocks hiring: if storage fails, return the vendor response anyway and buffer it, so it's sealed late.

## Code conventions

- Business logic goes in `service.py`. `server.py` only handles HTTP: parse, call the service, render. `seal.py` does hashing and signing only.
- Standard library + SQLite + `cryptography` only. Don't add a framework or a database server; see `docs/decisions/002-runtime-stack.md`.
- One test file per MVP story (`tests/test_s1_...` to `test_s4_...`). Write tests from the PRD acceptance criteria, and make sure each one would fail if the feature broke.

## Secrets

- The only secret is `ADVERSE_SIGNING_KEY`, and it lives in `.env`. Never print it, commit it or paste it into a prompt.
- Demo tokens in `seed.py` are fake, not credentials.

## Process

- Changing a story: edit `docs/backlog.md`, then commit it on its own and say why in the message.
- Changing the architecture from `docs/03-architecture.md`: add a record in `docs/decisions/`.
- Never squash, force-push or rewrite history. Old versions are graded evidence.
- If the README's How to run it steps change, re-test them from a fresh clone.

## HQ sync

This project is tracked in HQ at `~/hq/projects/adverse/`. At the end of every session, before your final message, update it:

1. **STATUS.md**: update it to reflect where things stand now. Keep these sections and headings exactly: `## Current state`, `## Done`, `## Next steps` (checkboxes `- [ ]` / `- [x]`), `## Blockers`, `## Open questions`. Write `- None` when a section is empty. Keep what I wrote: only tick a next step when that work is actually finished, only remove an item I've said is dropped, and only add next steps we agreed on this session. Describe progress as precisely as it is ("started X", not "X works").
2. **log.md**: under today's date heading (`## YYYY-MM-DD`, add it at the end if missing), add 1–3 bullets on what actually changed this session: what was built, decided, or learned. Facts only, no plans. Only log sessions that created or changed files in this project or produced a decision. A session that only read, reviewed, or answered questions gets no log entry, even if you learned something about the project.
3. **outputs/**: if the session produced a major artifact (report, doc, PRD, design, screenshot), copy it into `outputs/` with a clear filename. Add demo, deploy, or repo links to `outputs/links.md` as `- [Title](url) — note`.
4. **project.json**: change `stage` (Idea, Researching, Building, Launched, Paused, Killed) only if I say the stage changed.

Never invent progress. Only edit files inside `~/hq/projects/adverse/` for this.
