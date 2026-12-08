"""Load the CSVs and the latest development index into a database.

    DATABASE_URL=postgresql+psycopg://user:pass@localhost/karnataka python db/load.py
    python db/load.py                     # no DATABASE_URL: writes karnataka.db (SQLite)

Safe to rerun: observations are replaced, and each run adds a new model_run.
"""
import json
import os
import re
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
PARAMS = ["agriculture", "education", "healthcare", "industry_economy", "road_transport",
          "digital_connectivity", "human_capital", "energy_environment", "public_amenities"]


def schema_sql(dialect):
    sql = (ROOT / "db" / "schema.sql").read_text()
    if dialect == "sqlite":
        sql = sql.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT").replace("DOUBLE PRECISION", "REAL")
    sql = re.sub(r"--[^\n]*", "", sql)
    return [s.strip() for s in sql.split(";") if s.strip()]


def load(url=None):
    url = url or os.environ.get("DATABASE_URL") or f"sqlite:///{ROOT / 'karnataka.db'}"
    eng = create_engine(url)
    data = ROOT / "data"
    comb = pd.read_csv(data / "all_parameters_combined.csv")
    dic = pd.read_csv(data / "data_dictionary.csv")
    corr = pd.read_csv(data / "cell_corrections.csv") if (data / "cell_corrections.csv").exists() else pd.DataFrame()
    idx = pd.read_csv(ROOT / "outputs" / "development_index.csv")
    summary = json.load(open(ROOT / "outputs" / "summary.json"))

    with eng.begin() as c:
        for stmt in schema_sql(eng.dialect.name):
            c.execute(text(stmt))
        c.execute(text("DELETE FROM development_score"))
        c.execute(text("DELETE FROM observation"))
        c.execute(text("DELETE FROM indicator"))
        c.execute(text("DELETE FROM district"))

        dist = comb.groupby(["district_id", "district"]).year.min().reset_index()
        c.execute(text("INSERT INTO district VALUES (:i, :n, :f)"),
                  [{"i": int(r.district_id), "n": r.district, "f": r.year} for r in dist.itertuples()])

        cols = [k for k in comb.columns if k not in ("year", "year_start", "district", "district_id")]
        dcol = {r["column"]: r for r in dic.to_dict("records")} if "column" in dic else {}
        c.execute(text("INSERT INTO indicator VALUES (:k, :p, :d, :u)"),
                  [{"k": k, "p": dcol.get(k, {}).get("parameter", "other"),
                    "d": dcol.get(k, {}).get("description"), "u": dcol.get(k, {}).get("unit")} for k in cols])

        fixed = set()
        if len(corr):
            fixed = set(zip(corr["year"], corr["district"], corr["indicator"]))
        long = comb.melt(id_vars=["year", "district", "district_id"], value_vars=cols,
                         var_name="indicator", value_name="value").dropna(subset=["value"])
        c.execute(text("INSERT INTO observation VALUES (:y, :d, :k, :v, :c)"),
                  [{"y": r.year, "d": int(r.district_id), "k": r.indicator, "v": float(r.value),
                    "c": (r.year, r.district, r.indicator) in fixed} for r in long.itertuples()])

        run = c.execute(text("INSERT INTO model_run (best_model, notes) VALUES (:m, :n)"),
                        {"m": summary.get("best_income_model"), "n": f"{summary.get('features')} features"})
        rid = run.lastrowid if eng.dialect.name == "sqlite" else c.execute(text("SELECT max(run_id) FROM model_run")).scalar()
        rows = []
        for r in idx.to_dict("records"):
            for p in PARAMS + ["overall"]:
                rows.append({"r": rid, "y": r["year"], "d": int(r["district_id"]), "p": p,
                             "s": r["development_index" if p == "overall" else f"{p}_index"],
                             "k": int(r["rank_in_year"]) if p == "overall" else None,
                             "t": r["tier"] if p == "overall" else None})
        c.execute(text("INSERT INTO development_score VALUES (:r, :y, :d, :p, :s, :k, :t)"), rows)
    return eng


if __name__ == "__main__":
    e = load()
    with e.connect() as c:
        print({t: c.execute(text(f"SELECT count(*) FROM {t}")).scalar()
               for t in ("district", "indicator", "observation", "development_score")})
