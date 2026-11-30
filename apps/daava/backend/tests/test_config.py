"""Tests for Daava configuration and governance settings."""
import os
import pytest
from apps.daava.backend.config import Settings, SETTINGS, WORKSPACE_ROOT


def test_settings_loaded_and_defaults():
    assert SETTINGS.env in {"development", "production", "test"}
    assert SETTINGS.port > 0
    assert WORKSPACE_ROOT.exists()
    assert (WORKSPACE_ROOT / "docs").exists()


def test_secrets_masked_in_repr():
    rep = repr(SETTINGS)
    assert "sie_api_key" not in rep
    assert "kapso_api_key" not in rep
    assert "kapso_webhook_secret" not in rep
    if SETTINGS.sie_api_key:
        assert SETTINGS.sie_api_key not in rep


def test_budget_safeguards():
    # Valid zero-spend
    s0 = Settings(sie_budget_usd=0.0)
    assert s0.is_zero_spend is True

    # Valid promotional limit
    s20 = Settings(sie_budget_usd=20.0)
    assert s20.sie_budget_usd == 20.0
    assert s20.is_zero_spend is False

    # Exceeding promotional ceiling must raise ValueError
    with pytest.raises(ValueError, match="exceeds hard promotional ceiling"):
        Settings(sie_budget_usd=25.0)

    # Negative budget must raise ValueError
    with pytest.raises(ValueError, match="cannot be negative"):
        Settings(sie_budget_usd=-1.0)


def test_local_vs_serverless_detection():
    local_s = Settings(sie_base_url="http://127.0.0.1:8090")
    assert local_s.is_sie_local is True

    serverless_s = Settings(sie_base_url="https://api.superlinked.com")
    assert serverless_s.is_sie_local is False


def test_credential_presence_checks():
    s_empty = Settings(sie_api_key="", kapso_api_key="", kapso_phone_number_id="")
    assert s_empty.has_sie_credentials is False
    assert s_empty.has_kapso_credentials is False

    s_set = Settings(
        sie_api_key="sk-test",
        kapso_api_key="kapso-test",
        kapso_phone_number_id="12345"
    )
    assert s_set.has_sie_credentials is True
    assert s_set.has_kapso_credentials is True
