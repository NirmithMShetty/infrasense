"""The project report: a plain academic document that flows over as many pages as it needs."""
from common import COSTS, MODELS, RAW, USED, facts, index_map, ordinal, plan_rows, shell, top_features
from data import LABEL, PARAM
from parts import G, RUST, TIER, bars, diverge, flow, lines, ranges, scatter, system, table

PAPER = """@page{size:A4;margin:20mm 20mm 18mm}body{font:11.2pt/1.42 "Times New Roman",Times,serif;color:#111;background:#fff}
h1,h2,h3,.sub,figcaption,caption,figure{font-family:Arial,sans-serif}h1{font-size:20pt;text-align:center;margin:6mm 0 2mm}.sub{text-align:center;font-size:11pt;margin-bottom:3mm}.by{text-align:center!important;font:9.5pt Arial;color:#555;margin-bottom:7mm!important}
h2{font-size:13.5pt;margin:7mm 0 2.5mm;break-after:avoid}h3{font-size:11pt;margin:4.5mm 0 1.5mm;break-after:avoid}body>p{text-align:justify;margin:0 0 2.6mm;orphans:3;widows:3}ul{margin:0 0 3mm;padding-left:6mm}li{margin-bottom:1mm}
figure{margin:4mm 0 5mm;break-inside:avoid}figcaption,caption{font-size:9pt;text-align:center;color:#333;margin-top:2mm}caption{caption-side:top;margin:0 0 2mm;font-weight:700;break-after:avoid}
table{margin:3mm 0 5mm;font:9pt/1.35 Arial,sans-serif}table.keep{break-inside:avoid}tr{break-inside:avoid}td,th{border-bottom:1px solid #ccc;padding:1.3mm 2mm;text-align:left;vertical-align:top}th{border-bottom:1.5px solid #333;border-top:1.5px solid #333}td.n,th.n{text-align:right}thead{display:table-header-group}
.two{display:grid;grid-template-columns:1fr 1fr;gap:6mm}.shot{width:100%;border:1px solid #ccc;display:block}pre{font:9pt/1.5 Consolas,monospace;background:#f4f4f4;padding:3mm 4mm;margin:2mm 0 4mm;break-inside:avoid}.ref p{text-indent:-6mm;padding-left:6mm;font-size:10pt;margin-bottom:1.5mm}"""


