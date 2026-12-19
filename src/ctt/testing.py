"""Execute attributes on a sample and conclude on each control."""
from __future__ import annotations

import pandas as pd

from .attributes import Attribute
from .sampling import upper_deviation_limit


def execute(sample: pd.DataFrame, attributes: list[Attribute]) -> pd.DataFrame:
    """Long table: one row per sampled item and attribute, with Pass / Fail / N/A."""
    rows = []
    topped = sample["stratum"].astype(str).str.startswith("top-up") if "stratum" in sample else \
        pd.Series(False, index=sample.index)
    for a in attributes:
        applies = a.applies(sample)
        # Top-up items were drawn from a sub-population (e.g. High risk). Using them to test a control that
        # applies to everyone would bias the result, so universal controls are tested on the base sample only.
        if applies[~topped].all():
            applies = applies & ~topped
        passes = a.passes(sample)
        for cid, ap, ok in zip(sample.case_id, applies, passes):
            rows.append({"case_id": cid, "attribute": a.code, "result": "N/A" if not ap else ("Pass" if ok else "Fail")})
    return pd.DataFrame(rows)


def conclude(results: pd.DataFrame, attributes: list[Attribute], confidence: float,
             tolerable_rate: float, min_items: int = 1) -> pd.DataFrame:
    out = []
    for a in attributes:
        r = results[(results.attribute == a.code) & (results.result != "N/A")]
        n, dev = len(r), int((r.result == "Fail").sum())
        udl = upper_deviation_limit(dev, n, confidence) if n else float("nan")
        out.append({
            "attribute": a.code, "name": a.name, "tested": n, "deviations": dev,
            "sample_rate": dev / n if n else float("nan"), "upper_limit": udl,
            "tolerable_rate": tolerable_rate,
            "conclusion": ("Insufficient sample" if n < min_items else
                           "Operating effectively" if udl <= tolerable_rate else "Not operating effectively"),
        })
    return pd.DataFrame(out)
