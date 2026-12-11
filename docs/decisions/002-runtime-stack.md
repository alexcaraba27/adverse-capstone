# 002: Run the MVP on Python's standard library + SQLite instead of FastAPI + Supabase + Next.js

- **Status:** Accepted (CP-M4, Nov 29). Supersedes the runtime part of 001. 001's reasoning about Supabase vs. Firebase still stands for a hosted version.
- **Context:** 001 planned Supabase (data + logins), FastAPI (capture, sealing, API) and a Next.js record page. The course grades the capstone by cloning the repo onto another computer and following the README, with no deployment. The Oct 26 to Nov 16 prototype on `feat/crud-prototype` used FastAPI + SQLModel for the CRUD, correct/void (Story 9), the D09 outside API call and the D11 tests.
- **Decision:** For CP-M4 the MVP slice (S1 to S4) was rebuilt in `src/adverse/` on Python's built-in HTTP server and SQLite, with `cryptography` for Ed25519 signing. The record page is rendered by the server, not by a separate web app.
- **Why:** So anyone can run it from a clean clone with one `pip install` (docs/test-plan.md). There's no database server, no Supabase account and no Node.js to set up.
- **What stayed the same:** The layers (presentation, business logic in `service.py`, data access, data) and the append-only rules. The rules are now enforced with SQLite triggers in `db.py` instead of Postgres Row Level Security.
- **What it cost:**
  - Logins are demo tokens, not Supabase Auth.
  - It runs on one machine, with no hosting.
  - The prototype's FastAPI code, including Story 9 correct/void, was not carried over.
- **What would change it back:** Running Adverse for a real pilot company. That needs hosted storage that lasts 4+ years, real logins and an outside witness (R7), which puts 001's Supabase + FastAPI plan back on the table.
