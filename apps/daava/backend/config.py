"""Configuration loader and governance settings for Daava backend.

Enforces zero-spend policies, maximum budget ceilings, and secret isolation.
Secrets are never printed, logged, or exposed in string representations.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

LOCAL_SIE_URL = "http://127.0.0.1:8090"
_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


class ConfigError(ValueError):
    """Raised when settings are unsafe (spend, exposure) or invalid."""


def _find_workspace_root() -> Path:
    current = Path(__file__).resolve().parent
    for p in [current, current.parent, current.parent.parent, current.parent.parent.parent]:
        if (p / ".git").exists() or (p / "CLAUDE.md").exists():
            return p
    return current.parent.parent


WORKSPACE_ROOT = _find_workspace_root()
BACKEND_ROOT = Path(__file__).resolve().parent


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


# Load configuration files in order of priority
_load_env_file(BACKEND_ROOT / ".env")
_load_env_file(WORKSPACE_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    # Environment
    env: str = field(default_factory=lambda: os.environ.get("DAAVA_ENV", "development"))
    host: str = field(default_factory=lambda: os.environ.get("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.environ.get("PORT", "8000")))
    data_dir: Path = field(
        default_factory=lambda: WORKSPACE_ROOT / os.environ.get("DATA_DIR", "apps/daava/data")
    )
    database_url: str = field(
        default_factory=lambda: os.environ.get(
            "DATABASE_URL", f"sqlite:///{WORKSPACE_ROOT}/apps/daava/data/daava.db"
        )
    )

    # Superlinked Inference Engine
    sie_base_url: str = field(
        default_factory=lambda: os.environ.get("SIE_BASE_URL", LOCAL_SIE_URL)
    )
    sie_api_key: str = field(
        default_factory=lambda: os.environ.get("SIE_API_KEY", ""),
        repr=False,
    )
    sie_budget_usd: float = field(
        default_factory=lambda: float(os.environ.get("SIE_BUDGET_USD", "0"))
    )
    sie_timeout_seconds: int = field(
        default_factory=lambda: int(os.environ.get("SIE_TIMEOUT_SECONDS", "60"))
    )

    # Kapso WhatsApp Integration
    kapso_base_url: str = field(
        default_factory=lambda: os.environ.get("KAPSO_BASE_URL", "https://api.kapso.ai")
    )
    kapso_api_key: str = field(
        default_factory=lambda: os.environ.get("KAPSO_API_KEY", ""),
        repr=False,
    )
    kapso_phone_number_id: str = field(
        default_factory=lambda: os.environ.get("KAPSO_PHONE_NUMBER_ID", "")
    )
    kapso_webhook_secret: str = field(
        default_factory=lambda: os.environ.get("KAPSO_WEBHOOK_SECRET", ""),
        repr=False,
    )

    # Governance & Safety Policies
    outbound_safety_fail_closed: bool = field(
        default_factory=lambda: os.environ.get("OUTBOUND_SAFETY_FAIL_CLOSED", "true").lower() == "true"
    )
    human_approval_required: bool = field(
        default_factory=lambda: os.environ.get("HUMAN_APPROVAL_REQUIRED", "true").lower() == "true"
    )

    def __post_init__(self) -> None:
        # Enforce maximum promotional credit ceiling
        if self.sie_budget_usd > 20.0:
            raise ConfigError(
                f"Configured budget ${self.sie_budget_usd} exceeds hard promotional ceiling of $20.00"
            )
        if self.sie_budget_usd < 0.0:
            raise ConfigError("Budget cannot be negative")
        # Zero-spend rule: a non-local (paid) SIE endpoint is refused at budget 0.
        if not self.is_sie_local and self.is_zero_spend:
            raise ConfigError(
                f"SIE_BASE_URL points at a non-local endpoint while SIE_BUDGET_USD is 0; "
                f"use the self-hosted server ({LOCAL_SIE_URL}) or set an approved budget"
            )
        if self.env == "development" and self.host not in _LOCAL_HOSTS:
            raise ConfigError(
                f"Refusing non-loopback host {self.host!r} while DAAVA_ENV=development; bind to 127.0.0.1"
            )

    @property
    def is_sie_local(self) -> bool:
        parsed = urlparse(self.sie_base_url)
        return parsed.scheme in {"http", "https"} and parsed.hostname in _LOCAL_HOSTS

    @property
    def is_zero_spend(self) -> bool:
        return self.sie_budget_usd == 0.0

    @property
    def has_sie_credentials(self) -> bool:
        return bool(self.sie_api_key.strip())

    @property
    def has_kapso_credentials(self) -> bool:
        return bool(self.kapso_api_key.strip() and self.kapso_phone_number_id.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Validated settings, built on first use so an unsafe .env fails loudly at startup."""
    return Settings()


def __getattr__(name: str):  # lazy module attribute: `from config import SETTINGS`
    if name == "SETTINGS":
        return get_settings()
    raise AttributeError(name)
