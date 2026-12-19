import pandas as pd
import pytest
from openpyxl import load_workbook

from ctt.attributes import KYC_REVIEW_ATTRIBUTES
from ctt.cli import main
from ctt.population import generate
from ctt.sampling import SamplePlan, draw, population_fingerprint, sample_size, upper_deviation_limit
from ctt.testing import conclude, execute


# Reference values from standard attribute-sampling tables.
@pytest.mark.parametrize("conf,tol,exp,n", [
    (0.95, 0.05, 0, 59),
    (0.95, 0.05, 1, 93),
    (0.90, 0.10, 0, 22),
    (0.95, 0.10, 0, 29),
])
def test_sample_size_matches_tables(conf, tol, exp, n):
    assert sample_size(conf, tol, exp) == n


def test_upper_limit_zero_deviations():
    # 0 deviations in 59 items at 95% confidence -> upper limit just under 5%
    assert 0.049 < upper_deviation_limit(0, 59, 0.95) < 0.051


def test_sampling_is_reproducible_and_stratified():
    pop = generate(2_000)
    plan = SamplePlan(0.95, 0.05, 1, seed=7, strata="risk_rating")
    s1, s2 = draw(pop, plan), draw(pop, plan)
    assert s1.case_id.tolist() == s2.case_id.tolist()
    assert len(s1) == plan.size and set(s1.stratum) == {"Low", "Medium", "High"}
    assert not s1.case_id.duplicated().any()


def test_fingerprint_changes_with_data():
    pop = generate(500)
    other = pop.copy(); other.loc[0, "ubo_verified"] = not other.loc[0, "ubo_verified"]
    assert population_fingerprint(pop) != population_fingerprint(other)


def test_clean_population_passes_and_bad_one_fails():
    plan = SamplePlan(0.95, 0.05, 1, seed=3)
    clean = generate(3_000, deviation_rate=0.0)
    c = conclude(execute(draw(clean, plan), KYC_REVIEW_ATTRIBUTES), KYC_REVIEW_ATTRIBUTES, 0.95, 0.05)
    assert (c.loc[c.attribute.isin(["A2", "A3"]), "conclusion"] == "Operating effectively").all()
    bad = generate(3_000, deviation_rate=0.25)
    b = conclude(execute(draw(bad, plan), KYC_REVIEW_ATTRIBUTES), KYC_REVIEW_ATTRIBUTES, 0.95, 0.05)
    assert (b.loc[b.attribute.isin(["A2", "A3"]), "conclusion"] == "Not operating effectively").all()


def test_na_for_non_applicable_items():
    pop = generate(300)
    res = execute(pop, KYC_REVIEW_ATTRIBUTES)
    low = set(pop.loc[pop.risk_rating == "Low", "case_id"])
    a1 = res[(res.attribute == "A1") & res.case_id.isin(low)]
    assert (a1.result == "N/A").all()


def test_end_to_end_workpaper(tmp_path):
    main(["--population", "1500", "--out", str(tmp_path)])
    wb = load_workbook(tmp_path / "sample_workpaper.xlsx")
    assert wb.sheetnames == ["Cover", "Test design", "Sample", "Results matrix", "Exceptions", "Conclusion"]
    concl = pd.DataFrame(wb["Conclusion"].values)
    assert len(concl) == len(KYC_REVIEW_ATTRIBUTES) + 1


def test_top_up_reaches_required_size_for_sub_population():
    from ctt.sampling import top_up
    pop = generate(5_000)
    plan = SamplePlan(0.95, 0.05, 1, seed=5, strata="risk_rating")
    a1 = KYC_REVIEW_ATTRIBUTES[0]
    s = top_up(pop, draw(pop, plan), a1.applies, plan, a1.code)
    assert a1.applies(s).sum() == plan.size
    assert not s.case_id.duplicated().any()


def test_small_sample_is_flagged_insufficient():
    pop = generate(1_000)
    plan = SamplePlan(0.95, 0.05, 1, seed=2)
    c = conclude(execute(draw(pop, plan), KYC_REVIEW_ATTRIBUTES), KYC_REVIEW_ATTRIBUTES, 0.95, 0.05,
                 min_items=plan.size)
    assert c.set_index("attribute").loc["A1", "conclusion"] == "Insufficient sample"


def test_universal_controls_ignore_top_up_items():
    from ctt.sampling import top_up
    pop = generate(5_000)
    plan = SamplePlan(0.95, 0.05, 1, seed=5)
    a1 = KYC_REVIEW_ATTRIBUTES[0]
    s = top_up(pop, draw(pop, plan), a1.applies, plan, a1.code)
    res = execute(s, KYC_REVIEW_ATTRIBUTES)
    tested = res[res.result != "N/A"].groupby("attribute").size()
    assert tested["A2"] == plan.size and tested["A1"] == plan.size
