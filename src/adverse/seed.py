"""Create demo users and capture a few demo decisions.

Usage: python -m adverse.seed

Prints each user's login token. Safe to run more than once: users are only
added if missing, and each run captures three new decisions (records are
append-only, so nothing is ever overwritten).
"""

from adverse.config import build_app

DEMO_USERS = [
    ("u-lawyer", "Dana Reyes", "in_house_lawyer", "lawyer-demo-token"),
    ("u-peopleops", "Sam Ortiz", "people_ops", "peopleops-demo-token"),
    ("u-counsel", "Jordan Lee", "outside_counsel", "counsel-demo-token"),
]

DEMO_APPLICANTS = [
    {"candidate_ref": "APP-1042", "job_id": "JOB-ANALYST-07", "resume_text": "Data analyst, 3 years SQL and Python, dashboards."},
    {"candidate_ref": "APP-1043", "job_id": "JOB-ANALYST-07", "resume_text": "Retail associate, customer service, inventory."},
    {"candidate_ref": "APP-1044", "job_id": "JOB-SWE-02", "resume_text": "Software engineer, Python, APIs, testing, CI."},
]


def main():
    app = build_app()
    for uid, name, role, token in DEMO_USERS:
        app.conn.execute(
            "INSERT OR IGNORE INTO users (id, name, role, token) VALUES (?, ?, ?, ?)",
            (uid, name, role, token),
        )
    app.conn.commit()
    for applicant in DEMO_APPLICANTS:
        app.capture(applicant)
    print("Demo users (role: token):")
    for _, name, role, token in DEMO_USERS:
        print(f"  {name} ({role}): {token}")
    last = app.conn.execute("SELECT MAX(id) AS id FROM decision_records").fetchone()["id"]
    print(f"\nCaptured {len(DEMO_APPLICANTS)} decisions. Latest record id: {last}")
    print(f"Open: http://127.0.0.1:8000/records/{last}/view?token=lawyer-demo-token")


if __name__ == "__main__":
    main()
