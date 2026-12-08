"""Extra analyses on top of the development index and income model.

- pca_weights:   data-driven weights for the nine sub-indices (first principal component)
- rank_sensitivity: how stable each district's rank is when the weights change
- forecast:      next two years' index per district, with a backtest against a naive baseline
- shap_values:   per-district explanation of the income model (which indicators push it up/down)
- morans_i:      do developed districts cluster geographically?
- fixed_effects: within-district analysis (district + year fixed effects) of income on the sub-indices
"""
import json
import numpy as np
import pandas as pd

SEED = 42
PARAMS = ["agriculture", "education", "healthcare", "industry_economy", "road_transport",
          "digital_connectivity", "human_capital", "energy_environment", "public_amenities"]
SUB = [f"{p}_index" for p in PARAMS]


# ---------------------------------------------------------------- PCA weights
def pca_weights(idx):
    from sklearn.decomposition import PCA
    Z = idx[SUB].values
    Z = (Z - Z.mean(0)) / Z.std(0)
    pca = PCA(n_components=3, random_state=SEED).fit(Z)
    load = pca.components_[0]
    if load.sum() < 0:
        load = -load
    w = np.clip(load, 0, None)
    w = w / w.sum()
    return pd.DataFrame({"parameter": PARAMS, "pca_weight": w.round(4), "pc1_loading": load.round(4)}), \
        [round(float(v), 4) for v in pca.explained_variance_ratio_]


# ---------------------------------------------------------- rank sensitivity
def rank_sensitivity(idx, n=3000):
    rng = np.random.default_rng(SEED)
    W = rng.dirichlet(np.ones(len(SUB)) * 2.0, size=n)  # random but not extreme weightings
    rows = []
    for y, g in idx.groupby("year"):
        S = g[SUB].values @ W.T / 1.0                     # districts x draws (weights sum to 1)
        ranks = (-S).argsort(0).argsort(0) + 1
        base = g["development_index"].rank(ascending=False).values
        for i, d in enumerate(g["district"].values):
            r = ranks[i]
            rows.append({"year": y, "district": d, "rank_equal_weights": int(base[i]),
                         "rank_p05": int(np.percentile(r, 5)), "rank_median": int(np.median(r)),
                         "rank_p95": int(np.percentile(r, 95))})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ forecast
def _fit_predict(years, vals, target_years, kind):
    years, vals = np.asarray(years, float), np.asarray(vals, float)
    if kind == "naive":
        return np.full(len(target_years), vals[-1])
    b, a = np.polyfit(years, vals, 1)
    trend = a + b * np.asarray(target_years, float)
    if kind == "trend":
        return trend
    return 0.5 * trend + 0.5 * vals[-1]                  # damped: half trend, half last value


def forecast(idx, horizon=(2025, 2026)):
    """Backtest on 2023 & 2024 using data up to 2022, pick the best method, then forecast."""
    bt = []
    for kind in ("naive", "trend", "damped"):
        err = []
        for d, g in idx.groupby("district"):
            g = g.sort_values("year_start")
            tr, te = g[g.year_start <= 2022], g[g.year_start > 2022]
            if len(tr) < 3 or te.empty:
                continue
            p = _fit_predict(tr.year_start, tr.development_index, te.year_start, kind)
            err += list(np.abs(p - te.development_index.values))
        bt.append({"method": kind, "backtest_mae_points": round(float(np.mean(err)), 3)})
    bt = pd.DataFrame(bt).sort_values("backtest_mae_points")
    best = bt.iloc[0]["method"]
    sd = float(bt.iloc[0]["backtest_mae_points"]) * 1.25  # ~1 s.d. from the backtest error
    rows = []
    for d, g in idx.groupby("district"):
        g = g.sort_values("year_start")
        if len(g) < 3:
            continue
        p = _fit_predict(g.year_start, g.development_index, horizon, best)
        for h, (yr, v) in enumerate(zip(horizon, p), start=1):
            rows.append({"district": d, "year": f"{yr}-{str(yr + 1)[2:]}", "forecast_index": round(float(v), 2),
                         "low_80": round(float(v - 1.28 * sd * np.sqrt(h)), 2),
                         "high_80": round(float(v + 1.28 * sd * np.sqrt(h)), 2)})
    return pd.DataFrame(rows), bt, best


# ---------------------------------------------------------------------- SHAP
def shap_values(model, feats):
    import shap
    ex = shap.TreeExplainer(model)
    sv = ex.shap_values(feats)
    return pd.DataFrame(sv, columns=feats.columns, index=feats.index), float(np.ravel(ex.expected_value)[0])


# ----------------------------------------------------------------- Moran's I
def adjacency(geojson_path, name_fix=None):
    from shapely.geometry import shape
    g = json.load(open(geojson_path))
    name_fix = name_fix or {}
    geoms = {name_fix.get(f["properties"]["district"], f["properties"]["district"]): shape(f["geometry"]).buffer(0)
             for f in g["features"]}
    names = sorted(geoms)
    nb = {n: [m for m in names if m != n and geoms[n].buffer(0.01).intersects(geoms[m])] for n in names}
    return nb


def morans_i(values, nb, perms=999):
    names = [n for n in nb if n in values]
    x = np.array([values[n] for n in names], float)
    z = x - x.mean()
    W = np.array([[1.0 if m in nb[n] else 0.0 for m in names] for n in names])
    W = W / W.sum(1, keepdims=True).clip(1)
    I = len(x) / W.sum() * (z @ W @ z) / (z @ z)
    rng = np.random.default_rng(SEED)
    sims = []
    for _ in range(perms):
        zp = rng.permutation(z)
        sims.append(len(x) / W.sum() * (zp @ W @ zp) / (zp @ zp))
    p = (np.sum(np.array(sims) >= I) + 1) / (perms + 1)
    return float(I), float(p)


# ------------------------------------------------------------ fixed effects
def fixed_effects(idx, pci):
    """log(per-capita income) on the nine sub-indices with district and year fixed effects.
    Uses only changes *within* each district over time, so fixed district traits
    (location, history, geography) cannot drive the result. Still not proof of causation."""
    import statsmodels.formula.api as smf
    d = idx.copy()
    d["log_pci"] = np.log(pci)
    d = d.dropna(subset=["log_pci"])
    for c in SUB:
        d[c + "_z"] = (d[c] - d[c].mean()) / d[c].std()
    # human_capital is built only from Census-2011 figures, which never change within a district,
    # so fixed effects cannot estimate it; leave it out.
    use = [c for c in SUB if c != "human_capital_index"]
    rhs = " + ".join(c + "_z" for c in use)
    m = smf.ols(f"log_pci ~ {rhs} + C(district) + C(year)", data=d).fit(
        cov_type="cluster", cov_kwds={"groups": d["district"]})
    rows = []
    for c, p in zip(SUB, PARAMS):
        if c not in use:
            continue
        b = m.params[c + "_z"]; lo, hi = m.conf_int().loc[c + "_z"]
        rows.append({"parameter": p, "effect_pct_per_1sd": round(100 * (np.exp(b) - 1), 2),
                     "ci95_low_pct": round(100 * (np.exp(lo) - 1), 2), "ci95_high_pct": round(100 * (np.exp(hi) - 1), 2),
                     "p_value": round(float(m.pvalues[c + "_z"]), 4)})
    return pd.DataFrame(rows), round(float(m.rsquared_within if hasattr(m, "rsquared_within") else m.rsquared), 3)
