"""Export everything the web dashboard needs into dashboard/data.js (one JS object)."""
import json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
from features import load, build_features, impute
from index import development_index
from models import fit_tiers

LABELS = {
 "irrigated_share_pct": ("Net irrigated area", "% of net sown"), "cropping_intensity_pct": ("Cropping intensity", "%"),
 "foodgrain_yield_t_per_ha": ("Food-grain output", "t per ha sown"), "milk_kg_per_person": ("Milk production", "kg per person a year"),
 "school_enrolment_per_1000": ("School enrolment", "per 1,000 people"), "schools_per_lakh": ("Schools", "per lakh people"),
 "primary_pupil_teacher_ratio": ("Primary pupil-teacher ratio", "pupils per teacher"), "literacy_rate_2011": ("Literacy rate (2011)", "%"),
 "engineering_students_per_lakh": ("Engineering students", "per lakh people"),
 "immunisation_per_1000": ("Children immunised (DPT/Penta)", "per 1,000 people"), "measles_coverage_ratio": ("Measles/MR vs DPT coverage", "ratio"),
 "family_welfare_per_1000": ("Family-welfare services", "per 1,000 people"),
 "factories_per_lakh": ("Factories", "per lakh people"), "factory_workers_per_1000": ("Factory workers", "per 1,000 people"),
 "ssi_units_per_lakh": ("Small-scale units", "per lakh people"), "bank_branches_per_lakh": ("Bank branches", "per lakh people"),
 "bank_deposits_per_capita_rs": ("Bank deposits", "Rs per person"), "credit_deposit_ratio_pct": ("Credit-deposit ratio", "%"),
 "highway_km_per_100km2": ("Highways & district roads", "km per 100 km²"), "rural_road_km_per_100km2": ("Rural roads", "km per 100 km²"),
 "pct_habitations_all_weather_road": ("Habitations with all-weather road", "%"), "railway_km_per_100km2": ("Railway line", "km per 100 km²"),
 "mobiles_per_1000": ("Mobile connections", "per 1,000 people"), "internet_per_1000": ("Internet connections", "per 1,000 people"),
 "landlines_per_1000": ("Landlines", "per 1,000 people"), "post_offices_per_lakh": ("Post offices", "per lakh people"),
 "non_agri_worker_share": ("Non-farm share of workers (2011)", "share"), "main_worker_share": ("Main (full-year) workers (2011)", "share"),
 "female_literacy_2011": ("Female literacy (2011)", "%"), "mgnrega_days_per_capita": ("MGNREGA work-days", "days per person"),
 "electricity_kwh_per_capita": ("Electricity use", "kWh per person"), "electricity_consumers_per_1000": ("Electricity connections", "per 1,000 people"),
 "forest_cover_pct": ("Forest cover", "% of area"),
 "anganwadis_per_lakh": ("Anganwadi centres", "per lakh people"), "pct_habitations_50lpcd_water": ("Habitations with >50 L/day water", "%"),
 "police_stations_per_lakh": ("Police stations", "per lakh people"), "ration_shops_per_lakh": ("Ration shops", "per lakh people"),
 "piped_water_schemes_per_lakh": ("Piped water schemes", "per lakh people"),
}
FIXED = {"literacy_rate_2011", "non_agri_worker_share", "main_worker_share", "female_literacy_2011", "forest_cover_pct"}  # census/land: not policy levers


