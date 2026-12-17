"""List indicator values that are printed in the yearbook but cannot be right.

The raw data files keep the printed number. The model skips the cells listed in
data/source_anomalies.csv (they are then estimated from the district's other years and shown as "est.").

A cell is listed when one of these holds:
  zero     printed as 0, while most of the district's other years are above 0
  isolated at least FACTOR times above or below what the district's other years suggest, while those
           other years agree with each other (3 in 4 of them within AGREE times of their median).
           Two such years in a row at the start or end of the series are NOT listed: that pattern
           can be a real change or a new definition rather than a misprint
  manual   checked by hand, with the reason written in the file

"What the other years suggest" compares each value with that year's state median, so a change that
hits every district (a new definition, a pandemic year) is not mistaken for an error.

    python pipeline/find_anomalies.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from features import load, build_features  # noqa: E402

FACTOR, AGREE = 4.0, 2.5
# engineering students and grain yield really do swing from year to year in small districts;
# percentages and ratios move for real reasons and are bounded; census columns do not change between years
SKIP = {"irrigated_share_pct", "cropping_intensity_pct", "literacy_rate_2011", "primary_pupil_teacher_ratio",
        "measles_coverage_ratio", "credit_deposit_ratio_pct", "pct_habitations_all_weather_road", "non_agri_worker_share",
        "main_worker_share", "female_literacy_2011", "forest_cover_pct", "pct_habitations_50lpcd_water",
        "engineering_students_per_lakh", "foodgrain_yield_t_per_ha"}
UK = ("total deposits printed as Rs 2,017-2,461 crore in these three editions against Rs 12,099-20,681 crore in the "
      "other three; loans would be 2-3 times the deposits")
MANUAL = [(f, y, "Uttara Kannada", UK) for y in ("2021-22", "2022-23", "2023-24")
          for f in ("bank_deposits_per_capita_rs", "credit_deposit_ratio_pct")]
MANUAL += [("factories_per_lakh", y, "Raichur", "4,106 and 4,280 factories printed with only about 4 workers each; the later editions print 400-444")
           for y in ("2018-19", "2019-20")]
MANUAL += [("factory_workers_per_1000", y, "Haveri", "135 men and 244 women printed in both editions (about 5 workers per factory); 3,200-10,300 men in every later one")
           for y in ("2018-19", "2019-20")]
MANUAL += [("bank_deposits_per_capita_rs", y, "Chitradurga", "total deposits printed as Rs 643 crore and Rs 343 crore against Rs 8,464 crore or more in every later edition")
           for y in ("2018-19", "2019-20")]


def find(keys, X):
    rows = []
    for f in X.columns:
        if f in SKIP:
            continue
        v = X[f]
        pos = v.where(v > 0)
        rel = pos / pos.groupby(keys["year"]).transform("median")
        for i in X.index[v.notna()]:
            same = (keys["district"] == keys["district"][i]) & (X.index != i)
            others = rel[same].dropna()
            if v[i] == 0:
                if len(others) >= 3 and (v[same].dropna() > 0).mean() >= 0.6:
                    rows.append((f, keys["year"][i], keys["district"][i], 0.0, np.nan, "zero",
                                 "printed as 0 although the district reports it in most other years"))
                continue
            if len(others) < 4:
                continue
            m = others.median()
            agree = others.between(m / AGREE, m * AGREE).mean()
            r = rel[i] / m
            if agree >= 0.75 and (r >= FACTOR or r <= 1 / FACTOR):
                rows.append((f, keys["year"][i], keys["district"][i], v[i], m * v[i] / rel[i], "isolated",
                             f"{r:.3g} times the level of the district's other years, which agree with each other"))
    # leave two-year runs at either end of the series alone
    years = sorted(keys["year"].unique())
    iso = {(r[0], r[1], r[2]): r[3] > r[4] for r in rows if r[5] == "isolated"}
    run = set()
    for (f, y, d), high in iso.items():
        for pair in (years[:2], years[-2:]):
            if y in pair and all(iso.get((f, q, d)) == high for q in pair):
                run.add((f, y, d))
    rows = [r for r in rows if r[:3] not in run]
    for f, y, d, why in MANUAL:
        i = X.index[(keys["year"] == y) & (keys["district"] == d)][0]
        rows = [r for r in rows if r[:3] != (f, y, d)]
        rows.append((f, y, d, X[f][i], np.nan, "manual", why))
    out = pd.DataFrame(rows, columns=["feature", "year", "district", "value_as_printed", "level_suggested_by_other_years", "rule", "reason"])
    return out.round({"value_as_printed": 4, "level_suggested_by_other_years": 4}).sort_values(["feature", "year", "district"])


if __name__ == "__main__":
    keys, X, _ = build_features(load(ROOT / "data" / "all_parameters_combined.csv"), drop_anomalies=False)
    a = find(keys, X)
    a.to_csv(ROOT / "data" / "source_anomalies.csv", index=False)
    print(len(a), "of", int(X.notna().sum().sum()), "values listed")
    print(a.drop(columns="reason").to_string(index=False))
