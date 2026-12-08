import json, re, math, os, sys
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import SPEC

YEARS = ["2018-19", "2019-20", "2021-22", "2022-23", "2023-24", "2024-25"]
ORDER = ["Belagavi","Bagalkote","Vijayapura","Kalaburagi","Bidar","Raichur","Koppal","Gadag","Dharwad",
         "Uttara Kannada","Haveri","Ballari","Chitradurga","Davanagere","Shivamogga","Udupi","Chikkamagaluru",
         "Tumakuru","Kolar","Bengaluru Urban","Bengaluru Rural","Mandya","Hassan","Dakshina Kannada","Kodagu",
         "Mysuru","Chamarajanagar","Chikkaballapura","Ramanagara","Yadgir","Vijayanagara"]

def _norm(r):
    rows = {}
    n = len(r["codes"])
    for k, v in r["rows"].items():
        if k.startswith("#"):
            i = int(k[1:]) - 1
            if i >= len(ORDER) or len(r["rows"].get(ORDER[i], [])) == n: continue
            k = ORDER[i]
        if len(v) != n:
            continue
        rows[k] = [x if isinstance(x, (int, float)) else None for x in v]
    tot = r.get("total")
    if tot and len(tot) == n:
        tot = [x if isinstance(x, (int, float)) else None for x in tot]
    else:
        tot = None
    return {"codes": r["codes"], "rows": rows, "total": tot, "title": r.get("title", "")}

def _merge(a, b):
    """merge two OCR passes of the same page column by column, using the state total to arbitrate."""
    if a is None: return b
    if b is None or len(b["codes"]) != len(a["codes"]): return a
    n = len(a["codes"])
    tot = [None] * n
    for i in range(n):
        ta = a["total"][i] if a["total"] else None
        tb = b["total"][i] if b["total"] else None
        tot[i] = ta if ta is not None and (tb is None or ta == tb) else (tb if ta is None else ta)
    dists = set(a["rows"]) | set(b["rows"])
    rows = {d: [None] * n for d in dists}
    for i in range(n):
        col = {}
        for d in dists:
            va = a["rows"].get(d, [None] * n)[i]; vb = b["rows"].get(d, [None] * n)[i]
            col[d] = [va, vb]
        cur = {d: (v[0] if v[0] is not None else v[1]) for d, v in col.items()}
        T = tot[i]
        if T is not None:
            for d, (va, vb) in col.items():
                if va is not None and vb is not None and va != vb:
                    s = sum(x for x in cur.values() if x is not None)
                    alt = s - cur[d] + (vb if cur[d] == va else va)
                    if abs(alt - T) < abs(s - T):
                        cur[d] = vb if cur[d] == va else va
        for d in dists:
            rows[d][i] = cur[d]
    rows = {d: v for d, v in rows.items() if any(x is not None for x in v)}
    return {"codes": a["codes"], "rows": rows, "total": tot, "title": a["title"] or b["title"]}

def load_year(y):
    d = json.load(open(f"./parsed/{y}.json"))
    tabs = {r["page"]: _norm(r) for r in d["tables"]}
    for extra in ("parsed2", "parsed3"):
        p2 = f"./{extra}/{y}.json"
        if os.path.exists(p2):
            for r in json.load(open(p2))["tables"]:
                tabs[r["page"]] = _merge(tabs.get(r["page"]), _norm(r))
    return tabs

def titles_for(y, tabs):
    if y == "2018-19":
        pages = open("./txt/KAG_PDF_Merge_ENG.txt", errors="ignore").read().split("\f")
        for p, t in tabs.items():
            eng = [l.strip() for l in pages[p-1].splitlines()[:14] if re.search(r"[A-Za-z]{4,}", l)]
            t["title"] = " ".join(eng)
    elif not tabs or not any(t["title"] for t in tabs.values()):
        tsv = f"./txt/t/{y}.tsv"
        T = {}
        for line in open(tsv):
            if "\t" in line:
                p, s = line.split("\t", 1)
                T[int(p)] = s
        for p, t in tabs.items():
            fp = f"./full/{y}/{p}.txt"
            head = ""
            if os.path.exists(fp):
                head = " ".join(open(fp, errors="ignore").read().splitlines()[:12])
            t["title"] = T.get(p, "") + " " + head
    return tabs

def vec(tab, pos):
    return {d: v[pos] for d, v in tab["rows"].items() if pos < len(v) and v[pos] is not None}

def score(c, ref):
    common = [d for d in c if d in ref and d != "Vijayanagara"]
    if len(common) < 18: return None
    a = np.array([c[d] for d in common]); b = np.array([ref[d] for d in common])
    if np.all(a == a[0]) or np.all(b == b[0]):
        corr = 1.0 if np.allclose(a, b) else 0.0
    else:
        corr = spearmanr(a, b).correlation
        if corr is None or math.isnan(corr): corr = 0.0
    sa, sb = np.sum(np.abs(a)), np.sum(np.abs(b))
    if sa == 0 or sb == 0: ratio = 1e9
    else: ratio = sa / sb
    return corr, ratio

def main():
    data = {}
    for y in YEARS:
        if os.path.exists(f"./parsed/{y}.json"):
            data[y] = titles_for(y, load_year(y))
    out = {iid: (param, {}) for param, iid, rx, ref in SPEC}
    prev = {}; prevpos = {}
    for param, iid, rx, (ry, rp, rpos) in SPEC:
        v = vec(data[ry][rp], rpos)
        out[iid][1][ry] = {"page": rp, "code": data[ry][rp]["codes"][rpos], "vals": v, "corr": 1.0, "ratio": 1.0, "pos": rpos}
        prev[iid] = v; prevpos[iid] = rpos
    for y in YEARS:
        if y not in data or y == "2018-19": continue
        allc = []
        for param, iid, rx, ref in SPEC:
            rgx = re.compile(rx, re.I)
            for p, t in data[y].items():
                if not rgx.search(t["title"]): continue
                for pos in range(len(t["codes"])):
                    s_ = score(vec(t, pos), prev[iid])
                    if not s_: continue
                    corr, ratio = s_
                    if corr < 0.6 or not (0.05 < ratio < 20): continue
                    sc = corr - 0.35 * abs(math.log(ratio)) + (0.02 if pos == prevpos[iid] else 0)
                    allc.append((sc, corr, ratio, iid, p, pos))
        allc.sort(reverse=True)
        used = set(); done = set()
        for sc, corr, ratio, iid, p, pos in allc:
            if iid in done or (p, pos) in used: continue
            done.add(iid); used.add((p, pos))
            v = vec(data[y][p], pos)
            out[iid][1][y] = {"page": p, "code": data[y][p]["codes"][pos], "vals": v, "corr": round(corr, 3), "ratio": round(ratio, 3), "pos": pos}
            prev[iid] = v; prevpos[iid] = pos
        for param, iid, rx, ref in SPEC:
            if iid not in done: out[iid][1][y] = {"page": None}
    json.dump(out, open("./resolved.json", "w"))
    for iid, (param, res) in out.items():
        line = [iid[:38].ljust(38)]
        for y in YEARS:
            r = res.get(y)
            if not r: line.append("    --    "); continue
            if r.get("page"):
                flag = "" if r["corr"] >= 0.9 and 0.67 < r["ratio"] < 1.5 else "?"
                line.append(f"p{r['page']}:{r['code']}{flag}".ljust(14))
            else:
                line.append("MISSING".ljust(14))
        print(" ".join(line))

if __name__ == "__main__":
    main()
