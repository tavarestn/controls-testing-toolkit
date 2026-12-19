"""Synthetic population of closed KYC reviews, with known deviations seeded into it."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd


DEFAULT_RATES = {"A1": 0.01, "A2": 0.005, "A3": 0.01, "A4": 0.08, "A5": 0.04}


def generate(n: int = 5_000, seed: int = 21, deviation_rate: float | dict | None = None,
             period_start: date = date(2026, 7, 1), period_days: int = 92) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    risk = rng.choice(["Low", "Medium", "High"], size=n, p=[0.55, 0.32, 0.13])
    opened = [period_start + timedelta(days=int(d)) for d in rng.integers(0, period_days, n)]
    sla = np.where(risk == "High", 20, 10)
    dur = np.array([int(rng.integers(1, s + 1)) for s in sla])  # within SLA; late cases are seeded below
    df = pd.DataFrame({
        "case_id": [f"KYC-{i:06d}" for i in range(n)],
        "analyst": rng.choice([f"AN{i:02d}" for i in range(1, 19)], size=n),
        "risk_rating": risk,
        "opened": opened,
        "closed": [o + timedelta(days=int(d)) for o, d in zip(opened, dur)],
        "sla_days": sla,
        "decision": rng.choice(["Approve", "Approve", "Approve", "RFI", "Offboard"], size=n),
        "edd_completed": risk == "High",
        "ubo_verified": True,
        "screening_date": [o + timedelta(days=int(rng.integers(0, 2))) for o in opened],
        "second_approver": np.where(risk == "High", rng.choice([f"QA{i}" for i in range(1, 6)], size=n), ""),
    })
    # Seed deviations. A single number applies to every control; a dict sets a true rate per control,
    # so the demo shows some controls passing and others failing.
    rates = DEFAULT_RATES if deviation_rate is None else (
        deviation_rate if isinstance(deviation_rate, dict) else {k: deviation_rate for k in DEFAULT_RATES})

    def flip(mask, code):
        return mask & (rng.random(n) < rates.get(code, 0.0))

    df.loc[flip(df.risk_rating == "High", "A1"), "edd_completed"] = False
    df.loc[flip(np.ones(n, bool), "A2"), "ubo_verified"] = False
    late = flip(np.ones(n, bool), "A3")
    df.loc[late, "screening_date"] = df.loc[late, "closed"] + timedelta(days=1)
    df.loc[flip(df.risk_rating == "High", "A4"), "second_approver"] = ""
    overdue = flip(np.ones(n, bool), "A5")
    df.loc[overdue, "closed"] = [o + timedelta(days=int(s) + int(rng.integers(1, 15)))
                                 for o, s in zip(df.loc[overdue, "opened"], df.loc[overdue, "sla_days"])]
    return df
