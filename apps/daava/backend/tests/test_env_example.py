"""DAAVA-002: the tracked .env.example is complete, safe and loads as valid settings."""
import subprocess

import pytest

from apps.daava.backend.config import BACKEND_ROOT, WORKSPACE_ROOT, Settings

EXAMPLE = BACKEND_ROOT / ".env.example"
SECRET_KEYS = {"SIE_API_KEY", "KAPSO_API_KEY", "KAPSO_WEBHOOK_SECRET", "KAPSO_PHONE_NUMBER_ID"}
SETTINGS_KEYS = {
    "DAAVA_ENV", "HOST", "PORT", "DATA_DIR", "DATABASE_URL",
    "SIE_BASE_URL", "SIE_API_KEY", "SIE_BUDGET_USD", "SIE_TIMEOUT_SECONDS",
    "KAPSO_BASE_URL", "KAPSO_API_KEY", "KAPSO_PHONE_NUMBER_ID", "KAPSO_WEBHOOK_SECRET",
    "OUTBOUND_SAFETY_FAIL_CLOSED", "HUMAN_APPROVAL_REQUIRED",
}


def _parse(text: str, include_commented: bool = False) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if include_commented and line.startswith("# ") and "=" in line and line[2:3].isupper():
            line = line[2:]
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def test_example_documents_every_setting():
    keys = set(_parse(EXAMPLE.read_text(encoding="utf-8"), include_commented=True))
    assert SETTINGS_KEYS <= keys, SETTINGS_KEYS - keys


def test_example_secrets_are_empty():
    values = _parse(EXAMPLE.read_text(encoding="utf-8"))
    for k in SECRET_KEYS:
        assert values.get(k, "") == "", f"{k} must be empty in the example"


def test_example_loads_as_safe_settings(monkeypatch):
    for k in SETTINGS_KEYS:
        monkeypatch.delenv(k, raising=False)
    for k, v in _parse(EXAMPLE.read_text(encoding="utf-8")).items():
        monkeypatch.setenv(k, v)
    s = Settings()
    assert s.is_sie_local and s.is_zero_spend
    assert s.host == "127.0.0.1"
    assert s.database_url  # default kept, not blanked


def _ignored(path: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", path], cwd=WORKSPACE_ROOT)
    return r.returncode == 0


@pytest.mark.skipif(not (WORKSPACE_ROOT / ".git").exists(), reason="needs git checkout")
def test_gitignore_tracks_example_but_not_env():
    assert _ignored("apps/daava/backend/.env")
    assert not _ignored("apps/daava/backend/.env.example")
    assert not _ignored("starter_kit/.env.example")
    assert _ignored("apps/daava/backend/.env.local")
