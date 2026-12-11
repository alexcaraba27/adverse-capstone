"""HTTP API and the lawyer's record page.

Run it with: python -m adverse.server   (then open http://localhost:8000)

Endpoints:
    POST /capture/vireo             hiring system sends a screening request
    GET  /records/<id>              record as JSON (login required, access logged first)
    GET  /records/<id>/view         the lawyer's record page (login required)
    GET  /records/<id>/access-log   who opened the record (login required)
    GET  /verify/<id>               public verification bundle (no login)

Login: send `Authorization: Bearer <token>`. The record page also accepts
`?token=<token>` so it can be opened in a browser for the demo.
"""

import html
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from adverse.service import AccessDenied, NotAuthenticated, RecordNotFound

REQUIRED_CAPTURE_FIELDS = ("candidate_ref", "job_id", "resume_text")


def render_record_page(record, log):
    e = lambda v: html.escape(str(v))  # noqa: E731
    v = record["verification"]
    status_class = "ok" if v["status"] == "Verified" else "bad"
    late = ""
    if record["sealed_late"]:
        late = (
            f'<p class="late"><strong>Sealed late.</strong> Captured at {e(record["captured_at"])}, '
            f'sealed at {e(record["sealed_at"])} after an Adverse outage.</p>'
        )
    rows = "".join(
        f"<tr><td>{e(r['user_name'])}</td><td>{e(r['user_role'])}</td><td>{e(r['action'])}</td><td>{e(r['at'])}</td></tr>"
        for r in log
    )
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Adverse record {e(record['id'])}</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; }}
dl {{ display: grid; grid-template-columns: 12rem 1fr; gap: .4rem 1rem; }}
dt {{ color: #555; }}
.ok {{ color: #116329; }} .bad {{ color: #b42318; font-weight: 700; }}
.late {{ background: #fff4e5; padding: .6rem; border-left: 4px solid #e08a00; }}
blockquote {{ background: #f4f4f4; margin: 0; padding: .8rem; white-space: pre-wrap; }}
table {{ border-collapse: collapse; width: 100%; }} td, th {{ border-bottom: 1px solid #ddd; padding: .3rem; text-align: left; }}
</style></head><body>
<h1>Decision record #{e(record['id'])}</h1>
<p class="{status_class}">Seal: {e(v['status'])} &mdash; {e(v['detail'])}</p>
{late}
<dl>
<dt>Applicant reference</dt><dd>{e(record['candidate_ref'])}</dd>
<dt>Job</dt><dd>{e(record['job_id'])}</dd>
<dt>Decision</dt><dd>{e(record['decision'])}</dd>
<dt>Score</dt><dd>{e(record['score'])}</dd>
<dt>Threshold</dt><dd>{e(record['threshold'])}</dd>
<dt>Capture time</dt><dd>{e(record['captured_at'])}</dd>
<dt>Model version</dt><dd>{e(record['model_version'])}</dd>
<dt>Settings fingerprint</dt><dd>{e(record['settings_fingerprint'])}</dd>
<dt>Resume SHA-256</dt><dd><code>{e(record['resume_sha256'])}</code></dd>
<dt>Record hash</dt><dd><code>{e(record['record_hash'])}</code></dd>
</dl>
<h2>Verbatim from vendor response</h2>
<blockquote>{e(record['vendor_explanation'])}</blockquote>
<h2>Access log</h2>
<table><tr><th>Name</th><th>Role</th><th>Action</th><th>Time (UTC)</th></tr>{rows}</table>
</body></html>"""


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep test output quiet
            if os.environ.get("ADVERSE_HTTP_LOG"):
                super().log_message(*args)

        def _token(self, query):
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                return auth[len("Bearer "):].strip()
            return query.get("token", [None])[0]

        def _send(self, status, body, content_type="application/json"):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _json(self, status, obj):
            self._send(status, json.dumps(obj, indent=2))

        def do_GET(self):
            url = urlparse(self.path)
            query = parse_qs(url.query)
            token = self._token(query)
            try:
                if url.path in ("/", ""):
                    return self._send(200, "<h1>Adverse</h1><p>Open /records/&lt;id&gt;/view?token=&lt;your token&gt;</p>", "text/html")
                m = re.fullmatch(r"/verify/(\d+)", url.path)
                if m:
                    return self._json(200, app.verification_bundle(int(m.group(1))))
                m = re.fullmatch(r"/records/(\d+)/access-log", url.path)
                if m:
                    return self._json(200, app.access_log(token, int(m.group(1))))
                m = re.fullmatch(r"/records/(\d+)/view", url.path)
                if m:
                    rid = int(m.group(1))
                    record = app.open_record(token, rid)
                    log = app.access_log(token, rid)
                    return self._send(200, render_record_page(record, log), "text/html; charset=utf-8")
                m = re.fullmatch(r"/records/(\d+)", url.path)
                if m:
                    return self._json(200, app.open_record(token, int(m.group(1))))
                return self._json(404, {"error": "Not found"})
            except NotAuthenticated:
                return self._json(401, {"error": "Login required"})
            except AccessDenied:
                return self._json(403, {"error": "You do not have access to this record"})
            except RecordNotFound:
                return self._json(404, {"error": "Record not found"})

        def do_POST(self):
            url = urlparse(self.path)
            if url.path != "/capture/vireo":
                # There is deliberately no endpoint to create, edit or delete a record by hand (S2).
                return self._json(405, {"error": "Records can't be created or changed by hand"})
            length = int(self.headers.get("Content-Length", 0))
            try:
                request = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._json(400, {"error": "Body must be JSON"})
            missing = [f for f in REQUIRED_CAPTURE_FIELDS if not request.get(f)]
            if missing:
                return self._json(400, {"error": f"Missing fields: {', '.join(missing)}"})
            return self._json(200, app.capture(request))

        def do_PUT(self):
            self._json(405, {"error": "Records can't be created or changed by hand"})

        do_PATCH = do_PUT
        do_DELETE = do_PUT

    return Handler


def serve(app, host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), make_handler(app))
    print(f"Adverse running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    from adverse.config import build_app

    serve(build_app(), port=int(os.environ.get("ADVERSE_PORT", "8000")))
