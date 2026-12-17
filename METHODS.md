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

**Second check against the pages (December 2026).** Steps 3 and 4 can hide an error: when one cell is misread, a second cell gets filled so that the total still fits. Every filled or blanked cell in the 2021-22 to 2024-25 indicators used by the model was therefore read again from the page image, whole columns at a time, and accepted only if the column added up to its printed total. This also found columns read from the wrong place:

- Milk held "Animals Treated" and eggs held milk, in all six editions.
- 2021-22 primary schools and enrolment covered government schools only; every other year covers all schools.
- Step 5 had blanked valid low percentages, for example 2.98% of habitations with enough drinking water in Vijayanagara in 2023-24.
- Industrial estates, sheds and plots in 2022-23 came from the column beside each one.
- Small-scale units in 2018-19 and 2019-20, and engineering students, polio and measles in 2019-20, came from neighbouring columns or tables.

**Values that are wrong in the yearbook.** Some printed numbers cannot be right, for example 3,748,000 mobiles in Belagavi in 2021-22 against about 200,000-360,000 in other years. They stay in the data files. `pipeline/find_anomalies.py` lists them in `data/source_anomalies.csv` (58 of 6,616 indicator values) and the model treats them as missing. A value is listed if:

- it is printed as 0 while most of the district's other years are above 0;
- it is at least 4 times above or below the level of the district's other years, measured against each year's state median, and those other years agree with each other; or
- it was judged by hand, with the reason in the file (12 values).

Two such years in a row at either end of the series are not listed by the rule, because that can be a real change or a new definition.

Result: 98% of count columns sum to within 1% of the printed state total (`data/state_total_check.csv`). A random audit of 30 cells against the scanned pages found the row for 25, and all 25 matched (`data/accuracy_audit.csv`).

## 4. Features (36)

Counts are converted to rates (`src/features.py`):

- **Per person.** Per lakh or per 1,000 people, using the report's projected population for that year (table 2.12 of each edition); 2011 Census figures are used only as a fallback.
- **Per area.** Per 100 km² of geographical area.
- **Shares.** For example, irrigated area as a share of net sown area.

Two kinds of feature are not used as levers in the simulator: Census-2011 features, which are constant over time, and forest cover. Remaining gaps are filled from the district's own other years (its median position relative to the state median, times that year's state median), then the year median; filled cells are flagged "est." in the dashboard.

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
- **Baseline.** Each district keeps its 2022-23 income relative to the state average. It is off by 5.1% on 2023-24 and 2024-25, less than any of the three models (gradient boosting 7.8%), so the model is not a better income forecaster. It has no counterpart in the district holdout, where a new district has no known income.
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

## 9. SDG 9 score and investment planner (`src/sdg9.py`)

**Score.** Twelve 2024-25 indicators, grouped by SDG target: 9.1 (habitations with an all-weather road, paved share of rural roads, highway density, railway density), 9.2 (factories, factory workers, industrial estates), 9.3 (small-scale units, Mudra loans), 9.5 (engineering students, as a stand-in for innovation) and 9.c (internet and mobile connections). Each is scaled 0-100 from the lowest district to the 95th percentile, averaged within its target, and the five targets are averaged. Target 9.4 has no district data in the tables used.

**Planner.** Three works have a defensible unit cost. One crore moves an indicator by a known amount until the district reaches the 95th percentile. The plan maximises the state-average gain per resident, subject to the budget, a cap per kind of work, and a floor on spending in the ten lowest-scoring districts. Two choices matter:

- *Diminishing worth.* A point on the lowest tenth of an indicator's scale counts 1.45, on the highest tenth 0.55. Without this many districts tie exactly and the order would be arbitrary.
- *Who benefits.* Road gains are weighted by rural population (Census 2011), the others by total population. Otherwise Bengaluru Urban would receive rural-road money on the strength of its city population.

The limits are nested once the floor is turned into a price on lagging-district spending, so buying the best return first is optimal; the price is found by bisection. Estates are then rounded to whole ones; if rounding up in lagging districts takes money from better uses, low-value estates elsewhere are given back. Against scipy's integer solver on 60 random settings, the plan reached 99.9% of the best value at the median and 99.0% at worst (a ₹200 crore budget, where one ₹15 crore estate is a large step), and it never missed the floor by more than the solver did.

| Unit cost | Value | Source |
|---|---|---|
| Paved rural road | ₹75 lakh per km | Pragati Patha phase 1 (2026): 2,247.93 km for ₹1,692.54 crore, or ₹75.3 lakh per km ([PTI, ThePrint](https://theprint.in/india/karnataka-to-build-5183-86-km-of-rural-roads-under-pragati-patha-scheme-with-aid-from-adb/3128222/)) |
| Home broadband | ₹9,800 per connection | Amended BharatNet: ₹14,686 crore for 1.5 crore home connections, ₹8,900-12,900 each ([Industry Odisha](https://www.industryodisha.com/technology/bharatnets-new-model-may-give-private-isps-direct-per-connection-subsidy)). Assumes fibre already reaches the village |
| Industrial estate | ₹15 crore | KSSIDC tenders for new estates: Belagavi, 25 acres, ₹16.82 crore; Vijayapura, 19.38 acres, ₹13.77 crore ([listing](https://www.tenderdetail.com/government-tenders/karnataka-state-small-industries-development-corporation-limited-tenders/1?agid=12584)). Central grants are calculated on at most ₹15 crore ([MSE-CDP guidelines 2022, para 4](https://www.tansidco.tn.gov.in/pdf/MSMEGOs/New%20Guidlines%20MSE-CDP%2024.05.2022.pdf)). Land may be extra |
| Road per habitation connected | 1.4 km | Roughly the median district in yearbook table 9.3b (PMGSY) |

These were checked in December 2026. Only the MSE-CDP guidelines were read in the original; the road and broadband figures come from press reports and the tender values from a tender listing, because the government pages could not be opened.

Broadband was ₹28,600 before that check. That figure divided the whole BharatNet capital cost, including village fibre, by the number of home connections. At both ends of the ₹8,900-12,900 range the default plan still spends ₹210, ₹400 and ₹390 crore on roads, broadband and estates; the gain is 4.12 points at the low end and 2.98 at the high end.

**Confidence.** 400 plans are made with unit costs varied by about 25%, km per habitation by about 40%, input data by their usual year-to-year movement, and target weights drawn at random. Confidence is the share of plans giving the district at least half the recommended amount. It covers these uncertainties only, not delivery risk.

**Suspect values.** Hassan, Chitradurga, Vijayapura and Vijayanagara are printed with 0 industrial estates in 2024-25 after 2 to 7 before; the last positive figure is used. Koppal's internet figure is estimated (section 3). Recommendations resting on these are marked "check data", and half of the confidence runs use the printed value instead.

## 10. Known limitations

- **Small sample.** 184 district-years.
- **Association, not cause.** The fixed-effects model finds no clear within-district link between the scores and income.
- **Thin healthcare data.** Healthcare indicators cover immunisation only; the reports have no district budget or spending data.
- **Old boundaries.** The map uses 2011 boundaries.
- **OCR errors.** Some may remain in cells that the state-total check cannot test, for example columns with no printed total.
- **Unverified total.** Public bank branches in 2019-20 add up to 6,095 against a printed 6,307; the difference could not be traced to a district.
