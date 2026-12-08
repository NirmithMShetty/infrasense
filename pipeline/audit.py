import json, random, re, sys, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from spec import SPEC
from mapping import final_map, EXTRA
from build import load_year, titles_for
random.seed(7)
M = final_map(SPEC)
V = json.load(open('out/values.json'))
RX = {i: rx for _, i, rx, _ in SPEC} | {i: rx for _, i, rx, _ in EXTRA}
cands = []
for iid, m in M.items():
    for y in ["2021-22", "2022-23", "2023-24", "2024-25"]:
        c = m["2021-22"] if y == "2021-22" else m["2021+"]
        if isinstance(c, str):
            cands.append((iid, y, c))
picks = random.sample(cands, 30)
tabs = {y: titles_for(y, load_year(y)) for y in ["2021-22", "2022-23", "2023-24", "2024-25"]}
os.makedirs('/tmp/aud', exist_ok=True)
rows = []
for k, (iid, y, code) in enumerate(picks):
    pages = [(p, t["codes"].index(code)) for p, t in tabs[y].items() if code in t["codes"]]
    good = [x for x in pages if re.search(RX[iid], tabs[y][x[0]]["title"], re.I)] or pages
    p, pos = good[0]
    dists = [d for d in tabs[y][p]["rows"] if f"{y}|{d}" in V.get(iid, {})]
    d = random.choice(dists)
    val = V[iid][f"{y}|{d}"]
    img = f'/tmp/aud/p{k}'
    subprocess.run(['pdftoppm', '-r', '150', '-gray', '-f', str(p), '-l', str(p), '-png', f'/mnt/user-data/uploads/mainel/KAG_Report_{y}.pdf', img], check=True)
    fn = [f for f in os.listdir('/tmp/aud') if f.startswith(f'p{k}-')][0]
    im = Image.open('/tmp/aud/' + fn)
    subprocess.run(['python3', './clean.py', '/tmp/aud/' + fn, f'/tmp/aud/c{k}.png'])
    tsv = subprocess.run(['tesseract', f'/tmp/aud/c{k}.png', '-', '--psm', '6', 'tsv'], capture_output=True, text=True).stdout
    parts = d.lower().split(); key = parts[0] if parts[0] not in ('bengaluru',) else None
    key2 = parts[1][:3] if len(parts) > 1 and parts[0] == 'bengaluru' else None
    yc = None; ycode = None; prev = ''
    for ln in tsv.splitlines()[1:]:
        f = ln.split('\t')
        if len(f) < 12: continue
        w = f[11].lower().strip('()')
        hit = (key and (w == key or (len(key) > 6 and w.startswith(key[:-1])))) or (key2 and prev.startswith('bengal') and w.startswith(key2))
        if hit and yc is None: yc = int(f[7]) + int(f[9]) // 2
        if w: prev = w
        if f[11].strip() == code and ycode is None: ycode = int(f[7]) + int(f[9]) // 2
    rows.append({"k": k, "iid": iid, "year": y, "page": p, "code": code, "col_index": pos + 1, "district": d, "value": val, "found_row": yc is not None})
    W = im.width
    strip = Image.new('L', (W, 60), 255)
    if ycode: strip.paste(im.crop((0, ycode - 12, W, ycode + 12)), (0, 0))
    if yc: strip.paste(im.crop((0, yc - 14, W, yc + 14)), (0, 30))
    strip.save(f'/tmp/aud/strip{k}.png')
# contact sheets of 6 strips each
for s in range(5):
    ims = [Image.open(f'/tmp/aud/strip{k}.png') for k in range(s * 6, s * 6 + 6)]
    W = max(i.width for i in ims); H = sum(i.height + 22 for i in ims)
    sheet = Image.new('L', (W, H), 255); dr = ImageDraw.Draw(sheet); yy = 0
    for k, i in zip(range(s * 6, s * 6 + 6), ims):
        r = rows[k]; dr.text((4, yy + 2), f"#{k} {r['year']} p{r['page']} code {r['code']} | {r['district']} | dataset value: {r['value']}", fill=0)
        sheet.paste(i, (0, yy + 20)); yy += i.height + 22
    sheet.save(f'/tmp/aud/sheet{s}.png')
json.dump(rows, open('/tmp/aud/rows.json', 'w'), indent=0)
print(sum(r['found_row'] for r in rows), 'rows located')
