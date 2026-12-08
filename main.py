"""Run the full pipeline: features -> development index -> tiers -> income model -> outputs.

    python main.py
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
from features import load, build_features, impute  # noqa: E402
from index import development_index  # noqa: E402
from models import fit_tiers, evaluate, fit_final  # noqa: E402
import analysis as an  # noqa: E402

OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
(ROOT / "models").mkdir(exist_ok=True)


def main():
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    keys, X_raw, meta = build_features(df)
    X = impute(keys, X_raw)
    meta.to_csv(OUT / "feature_list.csv", index=False)

    # 1. Development index
    idx, scaled = development_index(keys, X, meta)
    idx["rank_in_year"] = idx.groupby("year")["development_index"].rank(ascending=False).astype(int)

    # 2. Tiers
    tiers, km, sil = fit_tiers(idx)
    idx = idx.merge(tiers, on=["year", "district"])
    idx.to_csv(OUT / "development_index.csv", index=False)
    joblib.dump(km, ROOT / "models" / "tier_kmeans.joblib")

    # 3. Income model: log per-capita income relative to that year's state average
    pci = df["per_capita_income_current_rs"]
    ok = pci.notna()
    y = np.log(pci[ok])
    off = y.groupby(keys.loc[ok, "year"]).transform("mean")
    y_rel = y - off
    Xm, km_ = X[ok].reset_index(drop=True), keys[ok].reset_index(drop=True)
    y_rel, off = y_rel.reset_index(drop=True), off.reset_index(drop=True)
    scores = evaluate(Xm, y_rel, km_, off)
    scores.round(3).to_csv(OUT / "model_scores.csv", index=False)
    best = (scores[scores.test.str.startswith("unseen")].sort_values("mae_rs").iloc[0]["model"])
    model, importance, feats = fit_final(best, Xm, y_rel, km_)
    importance = importance.merge(meta, on="feature", how="left")
    importance.to_csv(OUT / "feature_importance.csv", index=False)
    joblib.dump({"model": model, "features": list(feats.columns), "target": "log(per-capita income) minus year mean"},
                ROOT / "models" / "income_model.joblib")

    # 4. Extra analyses
    w, evr = an.pca_weights(idx)
    w.to_csv(OUT / "pca_weights.csv", index=False)
    sens = an.rank_sensitivity(idx)
    sens.to_csv(OUT / "rank_sensitivity.csv", index=False)
    fc, bt, fc_method = an.forecast(idx)
    fc.to_csv(OUT / "forecast.csv", index=False); bt.to_csv(OUT / "forecast_backtest.csv", index=False)
    sv, base = an.shap_values(model, feats)
    sv.insert(0, "district", km_["district"].values); sv.insert(0, "year", km_["year"].values)
    sv.round(5).to_csv(OUT / "shap_values.csv", index=False)
    cur = ROOT / "data" / "karnataka_districts_current.geojson"
    geo = cur if cur.exists() else ROOT / "data" / "karnataka_districts_2011.geojson"
    nb = an.adjacency(geo, {"Chamarajanagara": "Chamarajanagar"})
    moran = []
    for y, g in idx.groupby("year"):
        v = dict(zip(g.district, g.development_index))
        if "Vijayanagara" in v and "Vijayanagara" not in nb:   # 2011 map: Ballari's shape covers both districts
            v["Ballari"] = (v["Ballari"] + v.pop("Vijayanagara")) / 2
        I, p = an.morans_i(v, nb)
        moran.append({"year": y, "morans_i": round(I, 3), "p_value": round(p, 3)})
    pd.DataFrame(moran).to_csv(OUT / "spatial_morans_i.csv", index=False)
    json.dump(nb, open(OUT / "district_neighbours.json", "w"), indent=1)
    fe, fe_r2 = an.fixed_effects(idx, df["per_capita_income_current_rs"])
    fe.to_csv(OUT / "fixed_effects.csv", index=False)

    summary = {"tiers_silhouette": round(float(sil), 3), "best_income_model": best,
               "rows": int(len(df)), "features": int(X.shape[1]),
               "pca_explained_variance": evr, "forecast_method": fc_method,
               "forecast_backtest_mae": float(bt.iloc[0]["backtest_mae_points"]),
               "shap_base_value": round(base, 4), "fixed_effects_r2": fe_r2,
               "morans_i": moran}
    json.dump(summary, open(OUT / "summary.json", "w"), indent=2)
    print(scores.round(3).to_string(index=False))
    print(summary)
    print(importance.head(8).to_string(index=False))
    print(w.to_string(index=False)); print(bt.to_string(index=False)); print(pd.DataFrame(moran).to_string(index=False)); print(fe.to_string(index=False))
    latest = idx[idx.year == idx.year.max()].sort_values("development_index", ascending=False)
    print(latest[["district", "development_index", "tier"]].to_string(index=False))
    return df, keys, X, meta, idx, scaled, model, feats


if __name__ == "__main__":
    main()
