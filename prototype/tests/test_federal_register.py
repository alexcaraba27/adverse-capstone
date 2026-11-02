import io
import json
import urllib.error
import urllib.parse

from app import federal_register as fr


class _FakeResp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_build_search_url_encodes_term_and_fields(monkeypatch):
    monkeypatch.delenv("FEDERAL_REGISTER_BASE_URL", raising=False)
    url = fr.build_search_url('"automated employment decision"', per_page=2)
    parsed = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(parsed.query)
    assert url.startswith("https://www.federalregister.gov/api/v1/documents.json?")
    assert q["conditions[term]"] == ['"automated employment decision"']
    assert q["per_page"] == ["2"]
    assert "title" in q["fields[]"]


def test_search_returns_parsed_json(monkeypatch):
    body = {"count": 1, "results": [{"document_number": "2023-07776"}]}
    monkeypatch.setattr(fr.urllib.request, "urlopen", lambda req, timeout: _FakeResp(json.dumps(body).encode()))
    assert fr.search_documents("x") == {"status": 200, "body": body}


def test_search_returns_error_status_instead_of_raising(monkeypatch):
    def boom(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(b'{"errors": {"x": "bad"}}'))

    monkeypatch.setattr(fr.urllib.request, "urlopen", boom)
    assert fr.search_documents("x") == {"status": 400, "body": {"errors": {"x": "bad"}}}
