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


def test_columns_hold_what_they_say():
    """Guards against reading the neighbouring column: each year must match the printed state total."""
    df = pd.read_csv(D / "all_parameters_combined.csv")
    printed = {
        "milk_production": {"2018-19": 7899, "2021-22": 11574, "2022-23": 12143, "2023-24": 12992, "2024-25": 13461},
        "egg_production": {"2018-19": 60133, "2021-22": 80914, "2022-23": 88228, "2023-24": 91695, "2024-25": 94593},
        "lower_primary_schools": {"2021-22": 26385},
        "higher_primary_schools": {"2021-22": 36579},
        "ssi_units_cumulative": {"2018-19": 635381, "2019-20": 693168, "2021-22": 947310, "2022-23": 1126139, "2024-25": 1654506},
        "factories_total": {"2021-22": 17192},
        "immunisation_col4_measles": {"2019-20": 1203635, "2021-22": 1167177},
    }
    total = df.groupby("year").sum(numeric_only=True)
    for col, years in printed.items():
        for y, t in years.items():
            assert abs(total.loc[y, col] - t) < 1, (col, y, total.loc[y, col], t)


def test_anomalies_are_left_out_of_the_model_but_kept_in_the_data():
    from features import load, build_features
    df = load(D / "all_parameters_combined.csv")
    a = pd.read_csv(D / "source_anomalies.csv")
    assert 0 < len(a) < 0.02 * 36 * len(df) and a.reason.notna().all()
    keys, raw, _ = build_features(df, drop_anomalies=False)
    _, used, _ = build_features(df)
    for r in a.itertuples():
        i = keys.index[(keys.year == r.year) & (keys.district == r.district)][0]
        assert pd.notna(raw.loc[i, r.feature]) and pd.isna(used.loc[i, r.feature])
