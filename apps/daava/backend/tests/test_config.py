"""Tests for Daava configuration and governance settings.

Tests never depend on the developer's real .env: the `clean_env` fixture
removes every variable Settings reads before constructing it.
"""
import inspect

import pytest

from apps.daava.backend import config
from apps.daava.backend.config import LOCAL_SIE_URL, ConfigError, Settings, WORKSPACE_ROOT

_ENV_KEYS = [
    "DAAVA_ENV", "HOST", "PORT", "DATA_DIR", "DATABASE_URL",
    "SIE_BASE_URL", "SIE_API_KEY", "SIE_BUDGET_USD", "SIE_TIMEOUT_SECONDS",
    "KAPSO_BASE_URL", "KAPSO_API_KEY", "KAPSO_PHONE_NUMBER_ID", "KAPSO_WEBHOOK_SECRET",
    "OUTBOUND_SAFETY_FAIL_CLOSED", "HUMAN_APPROVAL_REQUIRED",
]


@pytest.fixture
def clean_env(monkeypatch):
    for k in _ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    config.get_settings.cache_clear()
    yield
    config.get_settings.cache_clear()


def test_settings_defaults_are_local_and_zero_spend(clean_env):
    s = Settings()
    assert s.env == "development"
    assert s.port > 0
    assert s.host == "127.0.0.1"
    assert s.sie_base_url == LOCAL_SIE_URL
    assert s.is_sie_local is True
    assert s.is_zero_spend is True
    assert WORKSPACE_ROOT.exists()
    assert (WORKSPACE_ROOT / "docs").exists()


def test_module_settings_is_lazy_and_validated(clean_env, monkeypatch):
    assert config.SETTINGS.sie_base_url == LOCAL_SIE_URL
    config.get_settings.cache_clear()
    monkeypatch.setenv("SIE_BASE_URL", "https://api.superlinked.com")
    with pytest.raises(ConfigError):
        config.get_settings()


def test_secrets_masked_in_repr(clean_env):
    s = Settings(sie_api_key="sk-secret-value", kapso_api_key="kapso-secret", kapso_webhook_secret="whsec")
    rep = repr(s)
    for name in ("sie_api_key", "kapso_api_key", "kapso_webhook_secret"):
        assert name not in rep
    for value in ("sk-secret-value", "kapso-secret", "whsec"):
        assert value not in rep


def test_budget_safeguards(clean_env):
    assert Settings(sie_budget_usd=0.0).is_zero_spend is True

    s20 = Settings(sie_budget_usd=20.0)
    assert s20.sie_budget_usd == 20.0
    assert s20.is_zero_spend is False

    with pytest.raises(ValueError, match="exceeds hard promotional ceiling"):
        Settings(sie_budget_usd=25.0)
    with pytest.raises(ValueError, match="cannot be negative"):
        Settings(sie_budget_usd=-1.0)


def test_serverless_refused_at_zero_budget(clean_env):
    with pytest.raises(ConfigError, match="non-local endpoint"):
        Settings(sie_base_url="https://api.superlinked.com", sie_budget_usd=0.0)
    # Allowed only with an explicit, approved non-zero budget.
    assert Settings(sie_base_url="https://api.superlinked.com", sie_budget_usd=5.0).is_sie_local is False


@pytest.mark.parametrize(
    "url,local",
    [
        ("http://127.0.0.1:8090", True),
        ("http://localhost:8090", True),
        ("http://[::1]:8090", True),
        ("http://localhost.evil.com:8090", False),
        ("http://127.0.0.1.evil.com", False),
        ("https://api.superlinked.com", False),
    ],
)
def test_local_vs_serverless_detection(clean_env, url, local):
    s = Settings(sie_base_url=url, sie_budget_usd=0.0 if local else 5.0)
    assert s.is_sie_local is local


def test_no_plaintext_key_fallback():
    src = inspect.getsource(config)
    assert "superlinked.txt" not in src
    assert "_load_superlinked_fallback" not in src


def test_credential_presence_checks(clean_env):
    s_empty = Settings(sie_api_key="", kapso_api_key="", kapso_phone_number_id="")
    assert s_empty.has_sie_credentials is False
    assert s_empty.has_kapso_credentials is False

    s_set = Settings(sie_api_key="sk-test", kapso_api_key="kapso-test", kapso_phone_number_id="12345")
    assert s_set.has_sie_credentials is True
    assert s_set.has_kapso_credentials is True
