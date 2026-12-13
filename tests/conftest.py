"""Pytest fixtures providing isolated SQLite DB and log file per test."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        env="test",
        db_path=tmp_path / "test_mediguard.db",
        secret_key="unit-test-secret-key-not-for-production",
        log_file=tmp_path / "test_mediguard.log",
        token_ttl_seconds=3600,
    )


@pytest.fixture()
def client(test_settings: Settings) -> TestClient:
    app = create_app(custom_settings=test_settings, auto_seed=True)
    with TestClient(app) as tc:
        yield tc


def login_and_get_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def caregiver_headers(client: TestClient) -> dict[str, str]:
    return login_and_get_headers(client, "caregiver_demo", "CaregiverDemo!2026")


@pytest.fixture()
def viewer_headers(client: TestClient) -> dict[str, str]:
    return login_and_get_headers(client, "viewer_demo", "ViewerDemo!2026")


@pytest.fixture()
def device_headers() -> dict[str, str]:
    return {"X-Device-Token": "demo-device-token-replace-in-prod"}
