"""Rebuild the datasets when a new 'Karnataka at a Glance' edition comes out.

    KAG_PDFS=/path/to/pdfs python pipeline/update.py 2025-26 --pages 1-420

Steps (each is skipped if its output already exists, so a run can be resumed):
  1. OCR every page of the new PDF (scanned editions) with gridlines removed  -> work/full2/<year>/
  2. OCR the top strip of each page to find table titles                       -> work/txt/t/<year>.tsv
  3. Parse each table's code row and district rows                            -> work/parsed2/<year>.json
  4. Match tables to the indicators in spec.py, validate against state totals,
     repair and export the nine CSVs                                           -> work/deliver/
  5. Copy the CSVs into data/ and rerun the model and dashboard export

A new edition usually renumbers some column codes. After step 4, open
work/out/validation_report.csv: any indicator with a large gap to the printed state
total needs its codes added to mapping.py (OVR for that year), then rerun step 4.
Add the new year to YEARS in build.py before running.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def sh(cmd, cwd):
    print("+", cmd)
    subprocess.run(cmd, shell=True, check=True, cwd=cwd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("year", help="edition year, e.g. 2025-26 (PDF named KAG_Report_<year>.pdf)")
    ap.add_argument("--pages", default=None, help="page range a-b; default all pages")
    ap.add_argument("--work", default=str(ROOT / "work"))
    ap.add_argument("--skip-ocr", action="store_true")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(exist_ok=True)
    for f in HERE.glob("*"):
        if f.suffix in (".py", ".sh", ".json") and f.name != "update.py":
            shutil.copy(f, work / f.name)
    env_pdf = os.environ.get("KAG_PDFS", "pdfs")
    pdf = Path(env_pdf) / f"KAG_Report_{a.year}.pdf"
    if not pdf.exists():
        sys.exit(f"Missing {pdf}. Set KAG_PDFS to the folder holding the PDFs.")
    n = int(subprocess.check_output(f"pdfinfo '{pdf}' | awk '/Pages/{{print $2}}'", shell=True))
    lo, hi = (a.pages.split("-") if a.pages else (1, n))
    if not a.skip_ocr:
        sh(f"bash cleanocr.sh {a.year} {lo} {hi} full2", work)
        sh(f"bash titles.sh {a.year} {lo} {hi} && cat txt/t/{a.year}.part{lo} > txt/t/{a.year}.tsv", work)
    sh(f"python3 kag_parse.py full2/{a.year} {a.year} parsed2/{a.year}.json", work)
    sh("python3 final.py && python3 projpop.py && python3 export.py", work)
    for f in (work / "deliver").glob("*.csv"):
        shutil.copy(f, ROOT / "data" / f.name)
    sh("python3 main.py && python3 export_dashboard.py", ROOT)
    print("Done. Check work/out/validation_report.csv and outputs/run_log.txt.")


if __name__ == "__main__":
    main()
