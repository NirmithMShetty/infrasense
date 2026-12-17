# Karnataka District Development: data, index, models, API and dashboard

A machine-learning project built on district data extracted from the *Karnataka at a Glance* reports (2018-19 to 2024-25; there is no 2020-21 edition in the data). It scores all 31 districts on nine development parameters, groups them into tiers, predicts per-capita income, explains and forecasts the scores, and ships an interactive dashboard, a REST API and a database loader.

## Quick start

```bash
pip install -r requirements.txt
python main.py                 # features -> index -> tiers -> income model -> analyses; writes outputs/ and models/
python export_dashboard.py     # writes dashboard/data.json
python export_sdg9.py          # SDG 9 scores and default plan; writes dashboard/sdg9.json (run after export_dashboard.py)
python reports/build.py        # the three PDFs, from the current results (needs Node 22+ and Chrome or Edge)
python -m pytest -q tests      # 30 checks on data, index, model, SDG 9 planner, API and database
cd dashboard && python -m http.server 8000      # dashboard at http://localhost:8000, SDG 9 planner at /planner.html
uvicorn api.main:app --reload                   # API docs at http://127.0.0.1:8000/docs
python db/load.py                               # SQLite file karnataka.db (or set DATABASE_URL for PostgreSQL)
```

A notebook that walks through everything (runs on Colab too) is in `notebooks/`.

## Folder layout

