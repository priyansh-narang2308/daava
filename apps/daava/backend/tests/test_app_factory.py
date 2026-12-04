"""Integration tests for `create_app()` runtime factory, SQLite persistence across restarts, and all routes."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from apps.daava.backend import config
from apps.daava.backend.api.app import create_app

DATA = Path(__file__).resolve().parents[2] / "data"


def test_create_app_factory_boots_with_sqlite_and_all_routes(tmp_path, monkeypatch):
    db_file = tmp_path / "factory.db"
    monkeypatch.setenv("DAAVA_ENV", "development")
    monkeypatch.setenv("HOST", "127.0.0.1")
    monkeypatch.setenv("SIE_BASE_URL", "http://127.0.0.1:8090")
    monkeypatch.setenv("SIE_BUDGET_USD", "0")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("DAAVA_SIE_MODE", "fake")
    config.get_settings.cache_clear()

    try:
        with TestClient(create_app()) as client:
            meta = client.get("/meta")
            assert meta.status_code == 200
            assert meta.json()["audit"]["persisted"] is True
            assert client.get("/schemas").status_code == 200
            assert client.post("/demo/replay").status_code == 200
            claims_count = len(client.get("/claims").json())
            assert claims_count == 6  # 5 canonical cases + the handwritten-chit photo case

        # Boot a fresh instance against the same SQLite DB: claims and audit chain persist cleanly
        with TestClient(create_app()) as client2:
            assert len(client2.get("/claims").json()) == 6
            audit = client2.get("/audit").json()
            assert audit["verified"] is True
            assert audit["count"] > 0
    finally:
        config.get_settings.cache_clear()
