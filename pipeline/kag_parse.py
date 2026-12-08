"""Parse Karnataka-at-a-Glance district tables into (year, code, district) -> value.

A table page has a column-code row like "1 2 1120 1121 1122" and then one row per
district ("1 <kannada> Belagavi 707 95 7952 ...") plus a state Total row.
"""
import re, json, sys, os

DIST = [
 ("Belagavi", r"belag|belgaum"), ("Bagalkote", r"bagal"), ("Vijayapura", r"vijayap|bijapur"),
 ("Kalaburagi", r"kal[ab]u?r|kalabur|gulbarga"), ("Bidar", r"\bbidar"), ("Raichur", r"raich"),
 ("Koppal", r"koppa"), ("Gadag", r"\bgadag"), ("Dharwad", r"dharwa"), ("Uttara Kannada", r"uttara"),
 ("Haveri", r"haveri"), ("Ballari", r"ball[ae]ri|bellary"), ("Chitradurga", r"chitrad"),
 ("Davanagere", r"dava?nag|davang"), ("Shivamogga", r"shivam|shimoga"), ("Udupi", r"udupi"),
 ("Chikkamagaluru", r"chikkama|chikmag"), ("Tumakuru", r"tumak|tumkur"), ("Kolar", r"\bkolar"),
 ("Bengaluru Urban", r"bengaluru ?\(? ?u|bangalore ?\(?u|bengaluru urban"),
 ("Bengaluru Rural", r"bengaluru ?\(? ?r|bangalore ?\(?r|bengaluru rural"),
 ("Mandya", r"mandya"), ("Hassan", r"hassan"), ("Dakshina Kannada", r"dakshin"),
 ("Kodagu", r"kodagu"), ("Mysuru", r"mysur|mysore"), ("Chamarajanagar", r"chamaraj"),
 ("Chikkaballapura", r"chikkaball|chikballa"), ("Ramanagara", r"ramanag"), ("Yadgir", r"yadg"),
 ("Vijayanagara", r"vijayanag"),
]
DRE = [(n, re.compile(p, re.I)) for n, p in DIST]
NUM = re.compile(r"^\(?-?[\d,]*\d(\.\d+)?\)?%?$")

def tok_val(t):
    t = t.strip(".,|;:'\"`")
    if t in ("-", "—", "–", "_", "--", "NA", "N.A", "Nil", "nil", "NIL"):
        return 0.0 if t in ("-", "—", "–", "_", "--", "Nil", "nil", "NIL") else None
    t2 = t.replace(",", "").strip("()%")
    try:
        return float(t2)
    except ValueError:
        return "BAD"

def match_district(line):
    best = None
    for n, r in DRE:
        m = r.search(line)
        if m and (best is None or m.start() < best[1].start()):
            # Vijayanagara vs Vijayapura are distinct patterns already
            best = (n, m)
    return best

def code_row(line):
    toks = [t.strip(".,|") for t in line.split()]
    if len(toks) < 3 or toks[0] not in ("1", "l", "I"):
        return None
    if toks[1] != "2":
        if len(toks[1]) > 3 or re.fullmatch(r"\d{2,4}", toks[1]) or len(toks) < 4:
            return None
    rest = toks[2:]
    clean = [t for t in rest if re.fullmatch(r"\d{1,4}[a-zA-Z]?", t)]
    if not clean:
        return None
    # allow a minority of garbled codes (e.g. T1105, N06) when at least the first is clean
    if not re.fullmatch(r"\d{1,4}[a-zA-Z]?", rest[0]):
        return None
    if len(clean) < max(1, int(0.34 * len(rest) + 0.5)):
        return None
    for t in rest:
        if not re.fullmatch(r"[A-Za-z\u2122]{0,2}\d{1,4}[a-zA-Z]?", t):
            return None
    nums = [int(re.match(r"\d+", rest[0]).group())]
    if len(rest) == 1 and nums[0] < 3:
        return None
    return rest

def fix_codes(codes):
    """OCR may garble codes (1120 121 / T1105 N06) -> rebuild consecutive run from the first code."""
    out = []
    base = int(re.match(r"\d+", codes[0]).group())
    n = base
    for i, c in enumerate(codes):
        m = re.search(r"\d+([a-z]?)$", c)
        suf = m.group(1) if m and re.fullmatch(r"\d{1,4}[a-z]", c) else ""
        if i > 0 and not suf:
            n += 1
        out.append(str(n) + suf)
    return out

