import json, re, os, sys, csv, math
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import SPEC
from mapping import final_map, EXTRA
from build import load_year, titles_for, ORDER, YEARS

OUT = "./out"
os.makedirs(OUT, exist_ok=True)

ALL = [(p, i, rx) for p, i, rx, _ in SPEC] + [(p, i, rx) for p, i, rx, _ in EXTRA]
MAP = final_map(SPEC)
CENSUS = {i for _, i, _ in ALL if i.endswith("_2011")} | {"geographical_area_ha"}

data = {y: titles_for(y, load_year(y)) for y in YEARS if os.path.exists(f"./parsed/{y}.json")}
# code index
idx = {}
for y, tabs in data.items():
    ix = defaultdict(list)
    for p, t in tabs.items():
        for pos, c in enumerate(t["codes"]):
            ix[c].append((p, pos))
    idx[y] = ix

def get(y, code, rx):
    """values dict for one code; prefer page whose title matches rx."""
    cands = idx[y].get(code, [])
    if not cands: return None, None, None
    good = [c for c in cands if re.search(rx, data[y][c[0]]["title"], re.I)]
    p, pos = (good or cands)[0]
    t = data[y][p]
    vals = {d: v[pos] for d, v in t["rows"].items() if v[pos] is not None}
    tot = t["total"][pos] if t.get("total") and pos < len(t["total"]) else None
    return vals, tot, (p, bool(good))

values = defaultdict(dict)   # (iid) -> {(year, district): val}
cellflags = []
totals = {}
RATE = ("pct", "ratio", "rate", "per_capita", "rainfall", "lpcd")
def expected(y):
    return ORDER if y not in ("2018-19", "2019-20") else ORDER[:30]

def repair(iid, y, v, tot):
    """fix dropped decimal points / fill one missing district, using the printed state total."""
    if tot is None or any(k in iid for k in RATE) or tot <= 0:
        return v
    v = dict(v)
    s = sum(v.values())
    if abs(s - tot) > 0.001 * tot:
        for d in sorted(v, key=lambda d: -v[d]):
            for k in (10, 100, 1000):
                alt = s - v[d] + v[d] / k
                if abs(alt - tot) <= 0.0005 * tot + 1:
                    cellflags.append([iid, y, d, v[d], v[d] / k, f"decimal point restored (/{k}) to match state total"])
                    v[d] = v[d] / k; s = alt
                    break
            if abs(s - tot) <= 0.0005 * tot + 1:
                break
    miss = [d for d in expected(y) if d not in v]
    if len(miss) == 1 and abs(s - tot) > 0.0005 * tot:
        fill = tot - s
        if fill >= 0 and (not v or fill <= 3 * max(v.values())):
            v[miss[0]] = round(fill, 2)
            cellflags.append([iid, y, miss[0], "", v[miss[0]], "missing in OCR; filled as state total minus other districts"])
    return v
report = []
for param, iid, rx in ALL:
    m = MAP[iid]
    for y in data:
        codes = m[y] if y in ("2018-19", "2019-20", "2021-22") else m["2021+"]
        if not codes:
            report.append([param, iid, y, "", "", "", "", "not in this edition / not mapped"]); continue
        codes = codes if isinstance(codes, list) else [codes]
        agg = None; tot = 0.0; tot_ok = True; pages = []; title_ok = True
        for c in codes:
            v, t, info = get(y, c, rx)
            if v is None:
                agg = None; break
            v = repair(iid, y, v, t)
            pages.append(f"p{info[0]}"); title_ok &= info[1]
            if t is None: tot_ok = False
            else: tot += t
            if agg is None: agg = dict(v)
            else:
                agg = {d: agg[d] + v[d] for d in agg if d in v}
        if agg is None:
            report.append([param, iid, y, "+".join(codes), "", "", "", "table not found/parsed"]); continue
        if iid == "mgnrega_persondays_lakh" and sum(agg.values()) > 1e6:
            agg = {d: v / 1e5 for d, v in agg.items()}; tot = tot / 1e5
        s = sum(agg.values())
        diff = ""
        if tot_ok and tot:
            diff = round(100 * (s - tot) / tot, 2)
        for d, v in agg.items():
            values[iid][(y, d)] = v
        if tot_ok and tot:
            totals[(iid, y)] = tot
        note = "" if title_ok else "title mismatch - check"
        report.append([param, iid, y, "+".join(codes), "/".join(pages), len(agg), diff, note])

