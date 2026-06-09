"""API contract tests against the seeded in-memory database."""

from __future__ import annotations

from fastapi.testclient import TestClient

from finagent.seed import DEMO_EMAIL


def test_health_ok(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_login_unknown_user_rejected(client: TestClient) -> None:
    resp = client.post("/auth/login", json={"email": "nobody@example.com"})
    assert resp.status_code == 401


def test_login_and_fetch_me(client: TestClient) -> None:
    resp = client.post("/auth/login", json={"email": DEMO_EMAIL})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == DEMO_EMAIL


def test_accounts_requires_auth(client: TestClient) -> None:
    assert client.get("/accounts").status_code == 401


def test_accounts_returns_seeded_accounts(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    resp = client.get("/accounts", headers=auth_headers)
    assert resp.status_code == 200
    accounts = resp.json()
    assert len(accounts) == 2
    names = {a["name"] for a in accounts}
    assert "Everyday Checking" in names


def test_transactions_returns_seeded_data(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    resp = client.get("/transactions?limit=500", headers=auth_headers)
    assert resp.status_code == 200
    txns = resp.json()
    assert len(txns) > 0
    assert any(t["merchant"] == "QuickCash Online LLC" for t in txns)
