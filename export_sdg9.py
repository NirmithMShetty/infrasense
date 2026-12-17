"""SDG 9 scores, the default plan and everything dashboard/planner.html needs (dashboard/sdg9.json)."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
import sdg9 as S  # noqa: E402

t = S.district_table()
posts, sc = S.goalposts(t), S.scores(t)
skip = [int(t.index[t["district"] == "Bengaluru Urban"][0])]
spend = S.plan(t, posts, sc, **S.DEFAULTS, skip=skip)

sc.sort_values("rank").round(2).to_csv(ROOT / "outputs" / "sdg9_scores.csv", index=False)
pd.DataFrame(spend, columns=[f"{k}_rs_crore" for k in S.LEVERS]).assign(district=t["district"]).set_index("district") \
    .round(2).query("roads_rs_crore + internet_rs_crore + estates_rs_crore > 0").to_csv(ROOT / "outputs" / "sdg9_default_plan.csv")

ev = json.loads((ROOT / "dashboard" / "evidence" / "rows.json").read_text(encoding="utf-8"))
n = S.noise()
quantities = ["population", "rural_population", "habitations_total", "rural_km", "unpaved_km"]
rows = []
for i, r in t.iterrows():
    printed = {}
    if "internet" in r["flags"]:
        printed["internet"] = float(r["internet_printed"] / r["population"] * 1000)
    if "estates" in r["flags"]:
        printed["estates"] = float(r["estates_printed"] / r["population"] * 1e6)
    rows.append({"d": r["district"], **{q: round(float(r[q]), 3) for q in quantities}, "x": {k: float(r[k]) for k in S.IDS},
                 "sdg9": float(sc["sdg9"][i]), "rank": int(sc["rank"][i]), "flags": r["flags"], "printed": printed})
data = {
    "year": S.YEAR, "n_lagging": S.N_LAGGING, "levers": S.LEVERS, "costs": S.COSTS, "defaults": S.DEFAULTS, "skip": skip,
    "targets": [{"id": a, "label": b} for a, b in S.TARGETS],
    "indicators": [{"id": a, "target": b, "label": c, "unit": u, "pages": p, "codes": k, "lo": posts[a][0], "hi": posts[a][1]}
                   for a, b, c, u, p, k in S.INDICATORS],
    "noise": {**n, "cost": 0.25, "km_per_habitation": 0.4},
    "districts": rows, "evidence": ev,
    "map": json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))["map"],
}
out = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
(ROOT / "dashboard" / "sdg9.json").write_text(out, encoding="utf-8")
print("sdg9.json", len(out) // 1024, "KB; spend", spend.sum(0).round(1), "noise", {k: round(v, 3) for k, v in n.items()})