# 2018-19 oilseeds: some printed district totals repeat another district's figure; use the sum of the crop columns instead
t115 = data["2018-19"].get(115)
if t115:
    for d, row in t115["rows"].items():
        comps = row[:8]
        if all(c is not None for c in comps) and row[8] is not None:
            s8 = sum(comps)
            if abs(s8 - row[8]) > 0.01 * max(row[8], 1):
                cellflags.append(["oilseeds_production_t", "2018-19", d, row[8], s8, "printed total inconsistent with its crop columns in the source; replaced by their sum"])
                values["oilseeds_production_t"][("2018-19", d)] = s8

# Cross-year repair of misread cells (count columns with a printed state total)
import statistics
for (iid, y), T in totals.items():
    if any(k in iid for k in RATE) or iid in CENSUS or not T: continue
    for _round in range(3):
        vals = {d: v for (yy, d), v in values[iid].items() if yy == y and v is not None}
        s = sum(vals.values())
        if abs(s - T) <= 0.005 * T: break
        best = None
        for d, v in vals.items():
            hist = [vv for (yy, dd), vv in values[iid].items() if dd == d and yy != y and vv is not None]
            if len(hist) < 2: continue
            med = statistics.median(hist)
            # option A: remainder (one bad cell); option B: consensus of other years
            for cand, how in ((T - (s - v), "state total minus other districts"), (med, "median of this district's other years")):
                if cand < 0: continue
                newdiff = abs(s - v + cand - T)
                far = abs(v - med) > max(2, 0.5 * max(med, 1)) and (med == 0 or v == 0 or abs(math.log(max(v, 1e-9) / max(med, 1e-9))) > math.log(2))
                close = abs(cand - med) <= max(1, 0.5 * max(med, 1))
                if far and close and newdiff < abs(s - T) * 0.5:
                    if best is None or newdiff < best[0]:
                        best = (newdiff, d, v, cand, how)
        if not best: break
        _, d, v, cand, how = best
        values[iid][(y, d)] = round(cand, 2)
        cellflags.append([iid, y, d, v, round(cand, 2), f"OCR misread (far from this district's other years); replaced by {how}"])
# last resort: where a column still misses its state total by >2%, blank cells that are >3x off the district's other years
for (iid, y), T in totals.items():
    if iid in CENSUS or not T: continue
    vals = {d: v for (yy, d), v in values[iid].items() if yy == y and v is not None}
    s = sum(vals.values())
    if any(k in iid for k in RATE) or abs(s - T) <= 0.02 * T: continue
    for d, v in vals.items():
        hist = [vv for (yy, dd), vv in values[iid].items() if dd == d and yy != y and vv is not None and vv > 0]
        if len(hist) < 2 or v <= 0: continue
        med = statistics.median(hist)
        FLOW = ("production", "crushed", "insemination", "milk", "egg", "fish", "immunisation", "sterilisation", "iud", "tb_", "mgnrega", "consumption", "gddp", "nddp", "credit")
        lim = 10 if any(k in iid for k in FLOW) else 3
        if med >= 5 and (v / med > lim or v / med < 1 / lim):
            cellflags.append([iid, y, d, v, "", "OCR value inconsistent with state total and with this district's other years; set blank"])
            del values[iid][(y, d)]

