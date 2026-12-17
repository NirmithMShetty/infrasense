"""Builds the three project PDFs from the current results.

    python reports/build.py            (after main.py, export_dashboard.py and export_sdg9.py)

Needs Node 22+ and Chrome or Edge. Writes to "../Claude outputs" if that folder exists, else to reports/.
"""
import functools
import http.server
import json
import subprocess
import threading
from pathlib import Path

import data
from common import ordinal  # noqa: F401  (fails early if the helpers are missing)
from paper import report
from slides import accuracy, summary

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"

PLAN_JS = """let d='';return [...document.querySelectorAll('#rows tr')].map(r=>{const c=r.cells,b=c[0].querySelector('button');
if(b)d=b.textContent;const w=c[1].cloneNode(true),f=w.querySelector('.flag');if(f)f.remove();
return [d,w.textContent.trim(),c[2].textContent,c[3].querySelector('.num').textContent,!!f]})"""
SIM_JS = """const q=i=>document.getElementById(i).textContent,a=[q('kDdi'),q('kRank')];document.getElementById('applyAll').click();
await new Promise(r=>setTimeout(r,900));return {before:a,after:[q('kDdi'),q('kRank')]}"""
# fixed-size pages must hold their content
FIT_JS = """await Promise.all([...document.images].map(i=>i.decode()));
const bad=[...document.querySelectorAll('.page')].map(p=>[p.querySelector('h1').textContent,p.querySelector('.body')]).filter(([,b])=>b.scrollHeight>b.clientHeight+1);
if(bad.length)throw Error('Page too full: '+bad.map(([t,b])=>t+' by '+(b.scrollHeight-b.clientHeight)+'px').join('; '))"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def chrome(jobs):
    f = WORK / "jobs.json"
    f.write_text(json.dumps(jobs), encoding="utf8")
    subprocess.run(["node", str(HERE / "chrome.mjs"), str(f)], check=True)


def pause(ms):
    return f"await new Promise(r=>setTimeout(r,{ms}));"


def shot(name):
    return str(WORK / name)


def capture():
    """Screenshots of the live pages, plus the numbers only the browser computes."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(HERE.parent / "dashboard")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    chrome([
        {"url": base + "/index.html", "steps": [{"js": "localStorage.setItem('kdd-sel','Yadgir');localStorage.setItem('kdd-lang','en')"}]},
        {"url": base + "/index.html", "steps": [
            {"js": pause(1200)}, {"sel": "#map-sec", "shot": shot("map.jpg"), "max": 732}, {"sel": "#suggest .card", "shot": shot("suggest.jpg")},
            {"js": SIM_JS, "save": shot("sim.json")}, {"sel": "#simulator .out", "shot": shot("sim.jpg")}]},
        {"url": base + "/planner.html", "steps": [
            {"js": pause(5000) + PLAN_JS, "save": shot("plan.json")},
            {"js": "return [...document.querySelectorAll('#kpi b')].map(b=>b.textContent)", "save": shot("kpi.json")},
            {"sel": "body", "shot": shot("planner.jpg"), "max": 690}, # The capture resets scrolling, so shift the yearbook page up to the highlighted row instead.
            {"js": "const b=document.getElementById('evPage'),t=Math.min(b.querySelector('.hl').offsetTop,b.scrollHeight-b.clientHeight);b.scrollTop=0;b.style.height=b.clientHeight+'px';b.style.overflow='hidden';b.firstElementChild.style.marginTop=-t+'px'"},
            {"sel": "#district .det", "shot": shot("district.jpg")}]}])
    srv.shutdown()


def main():
    WORK.mkdir(exist_ok=True)
    capture()
    D = data.collect()
    for n in ("sim", "plan", "kpi"):
        D[n] = json.loads((WORK / f"{n}.json").read_text(encoding="utf8"))
    for a in (D["sim"]["before"], D["sim"]["after"]):
        a[1] = a[1].split("/")[0].strip()
    out = HERE.parent.parent / "Claude outputs"
    out = out if out.is_dir() else HERE
    foot = ('<div style="width:100%;padding:0 20mm;font:8px Arial;color:#666;display:flex;justify-content:space-between">'
            '<span>InfraSense - Project Report</span><span>Page <span class="pageNumber"></span></span></div>')
    jobs = []
    for name, html, f in (("Project_Summary", summary(D), None), ("Model_Accuracy", accuracy(D), None), ("Project_Report", report(D), foot)):
        p = WORK / f"{name}.html"
        p.write_text(html, encoding="utf8")
        jobs.append({"url": p.as_uri(), "width": 794, "height": 1123, "pdf": str(out / f"InfraSense_{name}.pdf"), "footer": f, "steps": [{"js": FIT_JS}]})
    chrome(jobs)
    print("Wrote", *[Path(j["pdf"]).name for j in jobs], "to", out)


if __name__ == "__main__":
    main()