def parse_page(text, prev_last=None):
    lines = text.splitlines()
    codes = None
    rows = {}
    total = None
    for ln in lines:
        c = code_row(ln.strip())
        if c:
            codes = fix_codes(c)
            continue
        if codes is None:
            mf = re.match(r"^\s*1\s+2\s+(.+)$", ln)
            if mf and not match_district(ln):
                toks = [t for t in mf.group(1).split() if not re.fullmatch(r"[^\w]+", t)]
                if 2 <= len(toks) <= 14:
                    base = None
                    for k, t in enumerate(toks):
                        mm = re.fullmatch(r"\D{0,2}(\d{2,4})[,.]?", t)
                        if mm:
                            base = int(mm.group(1)) - k; break
                    if base is None and prev_last:
                        base = prev_last + 1
                    if base is not None and base > 2:
                        codes = [str(base + i) for i in range(len(toks))]
                        continue
        if codes is None:
            continue
        low = ln.lower()
        is_total = bool(re.search(r"\btotal\b|karnataka|state", low)) and not match_district(ln)
        if is_total:
            seg = ln[re.search(r"total|karnataka|state", low).end():]
        else:
            md = match_district(ln)
            if md:
                name, m = md
                seg = ln[m.end():]
                # skip rest of district name words (e.g. "Kannada", "(Urban)")
                seg = re.sub(r"^[A-Za-z()\s.]*", " ", seg)
            else:
                ms = re.match(r"^\s*(\d{1,2})[.)]?\s+(\S.*)$", ln)
                if not ms or not (1 <= int(ms.group(1)) <= 31):
                    continue
                vals0 = [tok_val(t) for t in ms.group(2).split()]
                if not vals0:
                    continue
                if len(vals0) > len(codes) and "BAD" not in vals0[-len(codes):]:
                    vals0 = vals0[-len(codes):]
                    name = "#%d" % int(ms.group(1))
                    if name not in rows:
                        rows[name] = vals0
                    continue
                if vals0[0] != "BAD":
                    # wrapped district name: line is just serial + numbers
                    if len(vals0) != len(codes) or "BAD" in vals0:
                        continue
                    name = "#%d" % int(ms.group(1))
                    if name in rows:
                        continue
                    rows[name] = vals0
                    continue
                while vals0 and vals0[0] == "BAD":
                    vals0.pop(0)
                if len(vals0) != len(codes):
                    continue
                name = "#%d" % int(ms.group(1))
                seg = " ".join(ms.group(2).split()[len(ms.group(2).split()) - len(vals0):])
        seg = re.sub(r"(\d{3,})-(\d{3,})", r"\1 \2", seg)
        seg = re.sub(r"(?<![\d,])(\d{1,3}),(\d{2})(?![\d,])", r"\1.\2", seg)
        seg = re.sub(r"(?<=\S)[§«»=:|“”‘’]+(?=\d)|(?<=\d)[§«»=:|“”‘’]+(?=\S)", " ", seg)
        seg = re.sub(r"(^|\s)[§«»=:|“”‘’]+(?=\d)", r"\1", seg)
        toks_a = seg.split()
        toks_b = [t for t in toks_a if t in ("-", "—", "–", "_", "--") or not re.fullmatch(r"[^\w\-—–]+", t)]
        def _vals(toks):
            v = [tok_val(t) for t in toks]
            while v and v[0] == "BAD":
                v.pop(0)
            return v
        vals = _vals(toks_a)
        while len(vals) > len(codes) and vals and vals[-1] == "BAD":
            vals.pop()
        if len(vals) != len(codes):
            vb = _vals(toks_b)
            if len(vb) == len(codes):
                vals = vb
        if is_total:
            if len(vals) == len(codes) and total is None:
                total = vals
        else:
            if name not in rows and len([x for x in vals if x != "BAD"]) >= 1:
                rows[name] = vals
    return codes, rows, total

def parse_doc(pages):
    """pages: dict pageno -> text. returns list of records."""
    out = []
    prev_last = None
    for p in sorted(pages):
        codes, rows, total = parse_page(pages[p], prev_last)
        if codes:
            mm = re.match(r"\d+", codes[-1])
            prev_last = int(mm.group()) if mm else None
        if not codes or not rows:
            continue
        out.append({"page": p, "codes": codes, "rows": rows, "total": total})
    return out

if __name__ == "__main__":
    src, year, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    if os.path.isdir(src):
        pages = {int(f[:-4]): open(os.path.join(src, f), errors="ignore").read()
                 for f in os.listdir(src) if f.endswith(".txt")}
    else:
        pages = {i + 1: t for i, t in enumerate(open(src, errors="ignore").read().split("\f"))}
    recs = parse_doc(pages)
    json.dump({"year": year, "tables": recs}, open(outp, "w"))
    n = sum(len(r["rows"]) for r in recs)
    good = sum(1 for r in recs for v in r["rows"].values() if len(v) == len(r["codes"]))
    print(year, "pages with tables:", len(recs), "district rows:", n, "rows matching code count:", good)