# impossible percentages
for iid in values:
    if iid.startswith("pct_") or iid.startswith("literacy_rate"):
        for k, v in list(values[iid].items()):
            if v is not None and (v < 0 or v > 100):
                cellflags.append([iid, k[0], k[1], v, "", "impossible percentage from OCR; set blank"])
                del values[iid][k]

# Rate columns have no state total to check against: blank values >3x off the district's other years
for iid in list(values):
    if not any(k in iid for k in RATE) or iid in CENSUS or "rainfall" in iid: continue
    for (y, d), v in list(values[iid].items()):
        hist = [vv for (yy, dd), vv in values[iid].items() if dd == d and yy != y and vv]
        if len(hist) < 3 or not v: 
            if v == 0 and hist and statistics.median(hist) > 0 and "pct" not in iid:
                cellflags.append([iid, y, d, v, "", "rate column outlier vs district's other years; set blank"]); del values[iid][(y, d)]
            continue
        med = statistics.median(hist)
        if med > 0 and (v / med > 3 or v / med < 1 / 3):
            cellflags.append([iid, y, d, v, "", "rate column outlier vs district's other years; set blank"])
            del values[iid][(y, d)]
# Per-capita income: rebuild blanks from NDDP / implied population (population from the district's other years)
for kind, nd in (("current", "nddp_current_rs_lakh"), ("constant", "nddp_constant_2011_12_rs_lakh")):
    pc = f"per_capita_income_{kind}_rs"
    for d in ORDER:
        pops = [values[nd][(y, d)] * 1e5 / values[pc][(y, d)] for y in data
                if (y, d) in values[pc] and (y, d) in values[nd] and values[pc][(y, d)]]
        if len(pops) < 2: continue
        pop = statistics.median(pops)
        for y in data:
            if d not in expected(y): continue
            if (y, d) not in values[pc] and (y, d) in values[nd]:
                values[pc][(y, d)] = round(values[nd][(y, d)] * 1e5 / pop)
                cellflags.append([pc, y, d, "", values[pc][(y, d)], "rebuilt as NDDP / district population implied by its other years"])

# Census-2011 items: identical every year -> use the value most years agree on (fixes stray OCR digits)
ERA = lambda y: "pre" if y in ("2018-19", "2019-20") else "post"
for iid in CENSUS:
    by_d = defaultdict(list)
    for (y, d), v in values[iid].items():
        by_d[(ERA(y), d)].append(v)
    for (era, d), vs in by_d.items():
        mode, cnt = Counter(vs).most_common(1)[0]
        for y in data:
            if ERA(y) != era or d not in expected(y): continue
            values[iid][(y, d)] = mode
    # a district seen only in one era (e.g. unchanged districts) can borrow from the other era
    for y in data:
        for d in expected(y):
            if (y, d) not in values[iid] and d not in ("Ballari", "Vijayanagara"):
                other = [v for (era, dd), vs in by_d.items() if dd == d for v in vs]
                if other:
                    values[iid][(y, d)] = Counter(other).most_common(1)[0][0]

# final_check: post-repair comparison with printed state totals
post = []
for (iid, y), T in totals.items():
    vals = [v for (yy, d), v in values[iid].items() if yy == y and v is not None]
    n = len(vals); s = sum(vals)
    post.append([iid, y, n, round(s, 2), T, round(100 * (s - T) / T, 2) if T else ""])
with open(f"{OUT}/post_check.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["indicator", "year", "districts", "sum_districts", "state_total", "pct_diff"]); w.writerows(post)
json.dump({k: {f"{a}|{b}": v for (a, b), v in d.items()} for k, d in values.items()}, open(f"{OUT}/values.json", "w"))
with open(f"{OUT}/validation_report.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["parameter", "indicator", "year", "source_column_code", "source_pdf_page", "districts_found", "pct_diff_sum_vs_state_total", "note"])
    w.writerows(report)
with open(f"{OUT}/cell_corrections.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["indicator", "year", "district", "ocr_value", "used_value", "reason"]); w.writerows(cellflags)
print("done", len(report), "cell fixes", len(cellflags))
