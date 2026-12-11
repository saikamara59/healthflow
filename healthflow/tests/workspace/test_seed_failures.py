"""seed.py fails visibly when a Client is not created (HF-1).

The nightly Demo reset trusts seed.py's exit status, so a refused Client must
not let seeding report success.
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import seed  # noqa: E402


def _response(status):
    response = MagicMock()
    response.status_code = status
    return response


def test_a_refused_client_is_reported_as_failed(monkeypatch):
    refused = seed.CLIENTS[0]["full_name"]
    monkeypatch.setattr(
        seed.httpx, "post",
        lambda url, json, headers: _response(500 if json["full_name"] == refused else 201),
    )

    created, skipped, failed = seed.create_clients({}, existing_names=set())

    assert failed == [refused]
    assert created == len(seed.CLIENTS) - 1
    assert skipped == 0


def test_a_network_error_is_reported_as_failed(monkeypatch):
    def unreachable(url, json, headers):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(seed.httpx, "post", unreachable)

    created, _, failed = seed.create_clients({}, existing_names=set())

    assert created == 0
    assert len(failed) == len(seed.CLIENTS)


def test_seeding_exits_non_zero_when_a_client_fails(monkeypatch):
    monkeypatch.delenv("SEED_DEMO", raising=False)
    monkeypatch.setattr(seed, "_activate_demo_broker", MagicMock(return_value=None))
    monkeypatch.setattr(seed.asyncio, "run", lambda coroutine: coroutine.close() if hasattr(coroutine, "close") else None)

    def post(url, json=None, headers=None):
        if url.endswith("/auth/register"):
            return _response(409)
        if url.endswith("/auth/login"):
            login = _response(200)
            login.json.return_value = {"access_token": "test-token"}
            return login
        return _response(500)

    listing = _response(200)
    listing.json.return_value = []
    monkeypatch.setattr(seed.httpx, "post", post)
    monkeypatch.setattr(seed.httpx, "get", lambda url, headers=None, params=None: listing)

    with pytest.raises(SystemExit) as exit_info:
        seed.main()

    assert exit_info.value.code == 1
