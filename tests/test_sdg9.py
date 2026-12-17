"""SDG 9 score and planner: inputs against the yearbook, the plan against an exact solver, Python against the browser."""
import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import Bounds, LinearConstraint, milp

import sdg9 as S
from conftest import ROOT

T = S.district_table()
POSTS, SC = S.goalposts(T), S.scores(T)
LAG = S.lagging(SC)
BU = [int(T.index[T["district"] == "Bengaluru Urban"][0])]
CASES = [dict(budget=b, floor=f, cap=c) for b, f, c in
         [(300, .5, .4), (1000, .5, .4), (1000, .9, .4), (2000, .8, .6), (5000, .7, .4), (5000, 1, .5), (9000, .6, 1), (20000, .5, .4)]]


def exact(segs, budget, floor, cap):
    """Best possible value with whole estates, from scipy's integer solver (last estate may overshoot the need)."""
    ns, nd = len(segs), len(T)
    c = np.concatenate([[-s["value"] for s in segs], np.zeros(nd), np.zeros(1)])  # x per segment, estates per district, shortfall
    c[-1] = 1e3  # the guarantee comes first; only an impossible part of it is given up
    isest = np.array([s["lever"] == "estates" for s in segs])
    lag = np.array([s["i"] in LAG for s in segs])
    unit, A, lo, hi = S.COSTS["estates"], [], [], []
    def row(v, a, b): A.append(v); lo.append(a); hi.append(b)
    for d in range(nd):  # value counts only up to the estates actually built
        v = np.zeros(ns + nd + 1); v[:ns] = isest * [s["i"] == d for s in segs]; v[ns + d] = -unit; row(v, -np.inf, 0)
    money = np.concatenate([~isest * 1.0, np.full(nd, unit), [0]]); row(money, -np.inf, budget)
    for k in S.LEVERS:
        v = np.zeros(ns + nd + 1)
        if k == "estates": v[ns:ns + nd] = unit
        else: v[:ns] = [s["lever"] == k for s in segs]
        row(v, -np.inf, cap * budget)
    v = np.zeros(ns + nd + 1); v[:ns] = lag & ~isest; v[[ns + i for i in LAG]] = unit; v[-1] = 1; row(v, floor * budget, np.inf)
    need = [np.ceil(sum(s["size"] for s in segs if s["lever"] == "estates" and s["i"] == d) / unit) for d in range(nd)]
    ub = np.concatenate([[s["size"] for s in segs], need, [np.inf]])
    integer = np.concatenate([np.zeros(ns), np.ones(nd), [0]])
    r = milp(c, constraints=LinearConstraint(np.array(A), lo, hi), bounds=Bounds(0, ub), integrality=integer, options={"mip_rel_gap": 1e-4, "time_limit": 60})
    assert r.x is not None
    return float(-c[:ns] @ r.x[:ns]), float(r.x[-1])


def test_extra_yearbook_columns_match_printed_totals():
    e = pd.read_csv(ROOT / "data" / "sdg9_extra_2024_25.csv")
    assert len(e) == 31
    assert e["mudra_loans_rs_crore"].sum() == 33339
    assert e["pmgsy_habitations_connected"].sum() == 25968 and e["pmgsy_road_completed_km"].sum() == 19109
    assert e["rural_population_2011"].sum() == 37029301


def test_scores():
    assert SC["sdg9"].between(0, 100).all() and sorted(SC["rank"]) == list(range(1, 32))
    assert SC.loc[SC["rank"] == 1, "district"].item() == "Bengaluru Urban"
    assert {"Yadgir", "Kalaburagi", "Raichur"} <= set(T["district"][list(LAG)])


@pytest.mark.parametrize("o", CASES)
def test_plan_respects_limits_and_is_near_the_exact_optimum(o):
    segs = S.segments(T, POSTS, skip=BU)
    p = S.plan(T, POSTS, SC, **o, skip=BU)
    best, short = exact(segs, **o)
    assert (p >= 0).all() and p.sum() <= o["budget"] + 1e-6 and (p.sum(0) <= o["cap"] * o["budget"] + 1e-6).all()
    assert p[BU].sum() == 0 and np.allclose(p[:, 2] % S.COSTS["estates"], 0)
    assert p[list(LAG)].sum() >= o["floor"] * o["budget"] - short - 2 * S.COSTS["estates"]  # whole estates: at most two off
    value = S.totals(segs, p)[0]
    print(o, "value", round(value / best, 4), "of the best; guarantee short by", round(o["floor"] * o["budget"] - p[list(LAG)].sum(), 1), "unavoidable", round(short, 1))
    assert value >= 0.99 * best
    if o["floor"] < 1:
        assert value > S.totals(segs, S.equal_split(T, o["budget"], BU))[0]


def test_reported_points_equal_the_change_in_scores():
    """Broadband and estates only: their gain in the plan must equal the population-weighted change in the scores."""
    spend = np.zeros((31, 3)); spend[29, 1], spend[6, 1], spend[3, 2] = 20, 10, 30
    pts = S.totals(S.segments(T, POSTS), spend)[1]
    change = S.scores(S.after(T, spend), POSTS)["sdg9"] - SC["sdg9"]
    assert pts == pytest.approx((change * T["population"]).sum() / T["population"].sum(), rel=1e-6)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_browser_planner_gives_the_same_plan():
    js = """const P=require(process.argv[1]+'/planner.js'),D=JSON.parse(require('fs').readFileSync(process.argv[1]+'/sdg9.json','utf8'));
    console.log(JSON.stringify(JSON.parse(process.argv[2]).map(o=>{o={...o,costs:D.costs,skip:D.skip};const s=P.plan(D,o);return [s,P.points(D,o,s)]})))"""
    out = subprocess.run(["node", "-e", js, str(ROOT / "dashboard"), json.dumps(CASES)], capture_output=True, text=True, check=True).stdout
    for o, (s, pts) in zip(CASES, json.loads(out)):
        p = S.plan(T, POSTS, SC, **o, skip=BU)
        assert np.abs(np.array(s) - p).max() < 0.01, o
        assert pts == pytest.approx(S.totals(S.segments(T, POSTS, skip=BU), p)[1], rel=1e-6)


def test_evidence_rows_cover_every_district():
    ev = json.loads((ROOT / "dashboard" / "evidence" / "rows.json").read_text(encoding="utf-8"))
    for i in S.INDICATORS:
        for pg in i[4]:
            assert (ROOT / "dashboard" / "evidence" / f"p{pg}.jpg").exists()
            assert set(ev[str(pg)]["rows"]) == set(T["district"])