| Path | What it is |
|---|---|
| `data/` | Nine parameter CSVs, the combined table, data dictionary, QA files (cell corrections, implausible printed values, state-total check, accuracy audit), 2011 district boundaries |
| `src/features.py` | Turns raw counts into comparable rates per person (using each year's projected population), per area, or shares: 36 features |
| `src/index.py` | District Development Index: per-year 0-100 scaling, nine sub-indices, overall index |
| `src/models.py` | Tier model and income models (ridge, random forest, gradient boosting) with evaluation |
| `src/analysis.py` | PCA weights, rank sensitivity, forecasting, SHAP, Moran's I, fixed effects |
| `main.py` | Runs the whole modelling pipeline |
| `export_dashboard.py` | Exports everything the dashboard needs to `dashboard/data.json` |
| `src/sdg9.py`, `export_sdg9.py` | SDG 9 score and the state budget planner |
| `dashboard/planner.html`, `planner.js` | The SDG 9 planner page and its planning code |
| `reports/` | Builds the summary, accuracy and report PDFs |
| `dashboard/evidence/` | Yearbook pages behind the SDG 9 score, made by `pipeline/evidence_pages.py` |
| `dashboard/index.html` | The dashboard (plain HTML/JS, no build step) |
| `api/main.py` | FastAPI service: index, district detail, simulate, predict income |
| `db/schema.sql`, `db/load.py` | PostgreSQL schema and loader (falls back to SQLite) |
| `pipeline/` | The PDF-to-CSV extraction code and `update.py` for adding a new edition |
| `tests/` | pytest suite |
| `models/` | `income_model.joblib`, `tier_kmeans.joblib` |
| `outputs/` | All results (see below) |
| `.github/workflows/`, `Dockerfile`, `render.yaml`, `vercel.json` | Deployment |

## Results (2024-25 unless noted)

- **Top districts:** Kodagu 55.7, Dakshina Kannada 52.7, Bengaluru Rural 52.5, Udupi 50.4, Shivamogga 50.2. **Bottom:** Raichur 28.4, Kalaburagi 25.6, Yadgir 23.3.
- **Bengaluru Urban ranks 7th**, not 1st. Most indicators are coverage per person (schools, anganwadis, roads per area…), which look thin for a city of 14 million. Under the data-driven PCA weights it moves to 2nd, behind Kodagu. The dashboard lets you choose.
- **Validation:** the index's rank correlation with per-capita income (which is not in the index) is 0.74-0.89 in every year.
- **Income model** (`outputs/model_scores.csv`): gradient boosting predicts the two most recent years within 7.8% on average (random forest 8.8%, ridge 12.1%). For districts held out entirely it is off by 20.9%. The strongest predictors are female literacy, bank branches per lakh people and literacy rate. **A no-change baseline does better on the two most recent years (5.1%)**: income rankings barely move in two years, so assuming each district keeps its position is hard to beat. Use the model to see which indicators go with income and for districts without income data, not to forecast income.
- **Spatial clustering** (`spatial_morans_i.csv`): Moran's I is 0.60-0.68 every year (p = 0.001). The coast and Malnad form a high cluster, Kalyana Karnataka a low one.
- **Within-district changes** (`fixed_effects.csv`): with district and year fixed effects, no parameter has a statistically clear link with income over these six years. The cross-district patterns describe differences; they do not prove what change would raise income.
- **PCA** (`pca_weights.csv`): the first component explains 43% of the variation and gives agriculture and healthcare zero weight.
- **Forecasts** (`forecast.csv`): in a back-test, carrying the latest score forward beat linear trends (error about 2.1 points), so forecasts to 2026-27 are flat with 80% bands.
- **Rank sensitivity** (`rank_sensitivity.csv`): 5th-95th percentile ranks over 3,000 random weightings.
- **Data accuracy:** all 25 checkable cells in a random audit match the scanned pages. 98% of count columns sum to within 1% of the printed state total (`data/state_total_check.csv`). About 890 cells were corrected against the pages in December 2026 (METHODS.md, section 3).

## How the index works

The 36 indicators are grouped into the nine parameters. Each is scaled 0-100 within its year between the 5th and 95th percentile of districts and reversed where lower is better. The indicators are averaged into nine sub-indices, and those into the index (equal weights by default). Tiers are natural breaks of the index (1-D k-means, k = 4).

## Dashboard

3D block map (`dashboard/map3d.js`; height and colour show the score, drag to turn) with an animated timeline, nine animated 3D sector scenes (`sectors3d.js`, `scenes.js`; three.js r128 is loaded from cdnjs) beside each district's own figures, adjustable weights (equal or PCA), ranking with rank ranges, district profile (forecast, SHAP income drivers), comparison with another district or the state, suggestions, what-if simulator, budget planner with editable unit costs, findings, CSV and PDF downloads, and an English/Kannada toggle. Values filled in or corrected during cleaning are marked "est.". The budget planner's unit costs are rough illustrative assumptions, not official figures.

## SDG 9 investment planner

`dashboard/planner.html` splits a state budget between districts and three kinds of work: rural roads, home broadband and industrial estates. You set the budget, the share guaranteed to the ten lagging districts and the most that one kind of work can get.

- **Score:** twelve yearbook indicators grouped under SDG 9 targets 9.1, 9.2, 9.3, 9.5 and 9.c. Bengaluru Urban is highest (70.7), Yadgir lowest (13.7).
- **₹1,000 crore at the default settings:** +3.78 points on the state's average score, 28% more than an equal split, with 51% going to the ten lagging districts.
- **Confidence:** the plan is remade 400 times with changed costs, data and weights; each recommendation shows how often it survives.
- **Evidence:** every figure opens the scanned yearbook page with the district's row highlighted.

The page is available in English and Kannada (machine-assisted translation). Unit costs come from government programmes and tenders, partly through press reports, and can be edited on the page. Sources, method and limits are in METHODS.md, section 9.

## API

| Method | Path | Returns |
|---|---|---|
| GET | `/years`, `/districts` | Lists |
| GET | `/index?year=2024-25` | Scores, rank and tier of every district |
| GET | `/district/{name}?year=` | One district: scores, indicators, income |
| POST | `/simulate` | `{"district": "Raichur", "changes": {"internet_per_1000": 50}}` → index, rank and tier before and after, income change |
| GET | `/sdg9` | SDG 9 score and targets of every district, 2024-25 |
| POST | `/sdg9/plan` | `{"budget_rs_crore": 2000, "lagging_share": 0.6}` → spending per district and work, points gained |
| POST | `/predict-income` | `{"indicators": {...}}` → estimated per-capita income (missing indicators use the state median) |

## Database

`db/schema.sql` has `district`, `indicator`, `observation` (long format, with a `corrected` flag), `model_run` and `development_score`. Run `DATABASE_URL=postgresql+psycopg://user:pass@host/db python db/load.py`. Without `DATABASE_URL` it writes SQLite.

## Adding a new edition

Put the PDF in a folder as `KAG_Report_<year>.pdf`, add the year to `YEARS` in `pipeline/build.py`, then run `KAG_PDFS=<folder> python pipeline/update.py <year>`. Check `work/out/validation_report.csv`: columns far from the printed state total need their column codes added in `pipeline/mapping.py`. Needs poppler-utils, tesseract-ocr and `requirements-pipeline.txt`.

## Deploying

- **Dashboard on GitHub Pages:** push to GitHub, then Settings > Pages > Source: GitHub Actions. `.github/workflows/pages.yml` publishes `dashboard/` on every push to main.
- **Dashboard on Vercel:** import the repo; `vercel.json` serves `dashboard/`.
- **API and database on Render:** New > Blueprint, pick the repo; `render.yaml` creates the API (Docker), a static dashboard and a PostgreSQL database. Set the API's `DATABASE_URL` and run `python db/load.py` once from Render's shell.
- `.github/workflows/ci.yml` runs the tests on every push.

## Limitations

- 184 district-years is a small dataset. The models rank and track districts well and are weaker on districts they have never seen.
- Results show association, not cause and effect (see the fixed-effects result).
- Healthcare is the thinnest parameter: the reports' consistent district tables cover immunisation, not hospitals or doctors. District-wise budget or spending figures are not in the reports.
- Census-2011 indicators (literacy, workforce) are constant and not treated as levers.
- The map uses 2011 boundaries: Vijayanagara (formed 2021) is drawn inside Ballari. To fix it, save a current district boundary file (for example KSRSAC's) as `data/karnataka_districts_current.geojson` with a `district` name property.
- The yearbook itself has errors. 58 indicator values that cannot be right (`data/source_anomalies.csv`) are kept in the data but left out of the model.
- Phone and internet counts are as printed and cannot cover every operator: the state total is only 5-9 million mobiles for about 67 million people or more.
- Data come partly from OCR of scanned reports; see the QA files in `data/`.
