"""SDG 9 for districts: a score built on the goal's own targets, and a planner that spends a state budget on it.

Score    Each indicator is scaled 0-100 between the lowest district and the 95th percentile of districts in 2024-25,
         averaged inside its SDG target, and the five targets are averaged into the SDG 9 score.
Planner  Three kinds of work the state can buy. Each district has a limited need for each work, and each crore adds
         a known number of score points until that need is met, so the plan is a linear programme:
           maximise   state-average score gain, with points at the bottom of a scale worth more than those at the top
           subject to total spend <= budget, spend on one kind of work <= its cap, spend in lagging districts >= floor
         It is solved by taking the best return first and pricing the floor (see solve()); industrial estates are then
         rounded to whole ones. tests/test_sdg9.py checks the result against scipy's integer solver and checks
         that dashboard/planner.js, which runs the same method in the browser, gives the same plan.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from features import load, build_features, impute

ROOT = Path(__file__).resolve().parent.parent
YEAR = "2024-25"
N_LAGGING = 10

TARGETS = [("9.1", "Roads and rail"), ("9.2", "Industry"), ("9.3", "Small firms and finance"),
           ("9.5", "Innovation"), ("9.c", "Internet and phones")]
# id, SDG target, label, unit, yearbook pages (PDF page numbers of the 2024-25 edition), column codes
INDICATORS = [
    ("habitations", "9.1", "Habitations with an all-weather road", "% of habitations", [241], "1113-1115"),
    ("pucca", "9.1", "Rural roads that are paved (pucca)", "% of km", [240], "1109, 1112"),
    ("highways", "9.1", "Highways and major district roads", "km per 100 km²", [239], "1104-1106"),
    ("railway", "9.1", "Railway line", "km per 100 km²", [239], "1108"),
    ("factories", "9.2", "Registered factories", "per lakh people", [198], "926"),
    ("factory_workers", "9.2", "Factory workers", "per 1,000 people", [198], "927-928"),
    ("estates", "9.2", "Industrial estates", "per 10 lakh people", [214], "990"),
    ("ssi", "9.3", "Small-scale units registered", "per lakh people", [211], "977"),
    ("mudra", "9.3", "Mudra loans given in the year", "₹ per person", [223], "1026"),
    ("engineering", "9.5", "Engineering students", "per lakh people", [318, 319], "1462, 1466"),
    ("internet", "9.c", "Internet connections", "per 1,000 people", [243], "1124"),
    ("mobiles", "9.c", "Mobile connections", "per 1,000 people", [243], "1123"),
]
IDS = [i[0] for i in INDICATORS]
LEVERS = ["roads", "internet", "estates"]
# ₹ crore per unit (km, connection, estate) and km of road per newly connected habitation; sources in METHODS.md
COSTS = {"roads": 0.75, "internet": 0.00098, "estates": 15.0, "km_per_habitation": 1.4}
DEFAULTS = {"budget": 1000.0, "floor": 0.5, "cap": 0.4}


def _raw(year=YEAR):
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    keys, X_raw, _ = build_features(df)
    X = impute(keys, X_raw)
    return df, keys, X_raw, X


def district_table():
    """One row per district for 2024-25: the twelve indicators, raw quantities the planner needs, and value flags."""
    df, keys, X_raw, X = _raw()
    m = (keys["year"] == YEAR).to_numpy()
    d, x, raw = df[m].reset_index(drop=True), X[m].reset_index(drop=True), X_raw[m].reset_index(drop=True)
    extra = pd.read_csv(ROOT / "data" / "sdg9_extra_2024_25.csv").set_index("district")
    pop = d["projected_population"]
    estates = d["industrial_estates"].astype(float).copy()
    flags = {name: {} for name in d["district"]}
    for i, name in enumerate(d["district"]):  # estates do not vanish: a 0 after earlier estates is read as a misprint
        past = df[(df["district"] == name) & (df["year"] < YEAR) & (df["industrial_estates"] > 0)].sort_values("year")
        if estates[i] == 0 and len(past):
            estates[i] = past["industrial_estates"].iloc[-1]
            flags[name]["estates"] = (f"The yearbook prints 0 estates for {YEAR}, after {int(estates[i])} in "
                                      f"{past['year'].iloc[-1]}. The earlier figure is used.")
    out = pd.DataFrame({
        "district": d["district"], "population": pop,
        "habitations": x["pct_habitations_all_weather_road"],
        "pucca": d["rural_roads_pucca_km"] / d["rural_roads_total_km"] * 100,
        "highways": x["highway_km_per_100km2"], "railway": x["railway_km_per_100km2"],
        "factories": x["factories_per_lakh"], "factory_workers": x["factory_workers_per_1000"],
        "estates": estates / pop * 1e6, "ssi": x["ssi_units_per_lakh"],
        "mudra": d["district"].map(extra["mudra_loans_rs_crore"]) * 1e7 / pop,
        "engineering": x["engineering_students_per_lakh"],
        "internet": x["internet_per_1000"], "mobiles": x["mobiles_per_1000"],
        "rural_population": d["district"].map(extra["rural_population_2011"]),
        "habitations_total": d["habitations_total"], "rural_km": d["rural_roads_total_km"],
        "unpaved_km": d["rural_roads_total_km"] - d["rural_roads_pucca_km"],
        "internet_printed": d["internet_connections"], "estates_printed": d["industrial_estates"],
    })
    src = {"habitations": "pct_habitations_all_weather_road", "highways": "highway_km_per_100km2",
           "railway": "railway_km_per_100km2", "factories": "factories_per_lakh",
           "factory_workers": "factory_workers_per_1000", "ssi": "ssi_units_per_lakh",
           "engineering": "engineering_students_per_lakh", "internet": "internet_per_1000", "mobiles": "mobiles_per_1000"}
    for k, f in src.items():
        for name in d["district"][raw[f].isna()]:
            flags[name][k] = "The printed value cannot be right or is missing, so an estimate from this district's other years is used."
    for k in IDS:
        out[k] = out[k].astype(float)
    out["flags"] = out["district"].map(flags)
    return out


def goalposts(t):
    return {k: (float(t[k].min()), float(t[k].quantile(0.95))) for k in IDS}


def scores(t, posts=None):
    posts = posts or goalposts(t)
    s = pd.DataFrame({k: ((t[k] - posts[k][0]) / (posts[k][1] - posts[k][0])).clip(0, 1) * 100 for k in IDS})
    tg = pd.DataFrame({c: s[[i[0] for i in INDICATORS if i[1] == c]].mean(axis=1) for c, _ in TARGETS})
    out = pd.concat([t[["district", "population"]], tg], axis=1)
    out["sdg9"] = tg.mean(axis=1)
    out["rank"] = out["sdg9"].rank(ascending=False, method="first").astype(int)
    return out


def noise(years=("2021-22", "2022-23", "2023-24", "2024-25")):
    """How much the planner's inputs move from one yearbook to the next (median absolute change), used as their error."""
    df, keys, X_raw, _ = _raw()
    v = pd.DataFrame({"year": keys["year"], "district": keys["district"],
                      "internet": X_raw["internet_per_1000"], "estates": df["industrial_estates"].where(df["industrial_estates"] > 0),
                      "habitations": X_raw["pct_habitations_all_weather_road"],
                      "pucca": df["rural_roads_pucca_km"] / df["rural_roads_total_km"] * 100})
    out = {}
    for k in ("internet", "estates", "habitations", "pucca"):
        p = v.pivot(index="district", columns="year", values=k)[list(years)]
        step = (np.log(p) if k in ("internet", "estates") else p).diff(axis=1).iloc[:, 1:].abs().to_numpy()
        out[k] = float(np.nanmedian(step)) / 0.6745  # median absolute change -> standard deviation
        if out[k] < 0.02:  # a median of 0 (nothing changed for most districts) would claim no error at all
            out[k] = float(np.nanmean(step))
    return out