def main():
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    keys, X_raw, meta = build_features(df)
    X = impute(keys, X_raw)
    idx, _ = development_index(keys, X, meta)
    tiers, (km1, km2), _ = fit_tiers(idx)
    idx = idx.merge(tiers, on=["year", "district"])
    feats = list(X.columns)

    bounds = {}
    for y, g in X.groupby(keys["year"]):
        bounds[y] = {c: [round(float(g[c].quantile(0.05)), 6), round(float(g[c].quantile(0.95)), 6)] for c in feats}
    cents = sorted(km1.cluster_centers_.ravel(), reverse=True)
    cuts = [round((a + b) / 2, 3) for a, b in zip(cents, cents[1:])]

    # browser-side income model (ridge on standardised features, target = log PCI minus year mean)
    pci = df["per_capita_income_current_rs"]; ok = pci.notna()
    ylog = np.log(pci[ok]); yoff = ylog.groupby(keys.loc[ok, "year"]).mean()
    sc = StandardScaler().fit(X[ok])
    rg = RidgeCV(alphas=np.logspace(-2, 3, 30)).fit(sc.transform(X[ok]), ylog - keys.loc[ok, "year"].map(yoff))

    rows = []
    for i in range(len(df)):
        r = idx.iloc[i]
        rows.append({"y": keys.year[i], "d": keys.district[i],
                     "x": [None if pd.isna(v) else round(float(v), 5) for v in X.iloc[i]],
                     "sub": [round(float(r[f"{p}_index"]), 2) for p in PARAMS],
                     "ddi": round(float(r.development_index), 2), "tier": r.tier, "profile": r.profile,
                     "pci": None if pd.isna(pci[i]) else int(pci[i])})
    out = {
        "params": PARAMS,
        "features": [{"id": c, "label": LABELS[c][0], "unit": LABELS[c][1], "p": meta.parameter[i], "hib": bool(meta.higher_is_better[i]),
                      "fixed": c in FIXED} for i, c in enumerate(feats)],
        "years": sorted(keys.year.unique().tolist()), "bounds": bounds, "tierCuts": cuts,
        "tierNames": ["Tier 1 · Most developed", "Tier 2 · Developing", "Tier 3 · Lagging", "Tier 4 · Least developed"],
        "rows": rows,
        "ridge": {"mean": sc.mean_.round(6).tolist(), "std": sc.scale_.round(6).tolist(), "coef": rg.coef_.round(6).tolist(),
                  "b": round(float(rg.intercept_), 6), "yoff": {k: round(float(v), 6) for k, v in yoff.items()}},
        "map": map_paths(),
    }
    # ---- v2 extras -------------------------------------------------------------
    O = ROOT / "outputs"
    pw = pd.read_csv(O / "pca_weights.csv").set_index("parameter")["pca_weight"]
    out["pcaWeights"] = [float(pw[p]) for p in PARAMS]
    fc = pd.read_csv(O / "forecast.csv")
    out["forecast"] = {d: [[r.year, r.forecast_index, r.low_80, r.high_80] for r in g.itertuples()] for d, g in fc.groupby("district")}
    sens = pd.read_csv(O / "rank_sensitivity.csv")
    sk = {(r.year, r.district): [int(r.rank_p05), int(r.rank_p95)] for r in sens.itertuples()}
    shp = pd.read_csv(O / "shap_values.csv")
    shk = {(r["year"], r["district"]): [round(float(r[c]), 4) for c in feats] for _, r in shp.iterrows()}
    # which feature values are estimates: imputed, or built from a cleaned/corrected raw cell
    import re as _re
    src = (ROOT / "src" / "features.py").read_text()
    deps = {}
    for line in src.splitlines():
        m = _re.match(r'\s*add\("([a-z0-9_]+)"', line)
        if m: deps[m.group(1)] = set(_re.findall(r'd\["([a-z0-9_]+)"\]', line))
    for f_, ds in deps.items():
        if "pop" in src and "_div(" in "": pass
    corr = pd.read_csv(ROOT.parent / "deliver" / "qa" / "cell_corrections.csv") if (ROOT.parent / "deliver" / "qa" / "cell_corrections.csv").exists() else pd.read_csv(ROOT / "data" / "cell_corrections.csv")
    # the last entry for a cell is the one in use; values read from the printed page are not estimates
    last = {(r.year, r.district, r.indicator): str(r.reason) for r in corr.itertuples()}
    ck = {k for k, why in last.items() if any(w in why for w in ("state total minus", "median of", "decimal point", "set blank"))}
    d2 = load(ROOT / "data" / "all_parameters_combined.csv")
    pop = d2["projected_population"]
    for i, r in enumerate(out["rows"]):
        k = (r["y"], r["d"])
        r["rr"] = sk.get(k)
        r["shap"] = shk.get(k)
        est = []
        for j, c in enumerate(feats):
            if pd.isna(X_raw.iloc[i][c]) or any((r["y"], r["d"], col) in ck for col in deps.get(c, ())):
                est.append(j)
        r["est"] = est
        r["pop"] = None if pd.isna(pop[i]) else int(pop[i])
        r["area"] = round(float(d2["geographical_area_ha"][i]) / 100, 1) if not pd.isna(d2["geographical_area_ha"][i]) else None   # km2
        r["sown"] = None if pd.isna(d2["net_sown_area_ha"][i]) else float(d2["net_sown_area_ha"][i])
    summ = json.load(open(O / "summary.json"))
    fe = pd.read_csv(O / "fixed_effects.csv")
    out["insights"] = {"moran": summ["morans_i"], "pcaVar": summ["pca_explained_variance"],
                       "fcMethod": summ["forecast_method"], "fcMae": summ["forecast_backtest_mae"],
                       "fe": fe.to_dict("records"), "shapBase": summ["shap_base_value"],
                       "scores": pd.read_csv(O / "model_scores.csv").round(3).to_dict("records")}
    (ROOT / "dashboard").mkdir(exist_ok=True)
    s = json.dumps(out, separators=(",", ":"), allow_nan=False)
    (ROOT / "dashboard" / "data.json").write_text(s)
    print("bytes", len(s), "cuts", cuts)


