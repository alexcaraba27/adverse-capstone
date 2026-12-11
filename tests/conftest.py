import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from adverse import db, seal
from adverse.server import make_handler
from adverse.service import Adverse

USERS = [
    ("u-lawyer", "Dana Reyes", "in_house_lawyer", "lawyer-token"),
    ("u-peopleops", "Sam Ortiz", "people_ops", "peopleops-token"),
    ("u-counsel", "Jordan Lee", "outside_counsel", "counsel-token"),
]

APPLICANT = {
    "candidate_ref": "APP-1042",
    "job_id": "JOB-ANALYST-07",
    "resume_text": "Data analyst, 3 years SQL and Python, dashboards.",
}


@pytest.fixture
def app(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    conn.executemany("INSERT INTO users (id, name, role, token) VALUES (?, ?, ?, ?)", USERS)
    conn.commit()
    key = seal.load_private_key(seal.generate_key_seed())
    return Adverse(conn, key, buffer_path=str(tmp_path / "buffer.jsonl"))


@pytest.fixture
def server(app):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def http(method, url, token=None, body=None):
    """Tiny HTTP helper. Returns (status, parsed JSON or text)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            status, raw = resp.status, resp.read().decode()
    except urllib.error.HTTPError as err:
        status, raw = err.code, err.read().decode()
    try:
        return status, json.loads(raw)
    except json.JSONDecodeError:
        return status, raw