# ---------------------------------------------------------------- planner
BINS = 10  # the 0-100 scale of an indicator is cut into ten steps; a point on the lowest step is worth 1.45, on the top 0.55


def worth(step):
    return 1.5 - (step + 0.5) / BINS


def segments(t, posts, costs=None, weights=None, skip=()):
    """Every stretch of work with a constant return: dicts with value and points per crore, size in crore, district, lever.

    points  state-average SDG 9 points (per resident of the state) added by one crore
    value   the same, but a point low on an indicator's scale counts more than one near the top (worth())
    Road gains count rural residents only; the other two count everyone in the district."""
    c = {**COSTS, **(costs or {})}
    w = weights or {k: 1 / len(TARGETS) for k, _ in TARGETS}
    per = {k: 100 * w[tgt] / sum(i[1] == tgt for i in INDICATORS) for k, tgt, *_ in INDICATORS}
    rng = {k: hi - lo for k, (lo, hi) in posts.items()}
    tot = t["population"].sum()
    segs = []
    for i, r in enumerate(t.itertuples()):
        if i in skip:
            continue
        pos = lambda k: (getattr(r, k) - posts[k][0]) / rng[k]
        works = {  # lever: (people reached, spending limit, [(indicator, position now, change in position per crore)])
            "roads": (r.rural_population, r.unpaved_km * c["roads"], [
                ("habitations", pos("habitations"), 100 / r.habitations_total / c["km_per_habitation"] / rng["habitations"] / c["roads"]),
                ("pucca", pos("pucca"), 100 / r.rural_km / rng["pucca"] / c["roads"])]),
            "internet": (r.population, np.inf, [("internet", pos("internet"), 1000 / r.population / rng["internet"] / c["internet"])]),
            "estates": (r.population, np.inf, [("estates", pos("estates"), 1e6 / r.population / rng["estates"] / c["estates"])]),
        }
        for lever, (people, limit, effects) in works.items():
            cuts = {0.0, limit} if np.isfinite(limit) else {0.0}
            for _, p0, rate in effects:
                cuts |= {(b / BINS - p0) / rate for b in range(1, BINS + 1)}
            cuts = sorted(x for x in cuts if 0 <= x <= limit)
            for a, b in zip(cuts, cuts[1:]):
                if b - a < 1e-9:
                    continue
                value = points = 0.0
                for k, p0, rate in effects:
                    here = p0 + rate * (a + b) / 2
                    if here < 1:
                        g = per[k] * rate * people / tot
                        points += g
                        value += g * worth(max(int(here * BINS), 0) if here > 0 else 0)
                if points > 0:
                    segs.append(dict(value=value, points=points, size=b - a, i=i, lever=lever))
    return segs


