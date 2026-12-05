import requests
from unittest.mock import MagicMock, patch

from app.services.scraper import extract_company_info

FAKE_HTML = """
<html>
<head>
    <title>Acme Corp - Official Site</title>
    <meta name="description" content="Leading provider of widgets.">
    <meta property="og:site_name" content="Acme Corp">
    <meta property="og:title" content="Acme Corp">
</head>
<body>
    Contact us at info@acme.com or sales@acme.com.
    Phone: +1-555-123-4567.
    <a href="/about">About</a>
    <a href="https://example.com">External</a>
</body>
</html>
"""


def _fake_get(*args, **kwargs):
    mock_resp = MagicMock()
    mock_resp.text = FAKE_HTML
    mock_resp.raise_for_status = MagicMock()
    return mock_resp


def _raise_get(*args, **kwargs):
    raise requests.RequestException("network boom")


def test_extract_company_info_success(monkeypatch):
    monkeypatch.setattr("app.services.scraper.requests.get", _fake_get)
    result = extract_company_info("https://acme.com")
    assert result.get("error") is None
    assert result["status_code"] == 200
    assert result["title"] == "Acme Corp - Official Site"
    assert result["company_name"] == "Acme Corp"
    assert "info@acme.com" in result["emails"]
    assert "+1-555-123-4567" in result["phones"]
    assert "https://acme.com/about" in result["links"]


def test_extract_company_info_network_error(monkeypatch):
    monkeypatch.setattr("app.services.scraper.requests.get", _raise_get)
    result = extract_company_info("https://bad.com")
    assert "error" in result
    assert result["status_code"] is None
    assert result["emails"] == []
    assert result["phones"] == []