PARAMS = ["agriculture", "education", "healthcare", "industry_economy", "road_transport",
          "digital_connectivity", "human_capital", "energy_environment", "public_amenities"]
NAME_FIX = {"Chamarajanagara": "Chamarajanagar"}


def boundary_file():
    """Use a current boundary file (with Vijayanagara) if one has been added, else the 2011 map."""
    cur = ROOT / "data" / "karnataka_districts_current.geojson"
    return cur if cur.exists() else ROOT / "data" / "karnataka_districts_2011.geojson"


def map_paths(W=600):
    g = json.load(open(boundary_file()))
    pts = [c for f in g["features"] for poly in polys(f["geometry"]) for ring in poly for c in ring]
    minx = min(p[0] for p in pts); maxx = max(p[0] for p in pts); miny = min(p[1] for p in pts); maxy = max(p[1] for p in pts)
    k = math.cos(math.radians((miny + maxy) / 2))
    sx = W / ((maxx - minx) * k); H = (maxy - miny) * sx
    def pr(p): return ((p[0] - minx) * k * sx, (maxy - p[1]) * sx)
    paths = {}
    for f in g["features"]:
        name = NAME_FIX.get(f["properties"]["district"], f["properties"]["district"])
        dstr = []
        for poly in polys(f["geometry"]):
            for ring in poly:
                r = simplify([pr(p) for p in ring], 0.6)
                if len(r) < 3: continue
                dstr.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in r) + "Z")
        paths[name] = "".join(dstr)
    return {"w": W, "h": round(H), "paths": paths}


def polys(geom):
    return geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]


def simplify(pts, tol):
    if len(pts) < 4: return pts
    def rdp(a, b):
        (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; n = math.hypot(dx, dy) or 1e-9
        best, bi = 0, -1
        for i in range(a + 1, b):
            dd = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / n
            if dd > best: best, bi = dd, i
        if best > tol: return rdp(a, bi)[:-1] + rdp(bi, b)
        return [pts[a], pts[b]]
    sys.setrecursionlimit(10000)
    m = len(pts) // 2  # closed ring: simplify the two halves separately
    return rdp(0, m)[:-1] + rdp(m, len(pts) - 1)


if __name__ == "__main__":
    main()
