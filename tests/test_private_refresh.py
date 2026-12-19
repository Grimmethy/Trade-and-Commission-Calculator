"""Private price-refresh API tests.

Covers:
* Schema validation on POST /private/refresh/results (P-8: reject wrong shape).
* GET /private/refresh/worklist returns a list.
* POST /private/refresh/results stores a pending diff.
* Public instance returns 404 on /private/* (P-22: no business values to expose).

The repo runs tests with `python -m pytest tests` (CLAUDE.md); this file uses
plain pytest functions, which pytest collects and runs. The private-mode
endpoints are gated by the allowlist in app.mode on the public instance, so we
exercise both modes via TRADE_MODE.
"""
from __future__ import annotations

import importlib
import json

import pytest
from fastapi.testclient import TestClient

import app.main
import app.mode
import app.pending_diffs


def _make_client(monkeypatch, tmp_path, mode: str) -> TestClient:
    monkeypatch.setenv("TRADE_MODE", mode)
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    importlib.reload(app.mode)
    importlib.reload(app.main)
    return TestClient(app.main.app)


@pytest.fixture(autouse=True)
def _clear_pending():
    """Each test gets a clean pending-diff store."""
    app.pending_diffs.clear()
    yield
    app.pending_diffs.clear()


# ---------------------------------------------------------------------------
# Schema validation (P-8)
# ---------------------------------------------------------------------------


def test_post_results_rejects_missing_required_field(monkeypatch, tmp_path):
    """`status` is required; missing it must be 422."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "War Walker", "price": 42.5}]},
        )
    assert resp.status_code == 422, resp.text
    assert "schema" in resp.text.lower() or "status" in resp.text.lower()


def test_post_results_rejects_unknown_field(monkeypatch, tmp_path):
    """Extra fields are forbidden (P-8)."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "War Walker", "price": 42.5, "status": "ok", "bogus": 1}]},
        )
    assert resp.status_code == 422, resp.text


def test_post_results_rejects_invalid_status_value(monkeypatch, tmp_path):
    """`status` is a literal enum; 'missing' is not allowed."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "War Walker", "price": 42.5, "status": "missing"}]},
        )
    assert resp.status_code == 422, resp.text


def test_post_results_rejects_negative_price(monkeypatch, tmp_path):
    """`price` must be > 0."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "War Walker", "price": -5.0, "status": "ok"}]},
        )
    assert resp.status_code == 422, resp.text


def test_post_results_rejects_zero_price(monkeypatch, tmp_path):
    """`price` must be > 0, so 0 is rejected too."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "War Walker", "price": 0.0, "status": "ok"}]},
        )
    assert resp.status_code == 422, resp.text


def test_post_results_rejects_empty_item_name(monkeypatch, tmp_path):
    """`item` must be non-empty."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "", "price": 10.0, "status": "ok"}]},
        )
    assert resp.status_code == 422, resp.text


def test_post_results_rejects_invalid_json(monkeypatch, tmp_path):
    """Non-JSON body is rejected with 422."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            content=b"not json",
            headers={"content-type": "application/json"},
        )
    assert resp.status_code == 422, resp.text


def test_post_results_rejects_empty_results_list(monkeypatch, tmp_path):
    """An empty results array is rejected (agent must send at least one item)."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": []},
        )
    assert resp.status_code == 422, resp.text


# ---------------------------------------------------------------------------
# Successful receipt
# ---------------------------------------------------------------------------


def test_post_results_stores_pending_diff_and_returns_201(monkeypatch, tmp_path):
    """A well-formed batch is stored and the agent gets 201."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={
                "results": [
                    {"item": "War Walker", "price": 42.5, "status": "ok"},
                    {"item": "Wraithlord", "price": 65.0, "status": "dead"},
                ]
            },
        )
    assert resp.status_code == 201, resp.text
    assert resp.json() == {"stored": 2}
    pending = app.pending_diffs.list_pending()
    assert len(pending) == 2
    assert pending[0]["item"] == "War Walker"
    assert pending[0]["status"] == "ok"
    assert pending[1]["item"] == "Wraithlord"
    assert pending[1]["status"] == "dead"
    assert "received_at" in pending[0]


def test_post_results_with_renamed_item_stores_new_name_and_link(monkeypatch, tmp_path):
    """A renamed result preserves new_name / new_link through storage."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={
                "results": [
                    {
                        "item": "Old Name",
                        "price": 30.0,
                        "status": "renamed",
                        "new_name": "New Name",
                        "new_link": "https://warhammer.com/x",
                    }
                ]
            },
        )
    assert resp.status_code == 201, resp.text
    stored = app.pending_diffs.list_pending()[0]
    assert stored["new_name"] == "New Name"
    assert stored["new_link"] == "https://warhammer.com/x"


def test_post_results_with_challenge_status_stores_without_optional_fields(monkeypatch, tmp_path):
    """A challenge result has no new_name / new_link and that is fine."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "Mystery Item", "price": 12.5, "status": "challenge"}]},
        )
    assert resp.status_code == 201, resp.text
    stored = app.pending_diffs.list_pending()[0]
    assert stored["new_name"] is None
    assert stored["new_link"] is None


# ---------------------------------------------------------------------------
# Worklist
# ---------------------------------------------------------------------------


def test_worklist_returns_list(monkeypatch, tmp_path):
    """GET /private/refresh/worklist returns a JSON array (empty when no rows)."""
    with _make_client(monkeypatch, tmp_path, "private") as c:
        resp = c.get("/private/refresh/worklist")
    assert resp.status_code == 200, resp.text
    assert isinstance(resp.json(), list)


# ---------------------------------------------------------------------------
# Public mode: 404 gate (P-22)
# ---------------------------------------------------------------------------


def test_public_mode_returns_404_on_worklist(monkeypatch, tmp_path):
    """Public instance must not expose the worklist."""
    with _make_client(monkeypatch, tmp_path, "public") as c:
        resp = c.get("/private/refresh/worklist")
    assert resp.status_code == 404, resp.text


def test_public_mode_returns_404_on_results(monkeypatch, tmp_path):
    """Public instance must not accept price-read results."""
    with _make_client(monkeypatch, tmp_path, "public") as c:
        resp = c.post(
            "/private/refresh/results",
            json={"results": [{"item": "X", "price": 1.0, "status": "ok"}]},
        )
    assert resp.status_code == 404, resp.text