def _greedy(segs, order_i, budget, caps, bonus, lag):
    """Best return first. Equal returns go to the district with the lower SDG 9 score."""
    left, room, x = budget, dict(caps), np.zeros(len(segs))
    key = lambda j: (-round((segs[j]["value"] + (bonus if segs[j]["i"] in lag else 0)) * 1e9), order_i[segs[j]["i"]], j)
    for j in sorted(range(len(segs)), key=key):
        s = segs[j]
        a = min(s["size"], left, room[s["lever"]])
        if a > 0:
            x[j] = a
            left -= a
            room[s["lever"]] -= a
    return x


def solve(segs, order_i, budget, caps, floor, lag):
    """Optimum of the linear programme. With a price ("bonus") on lagging spend the remaining limits are nested,
    so taking the best return first is optimal; the price is raised until the floor is met."""
    isl = np.array([s["i"] in lag for s in segs], bool)
    spent = lambda x: float(x[isl].sum())
    a = _greedy(segs, order_i, budget, caps, 0.0, lag)
    if not segs or spent(a) >= floor - 1e-9:
        return a
    lo, hi = 0.0, max(s["value"] for s in segs) * 2
    b = _greedy(segs, order_i, budget, caps, hi, lag)
    if spent(b) <= floor:
        return b  # even with lagging districts first, no more can be used there
    for _ in range(50):
        mid = (lo + hi) / 2
        y = _greedy(segs, order_i, budget, caps, mid, lag)
        if spent(y) >= floor:
            hi, b = mid, y
        else:
            lo, a = mid, y
    th = (floor - spent(a)) / (spent(b) - spent(a))
    return a + th * (b - a)


def lagging(sc):
    """Positions of the ten districts with the lowest SDG 9 score."""
    return set(sc["sdg9"].to_numpy().argsort(kind="stable")[:N_LAGGING].tolist())


