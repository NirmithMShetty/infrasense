"""Cut the 2024-25 yearbook pages behind the SDG 9 score out of the PDF and record where each district's row is.

    python pipeline/evidence_pages.py        # needs Pillow and ../KAG_Report_2024-25.pdf

Writes dashboard/evidence/pNNN.jpg and dashboard/evidence/rows.json. Run it again only if the pages change.
"""
import io
import json
import re
import zlib
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT.parent / "KAG_Report_2024-25.pdf"
OUT = ROOT / "dashboard" / "evidence"
PAGES = {24: "Table 2.2", 47: "Table 2.12b", 198: "Table 6.1b", 211: "Table 6.2fa", 214: "Table 6.4", 223: "Table 7.3",
         239: "Table 9.2", 240: "Table 9.3", 241: "Table 9.3a", 242: "Table 9.3b", 243: "Table 9.4",
         318: "Table 10.15", 319: "Table 10.15a"}
ORDER = ("Belagavi|Bagalkote|Vijayapura|Kalaburagi|Bidar|Raichur|Koppal|Gadag|Dharwad|Uttara Kannada|Haveri|Ballari|"
         "Chitradurga|Davanagere|Shivamogga|Udupi|Chikkamagaluru|Tumakuru|Kolar|Bengaluru Urban|Bengaluru Rural|Mandya|"
         "Hassan|Dakshina Kannada|Kodagu|Mysuru|Chamarajanagar|Chikkaballapura|Ramanagara|Yadgir|Vijayanagara").split("|")


class Pdf:
    """Just enough PDF reading to pull the full-page scan out of a page."""

    def __init__(self, path):
        self.b, self.at, self.packed, self.pages = Path(path).read_bytes(), {}, {}, []
        for m in re.finditer(rb"(?<!\d)(\d+) 0 obj", self.b):
            self.at[int(m[1])] = m.end()
        for n, a in list(self.at.items()):
            if b"/ObjStm" in self.b[a:a + 400].split(b"stream")[0]:
                d, first = self.stream(n), int(re.search(rb"/First (\d+)", self.b[a:a + 400])[1])
                nums = list(map(int, d[:first].split()))
                ends = nums[1::2] + [len(d) - first]
                for q, k in enumerate(nums[::2]):
                    self.packed[k] = d[first + ends[q]:first + ends[q + 1]]
        every = {**self.at, **self.packed}
        for n in every:
            h = self.head(n)
            if re.search(rb"/Type ?/Pages", h) and b"/Parent" not in h:
                self.walk(n)

    def head(self, n):
        if n in self.packed:
            return self.packed[n]
        a = self.at[n]
        e, q = self.b.find(b"endobj", a), self.b.find(b"stream", a)
        return self.b[a:min(e, q) if q > 0 else e]

    def stream(self, n):
        a, h = self.at[n], self.head(n)
        q = self.b.find(b"stream", a) + 6
        q += 2 if self.b[q:q + 2] == b"\r\n" else 1
        m = re.search(rb"/Length (\d+)( 0 R)?", h)
        size = int(m[1])
        if m[2]:
            size = int(self.b[self.at[size]:self.at[size] + 20].split()[0])
        d = self.b[q:q + size]
        return zlib.decompress(d) if b"FlateDecode" in h else d

    def walk(self, n):
        k = re.search(rb"/Kids ?\[([^\]]*)\]", self.head(n))
        if k:
            for c in re.findall(rb"(\d+) 0 R", k[1]):
                self.walk(int(c))
        else:
            self.pages.append(n)

    def scan(self, page):
        refs = lambda h: [int(x) for x in re.findall(rb"(\d+) 0 R", h)]
        h = self.head(self.pages[page - 1])
        up = re.search(rb"/Parent (\d+)", h)
        todo, seen, best = refs(h), {int(up[1])} if up else set(), b""
        while todo:
            n = todo.pop()
            if n in seen or (n not in self.at and n not in self.packed):
                continue
            seen.add(n)
            g = self.head(n)
            if re.search(rb"/Subtype ?/Image", g):
                if b"DCT" in g:
                    best = max(best, self.stream(n), key=len)
            elif b"/Type/Page" not in g and b"/Type /Page" not in g and len(seen) < 60:
                todo += refs(g)
        return Image.open(io.BytesIO(best)).convert("L")


def rows(im):
    """Top and bottom of the 31 district rows, as shares of the page height, read from the table's ruled lines."""
    w, h = im.size
    px = im.load()
    xs = range(int(w * .04), int(w * .96), 3)
    dark = [y for y in range(h) if sum(px[x, y] < 235 for x in xs) > len(xs) * .9]
    lines = [y for k, y in enumerate(dark) if k == 0 or y - dark[k - 1] > 4]
    cut = lines[-34:-1]  # 31 districts, the total row and its bottom line; the last line on the page is the footer's
    gaps = [b - a for a, b in zip(cut, cut[1:])]
    assert len(cut) == 33 and h * .012 < min(gaps) and max(gaps) < h * .04 < lines[-1] - cut[-1] + h * .01, (lines, gaps)
    return {d: [round(cut[i] / h, 4), round(cut[i + 1] / h, 4)] for i, d in enumerate(ORDER)}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pdf, found = Pdf(PDF), {}
    for p, table in PAGES.items():
        im = pdf.scan(p)
        im.save(OUT / f"p{p}.jpg", quality=55, optimize=True)
        found[p] = {"table": table, "w": im.width, "h": im.height, "rows": rows(im)}
        print(p, table, im.size, (OUT / f"p{p}.jpg").stat().st_size // 1024, "KB")
    (OUT / "rows.json").write_text(json.dumps(found), encoding="utf-8")
