"""Checks on the extracted data."""
import pandas as pd
from conftest import ROOT

D = ROOT / "data"


def test_every_district_every_year():
    df = pd.read_csv(D / "all_parameters_combined.csv")
    per_year = df.groupby("year").district.nunique()
    assert set(per_year.index) == {"2018-19", "2019-20", "2021-22", "2022-23", "2023-24", "2024-25"}
    assert (per_year >= 30).all()
    assert not df.duplicated(["year", "district"]).any()


def test_sums_match_printed_state_totals():
    """Most columns: districts add up to the state total printed in the report, within 1%."""
    chk = pd.read_csv(D / "state_total_check.csv").dropna(subset=["pct_difference"])
    share_ok = (chk.pct_difference.abs() <= 1).mean()
    assert share_ok >= 0.85, f"only {share_ok:.0%} of columns within 1% of the state total"


def test_spot_audit_against_scans():
    a = pd.read_csv(D / "accuracy_audit.csv")
    checked = a[~a.result.str.contains("not checked")]
    assert len(checked) >= 20
    assert checked.result.str.startswith("match").all(), checked[~checked.result.str.startswith("match")]


def test_no_impossible_values():
    df = pd.read_csv(D / "all_parameters_combined.csv")
    num = df.select_dtypes("number").drop(columns=["year_start", "district_id"])
    assert (num.fillna(0) >= 0).all().all()
    pci = df["per_capita_income_current_rs"].dropna()
    assert pci.between(50_000, 1_500_000).all()
