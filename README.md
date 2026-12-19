# Controls Testing Toolkit

![tests](https://github.com/tavarestn/controls-testing-toolkit/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.12-blue)
![scipy](https://img.shields.io/badge/stats-SciPy-8CAAE6)
![excel](https://img.shields.io/badge/output-Excel%20workpaper-217346)

**Statistical attribute sampling for compliance control testing, from population to a reviewer-ready
Excel workpaper, reproducible end to end.**

Second-line compliance monitoring and testing teams answer one question: *is this control operating
effectively?* The answer depends on a defensible sample, a clear test design and a conclusion a
reviewer can re-perform. This toolkit automates the mechanics so the tester can focus on judgment.

> Data is **synthetic**: a population of 5,000 closed KYC reviews with deviations seeded at known
> rates. Personal project, not affiliated with any employer.

## What it does

1. **Sizes the sample** with the binomial model used in attribute-sampling tables
   (95% confidence, 5% tolerable, 0 expected deviations = 59 items; 1 expected deviation = 93).
2. **Draws it reproducibly**: seed recorded, optional proportional stratification, and a SHA-256
   fingerprint of the population so anyone can prove which data the sample came from.
3. **Tops up sub-population controls.** A control that only applies to High-risk cases gets its own
   statistically sufficient sample, and those extra items are kept out of whole-population controls
   so they do not bias the result.
4. **Executes declarative test attributes** (Pass / Fail / N/A per item).
5. **Concludes** using the one-sided Clopper-Pearson upper deviation limit against the tolerable rate.
6. **Writes the workpaper**: Cover, Test design, Sample, Results matrix, Exceptions, Conclusion.

## Example run

```
Statistical sample size 93; 174 cases tested from 5,000 (seed 2026).
attribute                        name  tested  deviations  upper_limit                conclusion
       A1 EDD for high-risk customers      93           0     0.031699     Operating effectively
       A2  Beneficial owners verified      93           0     0.031699     Operating effectively
       A3   Screening before decision      93           1     0.049994     Operating effectively
       A4          Four-eyes approval      93           7     0.136728 Not operating effectively
       A5           Closed within SLA      93           4     0.095722 Not operating effectively
```

Workpaper produced by this run: [docs/sample_workpaper.xlsx](docs/sample_workpaper.xlsx).

The seeded true deviation rates were 1%, 0.5%, 1%, 8% and 4%: the two controls above the 5%
tolerable rate are correctly concluded as not effective. A4 and A5 show why the upper limit matters:
A5's sample rate is 4.3%, below 5%, but with 93 items we cannot be 95% confident the population rate
is below 5%.

## Test design

| Code | Control | Applies to |
|---|---|---|
| A1 | Enhanced due diligence completed | High-risk reviews |
| A2 | Beneficial owners at or above 25% verified | All reviews |
| A3 | Sanctions and adverse media screening on or before closing | All reviews |
| A4 | Four-eyes approval | High-risk reviews |
| A5 | Closed within SLA (10 days, 20 for High risk) | All reviews |

Attributes are data ([`attributes.py`](src/ctt/attributes.py)), so a new control is a few lines and
the same definition drives execution and documentation.

## Quick start

```bash
git clone https://github.com/tavarestn/controls-testing-toolkit.git
cd controls-testing-toolkit
pip install -r requirements.txt
cd src && python -m ctt.cli --confidence 0.95 --tolerable 0.05 --expected 1 --strata risk_rating --out ../docs
cd .. && pytest -q
```

Tests include reference sample sizes from standard attribute-sampling tables, reproducibility of the
sample, top-up behaviour and an end-to-end workpaper check.

## Method notes

- Sample size: smallest *n* with P(X ≤ expected | *n*, tolerable rate) ≤ 1 − confidence.
- Upper deviation limit: Beta quantile (Clopper-Pearson), one-sided.
- A control is concluded effective only when the upper limit is at or below the tolerable rate and the
  number of items tested meets the planned sample size.

---
Built by **Antonio Tavares**: KYC, financial crime, data and AI automation.
