
import requests
from types import SimpleNamespace

from monitor import check_website


# Test 1: Website returns HTTP 200

def test_website_online(monkeypatch):

    def fake_get(*args, **kwargs):
        return SimpleNamespace(
            status_code=200,
            reason="OK"
        )

    monkeypatch.setattr(
        requests,
        "get",
        fake_get
    )

    result = check_website("https://example.com")

    assert result["Status"] == "Online"
    assert result["HTTP Code"] == 200


# Test 2: Website returns HTTP 404

def test_website_not_found(monkeypatch):

    def fake_get(*args, **kwargs):
        return SimpleNamespace(
            status_code=404,
            reason="Not Found"
        )

    monkeypatch.setattr(
        requests,
        "get",
        fake_get
    )

    result = check_website("https://example.com")

    assert result["Status"] == "Client Error"
    assert result["HTTP Code"] == 404


# Test 3: Website request times out

def test_website_timeout(monkeypatch):

    def fake_get(*args, **kwargs):
        raise requests.exceptions.Timeout()

    monkeypatch.setattr(
        requests,
        "get",
        fake_get
    )

    result = check_website("https://example.com")

    assert result["Status"] == "Offline"
    assert result["Message"] == "Request timed out."
