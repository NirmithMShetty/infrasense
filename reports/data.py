"""Everything the three PDFs quote, read from outputs/ or recomputed the same way main.py does it."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from features import load, build_features, impute  # noqa: E402
from models import candidates  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

OUT = ROOT / "outputs"
LABEL = {"female_literacy_2011": "Female literacy (2011)", "bank_branches_per_lakh": "Bank branches per lakh",
         "literacy_rate_2011": "Literacy rate (2011)", "main_worker_share": "Main-worker share",
         "electricity_kwh_per_capita": "Electricity per person", "non_agri_worker_share": "Non-farm workers",
         "post_offices_per_lakh": "Post offices per lakh", "immunisation_per_1000": "Immunisation per 1,000",
         "factory_workers_per_1000": "Factory workers per 1,000", "ration_shops_per_lakh": "Ration shops per lakh",
         "electricity_consumers_per_1000": "Electricity connections", "irrigated_share_pct": "Irrigated share"}
PARAM = {"agriculture": "Agriculture", "education": "Education", "healthcare": "Healthcare",
         "industry_economy": "Industry & economy", "road_transport": "Roads & transport",
         "digital_connectivity": "Digital connectivity", "human_capital": "Human capital",
         "energy_environment": "Energy & environment", "public_amenities": "Public amenities"}
KK = {"Bidar", "Kalaburagi", "Yadgir", "Raichur", "Koppal", "Ballari", "Vijayanagara"}


def csv(name):
    return pd.read_csv(OUT / f"{name}.csv")


def errors():
    """Each district's error in both tests, with the saved model's settings."""
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    k, raw, _ = build_features(df)
    X, pci = impute(k, raw), df["per_capita_income_current_rs"]
    ok = pci.notna()
    y = np.log(pci[ok])
    off = y.groupby(k.loc[ok, "year"]).transform("mean").reset_index(drop=True)
    X, k, y = X[ok].reset_index(drop=True), k[ok].reset_index(drop=True), y.reset_index(drop=True)
    y = y - off
    tr, best = k.year_start <= 2022, json.load(open(OUT / "summary.json"))["best_income_model"]
    a = pd.Series(candidates()[best].fit(X[tr], y[tr]).predict(X[~tr]), index=X.index[~tr])
    b = pd.Series(0.0, index=X.index)
    for i, j in GroupKFold(n_splits=5).split(X, y, k.district):
        b.iloc[j] = candidates()[best].fit(X.iloc[i], y.iloc[i]).predict(X.iloc[j])
    ea, eb = (np.exp(a - y[~tr]) - 1).abs() * 100, (np.exp(b - y) - 1).abs() * 100
    t = pd.DataFrame({"a": ea.groupby(k.district[~tr]).mean(), "b": eb.groupby(k.district).mean()}).sort_values("b", ascending=False)
    pts = pd.DataFrame({"district": k.district[~tr], "actual": np.exp(y[~tr] + off[~tr]), "pred": np.exp(a + off[~tr])})
    return df, t, pts, float(ea.mean()), float(eb.mean())


def collect():
    df, err, pts, mean_a, mean_b = errors()
    idx = csv("development_index")
    now = idx[idx.year == idx.year.max()].sort_values("development_index", ascending=False).reset_index(drop=True)
    m = csv("model_scores")
    score = {(r.model, "a" if r.test.startswith("time") else "b"): r for r in m.itertuples()}
    best = json.load(open(OUT / "summary.json"))["best_income_model"]
    # the recomputed errors must be the published ones
    assert abs(mean_a - score[best, "a"].mape_pct) < .02 and abs(mean_b - score[best, "b"].mape_pct) < .02
    j = idx.merge(df[["year", "district", "per_capita_income_current_rs"]], on=["year", "district"])
    corr = {y: float(g.development_index.corr(g.per_capita_income_current_rs, method="spearman")) for y, g in j.groupby("year")}
    shap = csv("shap_values")
    shap = shap[shap.year == shap.year.max()].set_index("district").drop(columns="year").astype(float)
    w = csv("pca_weights").set_index("parameter").pca_weight
    pca_rank = (now.set_index("district")[[f"{p}_index" for p in w.index]].values @ w.values)
    pca_rank = pd.Series(pca_rank, index=now.district).rank(ascending=False).astype(int)
    sens = csv("rank_sensitivity")
    dash = json.load(open(ROOT / "dashboard" / "data.json", encoding="utf8"))
    sdgj = json.load(open(ROOT / "dashboard" / "sdg9.json", encoding="utf8"))
    sdg = csv("sdg9_scores").sort_values("rank")
    sdg["sdg9"] = sdg.district.map({d["d"]: d["sdg9"] for d in sdgj["districts"]})   # unrounded, so it rounds as the page does
    return dict(now=now, err=err, pts=pts, score=score, corr=corr, pca=w, pca_rank=pca_rank, best=best,
                shap=(np.exp(shap) - 1) * 100, imp=csv("feature_importance"), map=dash["map"], cuts=dash["tierCuts"],
                sens=sens[sens.year == sens.year.max()].set_index("district"),
                moran=csv("spatial_morans_i").set_index("year").morans_i, back=csv("forecast_backtest"),
                fe=csv("fixed_effects"), summary=json.load(open(OUT / "summary.json")),
                sdg=sdg, sdgj=sdgj,
                pci=df[df.year == df.year.max()].set_index("district").per_capita_income_current_rs,
                fixes=len(pd.read_csv(ROOT / "data" / "cell_corrections.csv")),
                odd=len(pd.read_csv(ROOT / "data" / "source_anomalies.csv")))
