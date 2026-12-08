import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import load_year, ORDER
YEARS = ["2018-19","2019-20","2021-22","2022-23","2023-24","2024-25"]
def page_text(y, p):
    if y == "2018-19":
        return open('txt/KAG_PDF_Merge_ENG.txt', errors='ignore').read().split('\f')[p-1]
    if y == "2019-20":
        return None
    return open(f'full/{y}/{p}.txt', errors='ignore').read()
out = {}
for y in YEARS:
    tabs = load_year(y)
    target = int(y[:4]) + 1          # population projected for the calendar year the report year ends in
    best = None
    for p, t in tabs.items():
        txt = page_text(y, p) if y != "2019-20" else t["title"]
        if not txt or not re.search(r"Projected Population", txt, re.I): continue
        if re.search(r"Age|Child|15-59|0-6", txt[:600], re.I): continue
        hdr = None
        for ln in (txt.splitlines() if y != "2019-20" else [txt]):
            ys = re.findall(r"\b(20[0-3]\d)\b", ln)
            if len(ys) >= 3 and len(ys) == len(set(ys)):
                hdr = [int(v) for v in ys]; break
        if not hdr: continue
        n = len(t["codes"])
        hdr = hdr[-n:] if len(hdr) >= n else None
        if not hdr or target not in hdr: continue
        pos = hdr.index(target)
        vals = {d: v[pos] for d, v in t["rows"].items() if v[pos]}
        if best is None or len(vals) > len(best[1]): best = (p, vals, hdr)
    if best:
        p, vals, hdr = best
        out[y] = {"page": p, "year": target, "vals": vals}
        print(y, "page", p, "years", hdr, "districts", len(vals), "sum", round(sum(vals.values())/1e6, 2), "M")
    else:
        print(y, "NOT FOUND")
json.dump(out, open('out/projpop.json', 'w'))
