"""One shared spend meter for every paid SIE Serverless call (hard cap, thread-safe)."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field

USD_PER_CREDIT = 1 / 100_000  # from SIE /v1/estimate: usd_per_credit = 1/100000
MAX_SERVERLESS_BUDGET_USD = 5.0


class BudgetExhausted(RuntimeError):
    pass


@dataclass
class SpendMeter:
    budget_usd: float
    spent_credits: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def __post_init__(self) -> None:
        if not 0 < self.budget_usd <= MAX_SERVERLESS_BUDGET_USD:
            raise ValueError(f"serverless budget must be > 0 and <= ${MAX_SERVERLESS_BUDGET_USD}")

    @property
    def spent_usd(self) -> float:
        return self.spent_credits * USD_PER_CREDIT

    def check(self) -> None:
        with self._lock:
            if self.spent_usd >= self.budget_usd:
                raise BudgetExhausted(f"SIE Serverless budget ${self.budget_usd:.2f} used up")

    def charge(self, credits: float) -> None:
        with self._lock:
            self.spent_credits += float(credits or 0)
