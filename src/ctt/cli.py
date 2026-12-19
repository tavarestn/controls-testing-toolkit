"""Run a full control test end to end.

    python -m ctt.cli --confidence 0.95 --tolerable 0.05 --expected 1 --strata risk_rating --out ../docs
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .attributes import KYC_REVIEW_ATTRIBUTES
from .population import generate
from .sampling import SamplePlan, draw, population_fingerprint, top_up
from .testing import conclude, execute
from .workpaper import write


def main(argv=None):
    p = argparse.ArgumentParser(prog="ctt")
    p.add_argument("--population", type=int, default=5_000)
    p.add_argument("--deviation-rate", type=float, default=None,
                   help="seeded true deviation rate for every control (default: a different rate per control)")
    p.add_argument("--confidence", type=float, default=0.95)
    p.add_argument("--tolerable", type=float, default=0.05)
    p.add_argument("--expected", type=int, default=1)
    p.add_argument("--strata", default="risk_rating")
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--out", default="docs")
    a = p.parse_args(argv)

    pop = generate(a.population, deviation_rate=a.deviation_rate)
    plan = SamplePlan(a.confidence, a.tolerable, a.expected, a.seed, a.strata or None)
    sample = draw(pop, plan)
    for attr in KYC_REVIEW_ATTRIBUTES:  # sub-population controls get their own sufficient sample
        sample = top_up(pop, sample, attr.applies, plan, attr.code)
    results = execute(sample, KYC_REVIEW_ATTRIBUTES)
    concl = conclude(results, KYC_REVIEW_ATTRIBUTES, a.confidence, a.tolerable, min_items=plan.size)
    path = write(Path(a.out) / "sample_workpaper.xlsx",
                 objective="Test the operating effectiveness of five KYC review controls, Q3 2026 (synthetic data).",
                 plan=plan, fingerprint=population_fingerprint(pop), population_size=len(pop),
                 sample=sample, results=results, conclusions=concl, attributes=KYC_REVIEW_ATTRIBUTES)
    print(f"Statistical sample size {plan.size}; {len(sample)} cases tested from {len(pop):,} (seed {plan.seed}).")
    print(concl[["attribute", "name", "tested", "deviations", "upper_limit", "conclusion"]].to_string(index=False))
    print(f"Workpaper: {path}")


if __name__ == "__main__":
    main()
