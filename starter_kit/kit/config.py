"""Settings from environment / .env. No secrets are ever printed."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    p = ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    model: str = field(default_factory=lambda: os.environ.get("KIT_MODEL", "claude-opus-5-5"))
    effort: str = field(default_factory=lambda: os.environ.get("KIT_EFFORT", "medium"))
    planner: str = field(default_factory=lambda: os.environ.get("KIT_PLANNER", "local"))           # local ($0) | scripted ($0) | claude (PAID, opt-in)
    local_model: str = field(default_factory=lambda: os.environ.get("KIT_LOCAL_MODEL", "qwen3.5:2b"))
    local_think: bool = field(default_factory=lambda: os.environ.get("KIT_LOCAL_THINK", "0") == "1")
    ollama_url: str = field(default_factory=lambda: os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434"))
    perception: str = field(default_factory=lambda: os.environ.get("KIT_PERCEPTION", "sie"))       # sie | fake
    sie_base_url: str = field(default_factory=lambda: os.environ.get("SIE_BASE_URL", "http://127.0.0.1:8090"))
    sie_api_key: str = field(default_factory=lambda: os.environ.get("SIE_API_KEY", ""), repr=False)
    sie_budget_usd: float = field(default_factory=lambda: float(os.environ.get("SIE_BUDGET_USD", "0")))
    max_steps: int = field(default_factory=lambda: int(os.environ.get("KIT_MAX_STEPS", "12")))
    runs_dir: Path = ROOT / "runs"

    @property
    def sie_local(self) -> bool:
        return self.sie_base_url.startswith(("http://127.0.0.1", "http://localhost"))


SETTINGS = Settings()
