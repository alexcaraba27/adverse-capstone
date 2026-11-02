"""Minimal client for the Federal Register API (D09 outside-service call).

The Federal Register API needs no API key. The base URL can be overridden
with FEDERAL_REGISTER_BASE_URL in .env / the environment (used to test a
wrong-host failure). Standard library only, so no new dependencies.

Run one real call:
    python -m app.federal_register "automated employment decision"
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE_URL = "https://www.federalregister.gov/api/v1"
FIELDS = ("document_number", "title", "type", "publication_date", "html_url")


def base_url() -> str:
    return os.environ.get("FEDERAL_REGISTER_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def build_search_url(term: str, per_page: int = 3) -> str:
    params = [("per_page", str(per_page)), ("order", "newest"), ("conditions[term]", term)]
    params += [("fields[]", f) for f in FIELDS]
    return f"{base_url()}/documents.json?{urllib.parse.urlencode(params)}"


def search_documents(term: str, per_page: int = 3, timeout: float = 10.0) -> dict:
    """Search Federal Register documents. Returns {"status": int, "body": dict|str}."""
    req = urllib.request.Request(build_search_url(term, per_page), headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status": resp.status, "body": json.loads(resp.read().decode("utf-8"))}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except ValueError:
            body = raw[:300]
        return {"status": e.code, "body": body}
    except urllib.error.URLError as e:
        # No HTTP response at all (bad host, DNS failure, offline).
        return {"status": None, "body": f"connection failed: {e.reason}"}


if __name__ == "__main__":
    term = sys.argv[1] if len(sys.argv) > 1 else "automated employment decision"
    print(json.dumps(search_documents(term), indent=2))
