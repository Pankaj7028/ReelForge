from __future__ import annotations

from ..config import get_config
from ..db import DB


class BudgetExceeded(Exception):
    pass


class Budget:
    """Reservation-style guard: paid calls must ask first; above soft cap only free providers are used."""

    def __init__(self, db: DB) -> None:
        self.db = db
        cfg = get_config()
        self.cap = float(cfg.get("budget.monthly_cap_inr", 500))
        self.soft = float(cfg.get("budget.soft_ratio", 0.8))

    def spent(self) -> float:
        return self.db.month_spend()

    def free_only(self) -> bool:
        return self.spent() >= self.cap * self.soft

    def can_spend(self, inr: float) -> bool:
        return not self.free_only() and (self.spent() + inr) <= self.cap

    def charge(self, provider: str, inr: float, episode_id: str = "", units: float = 0, note: str = "") -> None:
        self.db.record_spend(provider, inr, episode_id, units, note)
