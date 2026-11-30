"""Configuration loader and governance settings for Daava backend.

Enforces zero-spend policies, maximum budget ceilings, and secret isolation.
Secrets are never printed, logged, or exposed in string representations.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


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


def _load_superlinked_fallback() -> None:
    # If SIE_API_KEY is not set in env, check superlinked.txt in workspace root
    if os.environ.get("SIE_API_KEY"):
        return
    key_file = WORKSPACE_ROOT / "superlinked.txt"
    if key_file.is_file():
        for line in key_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("API="):
                key = line.split("=", 1)[1].strip()
                if key:
                    os.environ.setdefault("SIE_API_KEY", key)
                    break


# Load configuration files in order of priority
_load_env_file(BACKEND_ROOT / ".env")
_load_env_file(WORKSPACE_ROOT / ".env")
_load_superlinked_fallback()


@dataclass(frozen=True)
class Settings:
    # Environment
    env: str = field(default_factory=lambda: os.environ.get("DAAVA_ENV", "development"))
    host: str = field(default_factory=lambda: os.environ.get("HOST", "0.0.0.0"))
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
        default_factory=lambda: os.environ.get("SIE_BASE_URL", "https://api.superlinked.com")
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
            raise ValueError(
                f"Configured budget ${self.sie_budget_usd} exceeds hard promotional ceiling of $20.00"
            )
        if self.sie_budget_usd < 0.0:
            raise ValueError("Budget cannot be negative")

    @property
    def is_sie_local(self) -> bool:
        return self.sie_base_url.startswith(("http://127.0.0.1", "http://localhost"))

    @property
    def is_zero_spend(self) -> bool:
        return self.sie_budget_usd == 0.0

    @property
    def has_sie_credentials(self) -> bool:
        return bool(self.sie_api_key.strip())

    @property
    def has_kapso_credentials(self) -> bool:
        return bool(self.kapso_api_key.strip() and self.kapso_phone_number_id.strip())


SETTINGS = Settings()
