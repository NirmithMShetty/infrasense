# Methods note

How the data were extracted and checked, and how every number in the project is computed. For results, see README.md; for a runnable walkthrough, see notebooks/walkthrough.ipynb.

## 1. Sources

*Karnataka at a Glance*, Directorate of Economics and Statistics, Government of Karnataka. Editions used: 2018-19, 2019-20, 2021-22, 2022-23, 2023-24 and 2024-25. The 2020-21 edition was not available. Each edition reports mostly the previous year's figures; the project labels rows by edition.

## 2. Extraction

| Edition | Format | Method |
|---|---|---|
| 2018-19 | Text PDF (English) | `pdftotext -layout` |
| 2019-20 | Text PDF (Kannada legacy font) | `pdftotext`; districts identified by serial number because names are unreadable |
| 2021-22 to 2024-25 | Scanned | Tesseract (psm 6) at 300 dpi; gridlines removed with OpenCV first; difficult pages re-read at 400 dpi |

Every district table carries a row of column codes ("1 2 3 …"). The parser reads that row, even when OCR garbles it (it rebuilds a consecutive run, or carries on from the previous page's last code), then reads one row per district. Indicators are mapped to column codes per edition in `pipeline/mapping.py`; the codes stay stable from 2022-23 on, while 2018-19, 2019-20 and 2021-22 each have their own.

When up to three OCR passes disagree, each column is taken from the pass whose district sum is closest to the printed state total.

## 3. Validation and repair

Applied in this order (`pipeline/final.py`). Every change is logged in `data/cell_corrections.csv`.

1. **State total check.** The district sum is compared with the printed state total.
2. **Decimal-point repair.** A value off by a factor of 10 or 100 that brings the sum to the total is rescaled.
3. **Single gap.** If exactly one district is missing, it is set to the total minus the others.
4. **Cross-year repair.** A value more than 10 times (stock indicators) or 3 times (flow indicators) away from the same district's other years is blanked.
5. **Rate columns.** Rates outside a plausible range are blanked.
6. **Per-capita income.** Rebuilt from net district domestic product divided by the implied population wherever the printed figure is implausible.
7. **Census-2011 columns.** Set to the most common value within the pre-2021 and post-2021 district sets. Vijayanagara's split changed Ballari.

Result: most columns sum to within 1% of the printed state total (`data/state_total_check.csv`). A random audit of 30 cells against the scanned pages found the row for 25, and all 25 matched (`data/accuracy_audit.csv`).

## 4. Features (36)

Counts are converted to rates (`src/features.py`):

- **Per person.** Per lakh or per 1,000 people, using the report's projected population for that year (table 2.12 of each edition); 2011 Census figures are used only as a fallback.
- **Per area.** Per 100 km² of geographical area.
- **Shares.** For example, irrigated area as a share of net sown area.

Two kinds of feature are not used as levers in the simulator: Census-2011 features, which are constant over time, and forest cover. Remaining gaps are filled with the district's own median across years, then the year median; filled cells are flagged "est." in the dashboard.

Indicators removed because a higher value does not clearly mean more development: MGNREGA work-days, family-planning operations, normal rainfall. The measles/DPT coverage ratio is kept only between 0.5 and 1.5; values outside that range come from misread counts.

## 5. District Development Index

For each year *t* and feature *j*:

- Let *L* and *H* be the 5th and 95th percentiles across districts.
- Scaled score: s = (clip(x, L, H) − L) / (H − L) × 100. Where lower is better, the score is reversed to 100 − s.

Each parameter score is the mean of its features' scores. The index is the weighted mean of the nine parameter scores; the default weights are equal. Clipping stops Bengaluru Urban from compressing every other district into a narrow band.

Because the scaling is done within each year, the index is **relative**: a district's score shows where it stands among districts in that year, not an absolute level. A flat score means the district kept pace with the others.

Tiers are natural breaks of the index: one-dimensional k-means with k = 4, fitted on all years.

## 6. Income model

- **Target.** log(per-capita income) minus that year's mean, so the model learns relative prosperity and is unaffected by inflation.
- **Candidate models.** Ridge regression, random forest and gradient boosting (scikit-learn).
- **Two tests.**
  - Time holdout: train on 2018-19 to 2022-23, predict 2023-24 and 2024-25.
  - District holdout: five folds, each fold a group of districts the model never sees.
- **Model saved.** The one best on district holdout, which is currently gradient boosting.
- **Dashboard.** The browser uses the ridge model, whose coefficients are exported to JSON.

## 7. Further analyses (`src/analysis.py`)

- **PCA weights.** Principal component analysis of the nine standardised scores. The weights are the first component's loadings, with negative loadings set to 0, normalised to sum to 1.
- **Rank sensitivity.** 3,000 random weightings from a Dirichlet distribution (concentration 2, so none is extreme). For each district: median rank and 5th–95th percentile rank.
- **Forecasts.**
  - Three methods: last value, linear trend, and a damped trend (average of the trend forecast and the last value).
  - Back-tested by predicting 2023-24 and 2024-25 from earlier years; the method with the lowest mean absolute error is used.
  - 80% band: ±1.28 × SD × √horizon, where SD is estimated as 1.25 × the back-test mean absolute error.
- **SHAP.** TreeExplainer on the saved gradient-boosting model. Values are in log-income units; the dashboard shows exp(v) − 1 as a percentage.
- **Moran's I.**
  - Neighbours: two districts are neighbours if their 2011 boundaries touch (shapely).
  - Weights: each district's neighbour weights sum to 1.
  - Significance: 999 random permutations.
  - On the 2011 map, Ballari's shape covers both Ballari and Vijayanagara, so the two districts are averaged.
- **Fixed effects.**
  - Model: log per-capita income on the eight time-varying parameter scores, plus district dummies and year dummies.
  - Standard errors are clustered by district (statsmodels).
  - Human capital is excluded because its features are Census constants that the district dummies already absorb.

## 8. Simulator and budget planner

- **Simulator.** Rescores the district with that year's bounds while every other district stays fixed, then ranks it against them. The income change is exp(ridge(x′) − ridge(x)) − 1.
- **Budget planner.** Greedy allocation: at each step it buys whichever item adds the most index points per rupee, until the budget runs out or every item reaches the year's 95th-percentile bound. One unit is converted into an indicator change using the district's population, area or net sown area.
  - Unit costs are illustrative defaults and can be edited: school ₹60 lakh, anganwadi ₹15 lakh, rural road ₹45 lakh/km, district or state road ₹250 lakh/km, piped water scheme ₹120 lakh, police station ₹400 lakh, irrigation ₹2 lakh/ha, electricity connection ₹0.3 lakh.

## 9. Known limitations

- **Small sample.** 184 district-years.
- **Association, not cause.** The fixed-effects model finds no clear within-district link between the scores and income.
- **Thin healthcare data.** Healthcare indicators cover immunisation only; the reports have no district budget or spending data.
- **Old boundaries.** The map uses 2011 boundaries.
- **OCR errors.** Some may remain in cells that the state-total check cannot test, for example columns with no printed total.
