"""Shared test fixtures: an isolated database and an app-bound client."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"


def build_settings(database: Path, **overrides: object) -> Settings:
    values: dict[str, object] = {
        "db_path": database,
        "data_dir": DATA_DIR,
        "demo_mode": True,
        "demo_today": "2026-12-12",
        "session_ttl_minutes": 60,
        "max_upload_bytes": 5 * 1024 * 1024,
        "max_photos_per_claim": 10,
        "max_files_per_upload": 5,
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return build_settings(tmp_path / "claimdesk-test.db")


@pytest.fixture
def client(settings: Settings) -> TestClient:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def verified_client(client: TestClient) -> TestClient:
    """A client with a valid MP-1001 session."""

    response = client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1001", "registration": "KA 01 AB 1234"},
    )
    assert response.status_code == 200, response.text
    return client
