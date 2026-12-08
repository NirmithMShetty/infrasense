"""REST API over the trained models and the district data.

    uvicorn api.main:app --reload        # then open http://127.0.0.1:8000/docs

Endpoints
  GET  /years                          years in the data
  GET  /districts                      district names
  GET  /index?year=2024-25             development index, nine scores, rank and tier per district
  GET  /district/{name}?year=...       one district: scores, indicators, income
  POST /simulate                       new index, rank and tier after changing indicators
  POST /predict-income                 estimated per-capita income for a set of indicators
"""
import sys
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from features import load, build_features, impute, PARAMETERS  # noqa: E402

app = FastAPI(title="Karnataka District Development API", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@lru_cache
def state():
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    keys, X_raw, meta = build_features(df)
    X = impute(keys, X_raw)
    idx = pd.read_csv(ROOT / "outputs" / "development_index.csv")
    model = joblib.load(ROOT / "models" / "income_model.joblib")
    bounds = {y: (X.loc[g].quantile(0.05), X.loc[g].quantile(0.95)) for y, g in keys.groupby("year").groups.items()}
    pci = df["per_capita_income_current_rs"]
    year_mean = np.log(pci).groupby(keys["year"]).mean()
    cuts = (idx.groupby("tier")["development_index"].min().sort_values(ascending=False))
    return dict(df=df, keys=keys, X=X, meta=meta, idx=idx, model=model, bounds=bounds,
                pci=pci, year_mean=year_mean, cuts=cuts)


def _year(y):
    s = state()
    years = sorted(s["keys"]["year"].unique())
    if y is None:
        return years[-1]
    if y not in years:
        raise HTTPException(404, f"Unknown year {y}. Known: {years}")
    return y


def _row(district, year):
    s = state()
    m = (s["keys"]["district"].str.lower() == district.lower()) & (s["keys"]["year"] == year)
    if not m.any():
        raise HTTPException(404, f"No data for {district} in {year}")
    return m[m].index[0]


def score(x: pd.Series, year: str):
    """Development index for one district's indicators, using that year's scaling."""
    s = state()
    lo, hi = s["bounds"][year]
    hib = dict(zip(s["meta"].feature, s["meta"].higher_is_better))
    sc = {}
    for c in x.index:
        if hi[c] > lo[c]:
            v = (min(max(x[c], lo[c]), hi[c]) - lo[c]) / (hi[c] - lo[c]) * 100
        else:
            v = 50.0
        sc[c] = v if hib[c] else 100 - v
    sub = {p: float(np.mean([sc[f] for f in s["meta"][s["meta"].parameter == p].feature])) for p in PARAMETERS}
    return sub, float(np.mean(list(sub.values())))


def tier_of(v):
    for name, cut in state()["cuts"].items():
        if v >= cut:
            return name
    return state()["cuts"].index[-1]


@app.get("/years")
def years():
    return sorted(state()["keys"]["year"].unique())


@app.get("/districts")
def districts():
    return sorted(state()["keys"]["district"].unique())


@app.get("/index")
def index(year: str | None = Query(None, examples=["2024-25"])):
    y = _year(year)
    d = state()["idx"]
    return d[d.year == y].sort_values("rank_in_year").drop(columns=["year_start"]).to_dict("records")


@app.get("/district/{name}")
def district(name: str, year: str | None = None):
    s = state()
    y = _year(year)
    i = _row(name, y)
    r = s["idx"][(s["idx"].year == y) & (s["idx"].district == s["keys"].loc[i, "district"])].iloc[0]
    return {"district": r.district, "year": y, "development_index": r.development_index,
            "rank": int(r.rank_in_year), "tier": r.tier,
            "scores": {p: r[f"{p}_index"] for p in PARAMETERS},
            "per_capita_income_rs": None if pd.isna(s["pci"][i]) else float(s["pci"][i]),
            "indicators": s["X"].loc[i].round(4).to_dict()}


class SimRequest(BaseModel):
    district: str
    year: str | None = None
    changes: dict[str, float] = Field(default_factory=dict,
                                      examples=[{"schools_per_lakh": 120, "internet_per_1000": 40}])


@app.post("/simulate")
def simulate(req: SimRequest):
    s = state()
    y = _year(req.year)
    i = _row(req.district, y)
    unknown = set(req.changes) - set(s["X"].columns)
    if unknown:
        raise HTTPException(422, f"Unknown indicators: {sorted(unknown)}")
    x0 = s["X"].loc[i]
    x1 = x0.copy()
    for k, v in req.changes.items():
        x1[k] = v
    sub0, d0 = score(x0, y)
    sub1, d1 = score(x1, y)
    others = [score(s["X"].loc[j], y)[1] for j in s["keys"].index[(s["keys"].year == y)] if j != i]
    inc = _income(x1, y), _income(x0, y)
    return {"district": s["keys"].loc[i, "district"], "year": y,
            "before": {"development_index": round(d0, 2), "rank": 1 + sum(o > d0 for o in others), "tier": tier_of(d0)},
            "after": {"development_index": round(d1, 2), "rank": 1 + sum(o > d1 for o in others), "tier": tier_of(d1),
                      "scores": {k: round(v, 2) for k, v in sub1.items()}},
            "income_change_pct": round((inc[0] / inc[1] - 1) * 100, 2),
            "note": "Association across districts, not a causal estimate."}


def _income(x, year):
    s = state()
    m = s["model"]
    p = m["model"].predict(pd.DataFrame([x[m["features"]].values], columns=m["features"]))[0]
    return float(np.exp(p + s["year_mean"][year]))


class PredictRequest(BaseModel):
    year: str | None = None
    indicators: dict[str, float]


@app.post("/predict-income")
def predict_income(req: PredictRequest):
    s = state()
    y = _year(req.year)
    feats = s["model"]["features"]
    missing = [f for f in feats if f not in req.indicators]
    x = s["X"][s["keys"].year == y].median()   # fill anything not given with the state median
    for k, v in req.indicators.items():
        if k in x.index:
            x[k] = v
    return {"year": y, "per_capita_income_rs": round(_income(x, y)), "filled_with_state_median": missing}
