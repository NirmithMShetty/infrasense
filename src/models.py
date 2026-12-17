"""Two models:
1. Development tiers - KMeans on the 9 sub-indices (unsupervised).
2. Income model - predicts log per-capita income from the 9 parameters' features (supervised).
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.metrics import r2_score, mean_absolute_error, silhouette_score
from sklearn.inspection import permutation_importance

SEED = 42
BASELINE = "no_change_baseline"
TIER_NAMES = ["Tier 1 - Most developed", "Tier 2 - Developing", "Tier 3 - Lagging", "Tier 4 - Least developed"]


def fit_tiers(index_df, k=4):
    """Tiers: 1-D k-means (natural breaks) on the development index, so tiers follow the ranking.
    Profiles: k-means on the 9 standardised sub-indices, describing *how* a district is developed."""
    ddi = index_df[["development_index"]].values
    km1 = KMeans(n_clusters=k, n_init=50, random_state=SEED).fit(ddi)
    order = np.argsort(-km1.cluster_centers_.ravel())
    tier_of = {lab: TIER_NAMES[i] for i, lab in enumerate(order)}
    cols = [c for c in index_df.columns if c.endswith("_index") and c != "development_index"]
    Z = StandardScaler().fit_transform(index_df[cols])
    km2 = KMeans(n_clusters=k, n_init=50, random_state=SEED).fit(Z)
    sil = silhouette_score(Z, km2.labels_)
    # name each profile by its two strongest sub-indices
    cent = pd.DataFrame(km2.cluster_centers_, columns=[c.replace("_index", "") for c in cols])
    prof = {i: "Strong in " + " & ".join(cent.loc[i].sort_values(ascending=False).index[:2]).replace("_", " ") for i in range(k)}
    out = index_df[["year", "district"]].copy()
    out["tier"] = [tier_of[l] for l in km1.labels_]
    out["profile"] = [prof[l] for l in km2.labels_]
    breaks = sorted(km1.cluster_centers_.ravel(), reverse=True)
    return out, (km1, km2), sil

def candidates():
    return {
        "ridge_regression": make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30))),
        "random_forest": RandomForestRegressor(n_estimators=500, min_samples_leaf=2, random_state=SEED, n_jobs=-1),
        "gradient_boosting": GradientBoostingRegressor(n_estimators=400, learning_rate=0.03, max_depth=3,
                                                       subsample=0.8, random_state=SEED),
    }


def _metrics(y_log, p_log, off):
    y, p = np.exp(y_log + off), np.exp(p_log + off)
    return {"r2_relative": r2_score(y_log, p_log), "r2_rupees": r2_score(y, p), "mae_rs": mean_absolute_error(y, p),
            "mape_pct": float(np.mean(np.abs(p - y) / y) * 100)}


def evaluate(X, y_log, keys, off):
    """Two honest tests:
    - time holdout: train on 2018-19..2022-23, predict 2023-24 and 2024-25
    - unseen districts: 5-fold GroupKFold, each district's rows held out together
    """
    rows = []
    feats = X
    train = keys["year_start"] <= 2022
    # Baseline: every district keeps its last known (2022-23) position relative to the state average.
    # It needs no indicators at all, so a model must beat it to claim skill at forecasting income.
    last = (pd.DataFrame({"district": keys["district"], "start": keys["year_start"], "y": y_log})[train]
            .sort_values("start").groupby("district")["y"].last())
    r = _metrics(y_log[~train], keys["district"][~train].map(last), off[~train])
    rows.append({"model": BASELINE, "test": "time holdout (2023-24, 2024-25)", **r})
    for name, m in candidates().items():
        m.fit(feats[train], y_log[train])
        r = _metrics(y_log[~train], m.predict(feats[~train]), off[~train])
        rows.append({"model": name, "test": "time holdout (2023-24, 2024-25)", **r})
        preds = np.zeros(len(y_log))
        for tr, te in GroupKFold(n_splits=5).split(feats, y_log, keys["district"]):
            mm = candidates()[name]
            mm.fit(feats.iloc[tr], y_log.iloc[tr])
            preds[te] = mm.predict(feats.iloc[te])
        r = _metrics(y_log, preds, off)
        rows.append({"model": name, "test": "unseen districts (5-fold by district)", **r})
    return pd.DataFrame(rows)


def fit_final(name, X, y_log, keys):
    feats = X
    m = candidates()[name].fit(feats, y_log)
    imp = permutation_importance(m, feats, y_log, n_repeats=20, random_state=SEED)
    importance = pd.DataFrame({"feature": feats.columns, "importance": imp.importances_mean}).sort_values("importance", ascending=False)
    return m, importance, feats