def totals(segs, spend):
    """(value, points) of a district x lever spending table; money beyond a district's need adds nothing."""
    left, value, points = np.array(spend, float), 0.0, 0.0
    for s in segs:  # segments of one district and lever are listed in the order they are used up
        k = LEVERS.index(s["lever"])
        a = min(s["size"], left[s["i"], k])
        left[s["i"], k] -= a
        value += s["value"] * a
        points += s["points"] * a
    return value, points


def plan(t, posts, sc, budget=1000.0, floor=0.5, cap=0.4, costs=None, weights=None, skip=()):
    """Spending table in crore (districts x levers), with industrial estates as whole estates."""
    c = {**COSTS, **(costs or {})}
    lag, order_i = lagging(sc), sc["sdg9"].rank(method="first").to_numpy()
    segs = segments(t, posts, c, weights, skip)
    caps = {k: cap * budget for k in LEVERS}
    x = solve(segs, order_i, budget, caps, floor * budget, lag)
    unit, want = c["estates"], np.zeros(len(t))
    for s, v in zip(segs, x):
        if s["lever"] == "estates":
            want[s["i"]] += v / unit
    whole = np.floor(want + 1e-6)
    idle = max(budget - x.sum(), 0.0)  # money the exact plan could not use may round more estates up
    room = min(want.sum() + idle / unit, cap * budget / unit)
    for i in sorted(range(len(t)), key=lambda i: (-round(want[i] - whole[i], 6), order_i[i])):
        if want[i] - whole[i] > 1e-6 and whole.sum() + 1 <= room + 1e-6:
            whole[i] += 1
    rest = [s for s in segs if s["lever"] != "estates"]
    def others():  # roads and broadband with the money left beside the estates; second value: shortfall on the guarantee
        need = floor * budget - sum(whole[i] for i in lag) * unit
        y = solve(rest, order_i, budget - whole.sum() * unit, caps, need, lag)
        return y, need - sum(v for s, v in zip(rest, y) if s["i"] in lag)
    y, short = others()
    before = whole.sum()
    for i in sorted((i for i in lag if want[i] - whole[i] > 1e-6), key=lambda i: order_i[i]):
        if short > 1e-6 and (whole.sum() + 1) * unit <= min(cap, 1) * budget + 1e-6:  # rounding must not eat the guarantee
            whole[i] += 1
            y, short = others()
    def last(i):  # value of a district's last estate
        left, v = np.array([whole[i] - 1, 1.0]) * unit, 0.0
        for s in segs:
            if s["i"] == i and s["lever"] == "estates":
                skipped = min(s["size"], left[0])
                a = min(s["size"] - skipped, left[1])
                left -= [skipped, a]
                v += a * s["value"]
        return v
    worth_of = lambda y: sum(s["value"] * v for s, v in zip(rest, y))
    while whole.sum() > before:  # estates added above took money from roads and broadband: give back any worth less than that
        built = [i for i in range(len(t)) if i not in lag and whole[i] > 0]
        if not built:
            break
        i = min(built, key=lambda i: (round(last(i) * 1e9), -order_i[i]))
        loss = last(i)
        whole[i] -= 1
        z, _ = others()
        if worth_of(z) - worth_of(y) <= loss + 1e-9:
            whole[i] += 1
            break
        y = z
    spend = np.zeros((len(t), 3))
    spend[:, 2] = whole * unit
    for s, v in zip(rest, y):
        spend[s["i"], LEVERS.index(s["lever"])] += v
    return spend


def equal_split(t, budget, skip=()):
    """The comparison: the same amount for every district, a third to each kind of work."""
    s = np.full((len(t), 3), budget / (len(t) - len(skip)) / 3)
    s[list(skip)] = 0
    return s


def after(t, spend, costs=None):
    """The indicators once the plan is built."""
    c, o = {**COSTS, **(costs or {})}, t.copy()
    km = spend[:, 0] / c["roads"]
    o["habitations"] = (t["habitations"] + km / c["km_per_habitation"] / t["habitations_total"] * 100).clip(upper=100)
    o["pucca"] = t["pucca"] + km / t["rural_km"] * 100
    o["internet"] = t["internet"] + spend[:, 1] / c["internet"] / t["population"] * 1000
    o["estates"] = t["estates"] + spend[:, 2] / c["estates"] / t["population"] * 1e6
    return o