def report(D):
    F, S, kpi, sim, sc = facts(D), D["sdg"], D["kpi"], D["sim"], D["score"]
    R, now = D["sens"], D["now"]
    order, years = list(now.itertuples()), list(D["corr"])
    count = {"t": 0, "f": 0}

    def tab(cap, head, rows, num=()):
        count["t"] += 1
        return table(head, rows, cls="keep" if len(rows) < 16 else "", num=num, caption=f"Table {count['t']}. {cap}")

    def fig(body, cap, width=100):
        count["f"] += 1
        return f'<figure><div style="width:{width}%;margin:auto">{body}</div><figcaption>Figure {count["f"]}. {cap}</figcaption></figure>'

    def drivers(d):
        v = D["shap"].loc[d]
        return diverge([(LABEL[k], x) for k, x in v.reindex(v.abs().sort_values(ascending=False).index)[:6].items()])
    ra, bu = D["shap"].loc["Raichur"], D["shap"].loc["Bengaluru Urban"]
    t1, low = now[now.tier.str.startswith("Tier 1")], now.iloc[::-1].reset_index(drop=True)
    kr, br = R.loc["Kodagu"], R.loc["Bengaluru Urban"]
    allbars = bars([(r.district, r.development_index, TIER[int(r.tier[5]) - 1]) for r in order], label_w=110, w=360, row=17, right=34)
    spans = ranges([(r.rank_in_year, R.loc[r.district].rank_p05, R.loc[r.district].rank_p95) for r in order])
    big = [f"{d} ({D['err'].b[d]:.0f}%)" for d in F["big"]]
    tcol = [(t["id"], t["label"]) for t in D["sdgj"]["targets"]]
    all_rows = list(S.itertuples())
    score_rows = [[r.rank, r.district, f"<b>{r.sdg9:.1f}</b>"] + [f"{S.loc[r.Index, a]:.0f}" for a, _ in tcol] for r in all_rows[:5] + all_rows[-5:]]
    model_rows = [("No-change baseline", f"{sc['no_change_baseline', 'a'].r2_relative:.3f}", f"{F['base']:.1f}%", "n/a", "n/a")]
    model_rows += [(n, f"{sc[m, 'a'].r2_relative:.3f}", f"{sc[m, 'a'].mape_pct:.1f}%", f"{sc[m, 'b'].r2_relative:.3f}", f"{sc[m, 'b'].mape_pct:.1f}%") for m, n in MODELS]

    body = f"""<h1>InfraSense</h1><p class="sub">A Machine Learning System for Measuring, Explaining and Planning District Development in Karnataka</p><p class="by">Project report · December 2026</p>
<p><b>Abstract.</b> InfraSense converts six editions of the Karnataka government's statistical yearbook, <i>Karnataka at a Glance</i> (2018-19 to 2024-25), into a district-by-year dataset of 184 rows and 139 indicators, and uses it to measure, explain and plan development across the state's 31 districts. Thirty-six normalised indicators across nine parameters form a District Development Index from 0 to 100, which is grouped into four development tiers. A gradient boosting model of per-capita income predicts the two most recent years with a mean error of {F['a']:.1f}%, although assuming no change in each district's position does better ({F['base']:.1f}%); SHAP explanations show which indicators go with income. An investment planner for Sustainable Development Goal 9 splits a state budget between districts, guarantees a share to lagging ones, and attaches a confidence figure and the source page to every recommendation. The results are delivered through an interactive dashboard in English and Kannada, a REST API and a relational database.</p>

<h2>1. Introduction</h2>
<p>Districts are the main unit through which Karnataka plans, budgets and delivers public services, and development across them is uneven: the north-eastern districts of Kalyana Karnataka have long lagged the coastal and southern districts. Deciding where to invest, and in what, requires measures of development that are comparable across districts, repeatable every year and transparent enough to be trusted. The state's yearbook contains the necessary statistics, but as hundreds of pages of separate tables that are hard to compare.</p>
<p>The objectives of the project are:</p>
<ul><li>build a clean, validated district-by-year dataset from the yearbooks;</li><li>combine the indicators into one development score per district per year, grouped into tiers;</li><li>use machine learning to check the score against income and explain what drives it;</li><li>test how robust the ranking is to the choices behind it;</li><li>plan state spending on SDG 9 (industry, innovation and infrastructure) fairly and with visible evidence; and</li><li>deliver the results through an interactive dashboard, an API and a database that planners can use.</li></ul>

<h2>2. Dataset</h2>
<p>The dataset has one row per district per year. It covers 30 districts in the first two editions and 31 from 2021-22, when Vijayanagara was formed, giving 184 district-years in total.</p>
{tab("Summary of the dataset", ["Item", "Detail"], [("Source", "Karnataka at a Glance, Directorate of Economics and Statistics, Government of Karnataka"), ("Editions", "2018-19, 2019-20, 2021-22, 2022-23, 2023-24, 2024-25 (2020-21 not available)"), ("Districts", "30 (2018-19, 2019-20); 31 from 2021-22"), ("Rows", "184 district-years (2 × 30 + 4 × 31)"), ("Indicators", "139 raw indicators in nine parameter files; 36 used in the model"), ("Target variable", "Per-capita income at current prices (kept out of the index)"), ("Files", "Nine parameter CSV files, a combined file, a data dictionary and quality-check files")])}
{tab("Raw and model indicators per parameter", ["Parameter", "Raw", "Used", "Model indicators"], [(PARAM[p], RAW[p], len(USED[p]), "; ".join(USED[p])) for p in PARAM] + [("<b>Total</b>", f"<b>{sum(RAW.values())}</b>", f"<b>{sum(map(len, USED.values()))}</b>", "")], (1, 2))}

<h2>3. System Architecture</h2>
<p>The project runs in three stages (Figure 1). Stage 1 builds the dataset from the yearbooks. Stage 2 computes the features, the development index, the income model and the robustness analyses. Stage 3 delivers the results through the dashboard, the SDG 9 planner, the REST API and the database.</p>
{fig(system(), "System architecture of InfraSense", 74)}

<h2>4. Methodology</h2>
<h3>4.1 Data preparation</h3>
<p>The first two editions are text PDFs; the other four are scans read with optical character recognition. Every district table prints a state total, so each extracted column was checked by comparing the sum of the districts with that total. Cells that had been filled or blanked during cleaning were then read again from the page images, whole columns at a time. This also found columns that had been taken from the wrong place, such as milk and egg production in every edition. All {D['fixes']} corrections are logged.</p>
<p>After cleaning, 98% of count columns agree with the printed totals to within 1%. In a random audit of 30 cells, 25 could be located on their page and all 25 matched. The yearbook itself also contains errors: {D['odd']} of 6,616 indicator values cannot be right, for example a roughly tenfold jump in Belagavi's mobile connections for a single year. They stay in the data files, but the model treats them as missing.</p>
<h3>4.2 Feature construction</h3>
<p>Raw counts mostly reflect district size, so each count is converted to a comparable rate: per 1,000 or per lakh people (using the yearbook's projected population for that year), per 100 km² for roads and railways, or as a share. This produces the 36 model indicators in Table 2. Three indicators were excluded because a higher value does not clearly indicate development: MGNREGA work-days, family-planning operations and normal rainfall. Remaining gaps are filled from the district's own other years, scaled to that year's state median.</p>
<h3>4.3 District Development Index</h3>
<p>Within each year, every indicator is scaled from 0 to 100 between the 5th and 95th percentile of districts. Capping at these percentiles stops one extreme district, usually Bengaluru Urban, from squeezing the others together. For the pupil-teacher ratio the scale is reversed. Each parameter score is the mean of its indicators, and the index is the weighted mean of the nine parameter scores, with equal weights by default:</p>
<pre>score = 100 × (min(max(x, P5), P95) − P5) / (P95 − P5)
index = Σ(w × S) / Σw</pre>
<p>Because scaling is done within each year, the index is relative: it shows a district's position among the others in that year.</p>
{fig(flow([("Raw count", "e.g. schools"), ("Rate", "per person / area"), ("0-100 score", "5th-95th pct"), ("9 parameter scores", "average"), ("Index", "weighted mean"), ("4 tiers", "k-means")], 4), "Steps from a raw count to the development index and tiers")}
<h3>4.4 Development tiers</h3>
<p>Districts are grouped into four tiers with one-dimensional k-means clustering of the index, which finds the natural breaks between groups. The breaks fall at index values of {F['cuts']}, giving Tier 1 (most developed) to Tier 4 (least developed).</p>
<h3>4.5 Income model</h3>
<p>Per-capita income is not part of the index, so it serves as an independent check. The target is the logarithm of a district's income minus that year's state average, which removes the effect of inflation. Three regression models were compared: ridge regression, a random forest of 500 trees, and gradient boosting with 400 shallow trees. Each was tested in two ways: a time holdout, training on 2018-19 to 2022-23 and predicting 2023-24 and 2024-25; and an unseen-district test, in which districts are hidden from training in five rounds and then predicted. The model with the lowest error on unseen districts is saved. The time holdout is also compared with a baseline that uses no indicators: each district keeps its 2022-23 income relative to the state average.</p>
<h3>4.6 Explainability</h3>
<p>Permutation importance measures how much accuracy drops when each indicator is shuffled, ranking the indicators that matter most across the state. SHAP (Shapley additive explanations) breaks each district's income estimate into the contribution of every indicator, showing what pushes it above or below the state average.</p>
<h3>4.7 Robustness analyses</h3>
<ul><li><b>Data-driven weights (PCA):</b> principal component analysis of the nine parameter scores gives weights based on the main pattern in the data.</li><li><b>Rank sensitivity:</b> districts are re-ranked under 3,000 random weightings to find each district's 5th-95th percentile rank.</li><li><b>Spatial clustering (Moran's I):</b> tests whether neighbouring districts have similar scores, using district boundaries and 999 random permutations.</li><li><b>Within-district test (fixed effects):</b> a regression with district and year effects asks whether a district's own scores rising goes with its income rising.</li><li><b>Forecasting:</b> three simple methods are back-tested on the last two years; the most accurate projects scores to 2026-27.</li></ul>
<h3>4.8 SDG 9 score and investment planner</h3>
<p>Twelve 2024-25 indicators are grouped under five SDG 9 targets (Table 3). Each is scaled from the lowest district to the 95th percentile and averaged within its target; the five targets are then averaged. Target 9.4, on cleaner industry, has no district data in the tables used.</p>
{tab("Indicators behind the SDG 9 score", ["Target", "Covers", "Indicators"], [("9.1", "Roads and rail", "Habitations with an all-weather road; paved share of rural roads; highway density; railway density"), ("9.2", "Industry", "Factories; factory workers; industrial estates"), ("9.3", "Small firms and finance", "Small-scale units; Mudra loans"), ("9.5", "Innovation", "Engineering students, as a stand-in"), ("9.c", "Internet and phones", "Internet and mobile connections")])}
<p>The planner funds three kinds of work for which a published unit cost exists (Table 4). It looks for the split of the budget with the greatest total gain per resident, subject to the budget, a maximum share for each kind of work, and a share guaranteed to the ten lowest-scoring districts. Gains at the bottom of an indicator's scale count for more than gains near the top, and road gains count rural residents only. Industrial estates are funded as whole units. Bengaluru Urban, which already scores highest, is left out by default.</p>
{tab("Unit costs used by the planner", ["Work", "Cost", "Basis"], COSTS + [("Road per habitation connected", "1.4 km", "About the middle district's figure in yearbook table 9.3b (PMGSY)")])}
<p>Confidence is measured by remaking the plan 400 times with unit costs, data and target weights changed at random. It is the share of those plans that still give a district at least half the recommended amount. Against an exact integer solver on 60 random settings, the planner reached 99.9% of the best possible value at the median and 99.0% at worst.</p>

<h2>5. Results</h2>
<h3>5.1 District development in 2024-25</h3>
<p>{", ".join(f"{r.district} ({r.development_index:.1f})" for r in t1.iloc[:-1].itertuples())} and {t1.district.iloc[-1]} ({t1.development_index.iloc[-1]:.1f}) form Tier 1. The lowest scores are in {low.district[0]} ({low.development_index[0]:.1f}), {low.district[1]} ({low.development_index[1]:.1f}) and {low.district[2]} ({low.development_index[2]:.1f}). The four tiers contain {F['tiers'][0]}, {F['tiers'][1]}, {F['tiers'][2]} and {F['tiers'][3]} districts, and all seven districts of Kalyana Karnataka rank in the bottom ten (Figures 3 and 4).</p>
{fig(index_map(D, "Index 2024-25"), "District Development Index, 2024-25 (darker is more developed)", 33)}
{fig(f'<div class="two" style="gap:2mm">{allbars}{spans}</div>', "Index by district, 2024-25 (left, coloured by tier) and rank range under 3,000 random weightings (right; the dot is the rank with equal weights)")}
<p>Kodagu ranks first because of its high per-person access to schools, post offices, police stations and bank branches, and its high literacy. Bengaluru Urban ranks {ordinal(F['rank']['Bengaluru Urban'])}: its facilities serve a projected population of 16.5 million, so coverage per person looks thin, even though its income is the highest in the state. With data-driven weights it ranks {ordinal(D['pca_rank']['Bengaluru Urban'])}.</p>
<h3>5.2 Validity of the index</h3>
<p>Although income is not part of the index, the two have a Spearman rank correlation of {F['corr'].replace("-", " to ")} across the six editions (Figure 5), so the index tracks prosperity closely. Development is also strongly clustered in space: Moran's I is between {F['moran'].replace("-", " and ")} in every year (p = 0.001), with the coast and Malnad forming a high cluster and Kalyana Karnataka a low one.</p>
{fig(lines([("Income correlation", list(D["corr"].values()), G), ("Moran's I", [D["moran"][y] for y in years], RUST)], years, .5, 1.0), "Index-income rank correlation and Moran's I by edition", 88)}
<h3>5.3 Income model accuracy</h3>
{tab("Income model performance", ["Model", "Next two years: R²", "Next two years: mean error", "Unseen districts: R²", "Unseen districts: mean error"], model_rows, (1, 2, 3, 4))}
<p>Gradient boosting predicts the two latest years within {F['a']:.1f}% on average and explains {F['r2'] * 100:.0f}% of the differences between districts (Figure 6). The no-change baseline does better, at {F['base']:.1f}%, because income rankings barely move in two years. The model is therefore not a better forecaster; it is used to show which indicators go with income.</p>
<p>Accuracy is lower for districts the model has never seen: {F['b']:.1f}% on average, and {F['mb']:.1f}% for the middle district. This is expected: there are only 31 districts, so few examples to learn from, and a few are unlike any other. {", ".join(big[:-1])} and {big[-1]} account for much of this error. The main drivers of income, such as Bengaluru's IT industry or Kodagu's plantations, are also not among the yearbook indicators.</p>
{fig(scatter([(r.actual / 1e5, r.pred / 1e5) for r in D["pts"].itertuples()]), "Actual and predicted per-capita income, 2023-24 and 2024-25. Points on the dashed line are exact.", 50)}
<h3>5.4 What goes with income</h3>
<p>Female literacy, bank branches per lakh people and the literacy rate are the most important indicators (Figure 7). SHAP shows how the same indicators act differently by district: for Raichur, low bank-branch density lowers the estimate by {abs(ra.bank_branches_per_lakh):.1f}% and low female literacy by {abs(ra.female_literacy_2011):.1f}%, while for Bengaluru Urban female literacy and literacy raise it by {bu.female_literacy_2011:.0f}% and {bu.literacy_rate_2011:.0f}% (Figure 8).</p>
{fig(top_features(D, 10), "Top ten indicators by permutation importance", 56)}
{fig(f'<div class="two"><div><b style="font-size:9pt">Raichur</b>{drivers("Raichur")}</div><div><b style="font-size:9pt">Bengaluru Urban</b>{drivers("Bengaluru Urban")}</div></div>', "SHAP explanations for Raichur and Bengaluru Urban, 2024-25: effect of each indicator on the income estimate")}
<h3>5.5 Weights, sensitivity and forecasts</h3>
{tab("Equal and data-driven weights", ["Parameter", "Equal weight", "Data-driven (PCA) weight"], [(PARAM[p], "11%", f"{w * 100:.0f}%") for p, w in D["pca"].items()], (1, 2))}
<p>The first principal component explains {F['pca']}% of the variation in the nine scores. It favours human capital, digital connectivity, industry, energy and education, and gives agriculture and healthcare zero weight because rural districts often lead on them. Under 3,000 random weightings Kodagu stays between {ordinal(kr.rank_p05)} and {ordinal(kr.rank_p95)}, while Bengaluru Urban ranges from {ordinal(br.rank_p05)} to {ordinal(br.rank_p95)}. In the forecast back-test, carrying the latest score forward was most accurate (error {F['mae']:.1f} points), so forecasts to 2026-27 are flat with an 80% band. The within-district fixed-effects test found no parameter with a statistically clear link to income over the six editions, so the simulator's income changes are presented as associations rather than predicted effects.</p>
<h3>5.6 SDG 9 scores and the recommended plan</h3>
{tab("SDG 9 scores, 2024-25: five highest and five lowest districts", ["Rank", "District", "SDG 9"] + [f"{a} {b}" for a, b in tcol], score_rows, range(2, 8))}
<p>The SDG 9 ranking differs from the development index because it covers only industry, innovation and infrastructure: {S.district.iloc[0]} leads instead of Kodagu. Yadgir is last on both.</p>
<p>With a budget of ₹1,000 crore, half of it guaranteed to the ten lagging districts and no kind of work above 40%, the plan adds {kpi[0].lstrip("+")} points to the state's average score, {kpi[1]} than an equal split. It sends {kpi[2]} of the money to the lagging districts, which hold 27% of the people. They would receive the same share without any guarantee, because the first improvements count for most. Guaranteeing them the whole budget would cost 20% of the total gain at ₹1,000 crore, but only about 1% at ₹5,000 crore, when most districts' needs are being met anyway.</p>
{tab("The five districts that receive the most in the ₹1,000 crore plan", ["District", "Work", "₹ crore", "Confidence"], plan_rows(D, 5), (2, 3))}
<p>* The yearbook value behind the recommendation looks wrong, so it should be checked before funding. For example, Vijayapura is printed with no industrial estates in 2024-25 after five the year before; the earlier figure is used.</p>
{fig('<img class="shot" src="district.jpg">', "Planner evidence for Yadgir: scores before and after the plan, and the yearbook page with the district's row highlighted", 84)}

<h2>6. Interactive Dashboard</h2>
<p>The dashboard recomputes scores in the browser, so every change shows instantly. It and the SDG 9 planner are available in English and Kannada. Table 9 lists the components.</p>
{tab("Dashboard components", ["Component", "What it shows or does"], [("Heat map and timeline", "Districts coloured by the index or any parameter; a play button steps through the years"), ("Ranking", "Every district's score, with its rank range under other weightings"), ("Weights", "Nine sliders, with presets for equal and data-driven weights"), ("District profile", "Nine scores against the state median, trend with forecast band, SHAP income drivers"), ("Compare", "A district against another district, the state median or the Tier 1 average"), ("Suggestions", "The six indicators that would add the most points if raised to the state's top quarter"), ("What-if simulator", "Change any indicator and see the new index, rank, tier and estimated income"), ("Budget planner", "Spends one district's budget on the items that add the most index points per rupee"), ("SDG 9 planner", "Splits a state budget between districts, with a guarantee, confidence and evidence"), ("Findings", "Summary cards from the analyses"), ("Downloads", "Year data and the SDG 9 plan as CSV; a one-page district report as PDF")])}
{fig('<img class="shot" src="map.jpg">', "Dashboard: heat map and ranking", 78)}
{fig('<div style="display:grid;grid-template-columns:2.6fr 1fr;align-items:start;gap:3mm"><img class="shot" src="suggest.jpg"><img class="shot" src="sim.jpg"></div>', "Dashboard: suggestions and what-if simulator for Yadgir")}
{fig('<img class="shot" src="planner.jpg">', "SDG 9 investment planner: budget, guarantee and result", 78)}
<p>The simulator rescales the changed indicator with that year's bounds, recomputes the district's scores and index while all other districts stay fixed, re-ranks it, and estimates the income change with the ridge model. Applying all six suggestions for Yadgir lifts its index from {sim['before'][0]} to {sim['after'][0]} and its rank from {ordinal(sim['before'][1])} to {ordinal(sim['after'][1])}. The budget planner repeatedly buys the item that adds the most index points per rupee until the budget runs out. Its unit costs are illustrative and can be edited.</p>

<h2>7. API, Database and Deployment</h2>
{tab("REST API endpoints (FastAPI)", ["Method", "Endpoint", "Returns"], [("GET", "/years, /districts", "Lists of years and districts"), ("GET", "/index?year=2024-25", "Every district's index, nine scores, rank and tier"), ("GET", "/district/{name}", "One district's scores, indicators and income"), ("POST", "/simulate", "Index, rank and tier before and after a change, and the income change"), ("GET", "/sdg9", "SDG 9 score and targets of every district"), ("POST", "/sdg9/plan", "Spending per district and work for a budget, and the points gained"), ("POST", "/predict-income", "Estimated per-capita income for given indicator values")])}
<p>The PostgreSQL database stores five tables: districts, indicators, observations (with a flag for corrected values), model runs and development scores; without a database server the loader uses SQLite. An update script adds a new yearbook edition by rerunning data preparation, training and the dashboard export. Thirty automated tests check the data totals, the index, model accuracy, the SDG 9 planner, the API and the database. GitHub Actions is set up to run the tests on every push and to publish the dashboard to GitHub Pages.</p>

<h2>8. Project Structure and Usage</h2>
{tab("Project structure", ["Folder or file", "Contents"], [("data/", "Parameter CSV files, combined file, data dictionary, quality-check files, district boundaries"), ("src/", "features.py, index.py, models.py, analysis.py, sdg9.py"), ("main.py", "Runs the full modelling pipeline"), ("models/, outputs/", "Saved models; all results as CSV and JSON"), ("dashboard/", "Dashboard, SDG 9 planner, their data files and the evidence pages"), ("api/, db/", "REST API, database schema and loader"), ("pipeline/", "Data preparation code and update script"), ("reports/", "Builds this report and the other two PDFs from the results"), ("tests/, notebooks/", "30 automated tests; step-by-step walkthrough notebook")])}
<pre>pip install -r requirements.txt
python main.py
python export_dashboard.py
python export_sdg9.py
python -m pytest -q tests
python reports/build.py
cd dashboard && python -m http.server 8000
uvicorn api.main:app --reload</pre>

<h2>9. Limitations</h2>
<ul><li>184 district-years is a small dataset. Results show association, not cause and effect.</li><li>Phone and internet counts cannot cover every operator, so they compare districts but do not measure use.</li><li>Healthcare is the thinnest parameter: the consistent district tables cover immunisation, not hospitals or doctors.</li><li>The SDG 9 road and broadband unit costs come from press reports of government programmes. The broadband cost assumes fibre already reaches the village, and the estate cost may not include land.</li><li>Planner confidence covers uncertainty in costs, data and weights, not land, terrain, upkeep or delays.</li><li>Innovation is measured only by engineering students, and target 9.4 is missing.</li><li>The map uses 2011 boundaries, so Vijayanagara is drawn inside Ballari.</li></ul>

<h2>10. Conclusion and Future Work</h2>
<p>InfraSense turns the official yearbooks into a validated district dataset and an explainable, interactive tool for planners. The District Development Index agrees closely with per-capita income without containing it, identifies a stable regional divide between Kalyana Karnataka and the rest of the state, and stays interpretable through rank ranges and SHAP explanations. The SDG 9 planner goes one step further: it turns the measurements into a budget that favours lagging districts, says how firm each recommendation is, and shows the page it rests on.</p>
<p>Future work includes adding the 2020-21 edition and new editions through the update script, using current district boundaries for the map, adding hospital, doctor and district spending data, replacing the assumed unit costs with official rates, and extending the analysis to taluk level to give the models more examples to learn from.</p>

<h2>References</h2>
<div class="ref"><p>Directorate of Economics and Statistics, Government of Karnataka, <i>Karnataka at a Glance</i>, editions 2018-19 to 2024-25.</p><p>United Nations, <i>Sustainable Development Goal 9: Industry, Innovation and Infrastructure</i>, targets and indicators.</p><p>OECD and JRC, <i>Handbook on Constructing Composite Indicators: Methodology and User Guide</i>. OECD Publishing, 2008.</p><p>L. Breiman, "Random forests," <i>Machine Learning</i>, vol. 45, no. 1, pp. 5-32, 2001.</p><p>J. H. Friedman, "Greedy function approximation: A gradient boosting machine," <i>Annals of Statistics</i>, vol. 29, no. 5, 2001.</p><p>S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in <i>Proc. NIPS</i>, 2017.</p><p>P. A. P. Moran, "Notes on continuous stochastic phenomena," <i>Biometrika</i>, vol. 37, pp. 17-23, 1950.</p><p>F. Pedregosa et al., "Scikit-learn: Machine learning in Python," <i>JMLR</i>, vol. 12, pp. 2825-2830, 2011.</p><p>PTI, report on the Pragati Patha loan agreement, ThePrint, 16 December 2026 (road unit cost).</p><p>Industry Odisha, report on the BharatNet per-connection subsidy, 26 October 2026 (broadband unit cost).</p><p>Karnataka State Small Industries Development Corporation, tenders for new industrial estates at Kanagala and Budihal, 2024 (industrial estate unit cost).</p><p>Ministry of MSME, <i>New Guidelines of MSE-CDP</i>, 24 May 2022 (grant ceiling for new estates).</p></div>"""
    assert S.district.iloc[-1] == F["last"] == "Yadgir" and S.district.iloc[0] != "Kodagu"
    return shell("InfraSense - Project Report", PAPER, body)
