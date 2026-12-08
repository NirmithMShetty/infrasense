"""District Development Index (DDI).

Each feature is scaled 0-100 within each year (clipped at the 5th/95th percentile so
Bengaluru Urban does not flatten everyone else), flipped where lower is better,
averaged into 9 parameter sub-indices, and the sub-indices are averaged (equal weights)
into the overall DDI.
"""
import pandas as pd


def scale_within_year(keys, X, meta):
    S = pd.DataFrame(index=X.index)
    higher = dict(zip(meta.feature, meta.higher_is_better))
    for c in X.columns:
        out = pd.Series(index=X.index, dtype=float)
        for y, idx in keys.groupby("year").groups.items():
            v = X.loc[idx, c]
            lo, hi = v.quantile(0.05), v.quantile(0.95)
            v = v.clip(lo, hi)
            s = (v - lo) / (hi - lo) * 100 if hi > lo else v * 0 + 50
            out.loc[idx] = s if higher[c] else 100 - s
        S[c] = out
    return S


def development_index(keys, X, meta):
    S = scale_within_year(keys, X, meta)
    sub = pd.DataFrame(index=X.index)
    for p, feats in meta.groupby("parameter")["feature"]:
        sub[f"{p}_index"] = S[list(feats)].mean(axis=1)
    order = ["agriculture", "education", "healthcare", "industry_economy", "road_transport",
             "digital_connectivity", "human_capital", "energy_environment", "public_amenities"]
    sub = sub[[f"{p}_index" for p in order]]
    sub["development_index"] = sub.mean(axis=1)
    return pd.concat([keys, sub.round(2)], axis=1), S
