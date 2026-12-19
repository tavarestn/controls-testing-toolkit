"""Control attributes as data: each test is a name, a description, who it applies to and a pass rule.

Keeping attributes declarative means the test design can be reviewed by someone who does not read
Python, and the same definitions drive both execution and the workpaper.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd


@dataclass(frozen=True)
class Attribute:
    code: str
    name: str
    description: str
    applies: Callable[[pd.DataFrame], pd.Series]
    passes: Callable[[pd.DataFrame], pd.Series]


ALL = lambda d: pd.Series(True, index=d.index)  # noqa: E731
HIGH = lambda d: d.risk_rating == "High"  # noqa: E731

KYC_REVIEW_ATTRIBUTES = [
    Attribute("A1", "EDD for high-risk customers",
              "Enhanced due diligence is completed for every High-risk review.",
              HIGH, lambda d: d.edd_completed.astype(bool)),
    Attribute("A2", "Beneficial owners verified",
              "All beneficial owners at or above 25% are identified and verified.",
              ALL, lambda d: d.ubo_verified.astype(bool)),
    Attribute("A3", "Screening before decision",
              "Sanctions and adverse media screening is performed on or before the closing date.",
              ALL, lambda d: pd.to_datetime(d.screening_date) <= pd.to_datetime(d.closed)),
    Attribute("A4", "Four-eyes approval",
              "High-risk decisions are approved by a second reviewer.",
              HIGH, lambda d: d.second_approver.fillna("").astype(str).str.len() > 0),
    Attribute("A5", "Closed within SLA",
              "The review is closed within its service level (10 days, or 20 days for High risk).",
              ALL, lambda d: (pd.to_datetime(d.closed) - pd.to_datetime(d.opened)).dt.days <= d.sla_days),
]
