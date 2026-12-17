"""The two designed PDFs: project summary (6 pages) and model accuracy (2 pages)."""
from common import COSTS, RAW, USED, facts, index_map, model_cols, ordinal, plan_rows, shell, top_features, weights_chart
from data import KK, PARAM
from parts import G, RUST, SAGE, TAN, TIER, flow, kmap, legend_ramp, pair_bars, system, table

TIERS = ["Most developed", "Developing", "Lagging", "Least developed"]
FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Instrument+Sans:wght@400;500;600;700&family=Instrument+Serif&display=swap">'
PAGES = """@page{size:A4;margin:0}body{font:12.5px/1.42 "Instrument Sans",Arial,sans-serif;color:#1c2624;background:#f7f4eb}
.page{width:210mm;height:296.9mm;padding:10mm 14mm 8mm;background:#f7f4eb;display:flex;flex-direction:column;break-after:page;overflow:hidden}.page:last-child{break-after:auto}
.top,.foot,.mono{font-family:"IBM Plex Mono",Consolas,monospace;font-size:9px;color:#69716e}.top{display:flex;justify-content:space-between;border-bottom:1px solid #e2dcc6;padding-bottom:6px;text-transform:uppercase}
.foot{border-top:1px solid #e2dcc6;padding-top:7px;margin-top:8px}.body{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;gap:12px;padding-top:12px}.body>*{flex:none}
h1{font:400 40px/1.05 "Instrument Serif",Georgia,serif;margin:0}.lede{font-size:14px;line-height:1.4}.small{font-size:11px;color:#5b6461}
h2{font:500 10.5px "IBM Plex Mono",Consolas,monospace;text-transform:uppercase;margin:4px 0 0;display:flex;align-items:center;gap:14px}h2 i{font-style:normal;color:#1f6f63}h2:after{content:"";flex:1;border-top:1px solid #cfcab9}
h3{font-size:12.5px;margin:0 0 4px}.nums{display:flex;justify-content:space-between;gap:10px}.nums div{font:9px/1.35 "IBM Plex Mono",monospace;color:#69716e;max-width:130px}.nums b{display:block;font:400 37px/1 "Instrument Serif",Georgia,serif;color:#1c2624;margin-bottom:5px}.nums .g b{color:#1f6f63}.nums .r b{color:#b5522f}
.cols{display:grid;gap:12px}.c2{grid-template-columns:1fr 1fr}.c3{grid-template-columns:1fr 1fr 1fr}.c4{grid-template-columns:repeat(4,1fr)}.c5{grid-template-columns:repeat(5,1fr)}
.card{background:#fcfbf6;border:1px solid #cfcab9;border-radius:5px;padding:9px 12px}.card.bar{border-left:3px solid #1f6f63}.card p{font-size:11px;color:#5b6461}.tint{background:#dceae5;border-radius:5px;padding:10px 14px;font-size:12px}
td,th{padding:4px 6px 4px 0;border-bottom:1px solid #e2dcc6;font-size:11px;vertical-align:top;text-align:left}th{font:500 9px "IBM Plex Mono",monospace;color:#69716e;text-transform:uppercase;border-color:#69716e}td.n,th.n{text-align:right}.res td:last-child{color:#1f6f63}
.shot{width:100%;border:1px solid #cfcab9;display:block;margin-bottom:4px}.ddi{display:grid;grid-template-columns:18px 112px 1fr;gap:0 6px;font-size:11px;align-items:center;line-height:17px}.ddi i{display:inline-block;height:10px;margin-right:6px;vertical-align:-1px}.ddi em{font-style:normal;color:#69716e}"""


def pager(name, pages):
    def page(i, title, lede, body, foot):
        return (f'<section class="page"><div class="top"><span>InfraSense &nbsp;·&nbsp; {name}</span><span>{i} / {pages}</span></div>'
                f'<div class="body"><h1>{title}</h1><p class="lede">{lede}</p>{body}</div><div class="foot">{foot}</div></section>')
    return page


def h(n, t):
    return f"<h2><i>0{n}</i>{t}</h2>"


def nums(items, width=130):
    """items: (big number, caption, class)"""
    return '<div class="nums">' + "".join(f'<div class="{c}" style="max-width:{width}px"><b>{a}</b>{b}</div>' for a, b, c in items) + "</div>"


def cards(items, cls="c2", bar=True):
    return f'<div class="cols {cls}">' + "".join(f'<div class="card{" bar" if bar else ""}"><h3>{a}</h3><p>{b}</p></div>' for a, b in items) + "</div>"


def key(items, style=""):
    return f'<div class="key" style="{style}">' + "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, t in items) + "</div>"


def summary(D):
    F, now, S, kpi, sim = facts(D), D["now"], D["sdg"], D["kpi"], D["sim"]
    page = pager("Project summary", 6)
    hi, lo = F["ind"].iloc[0], F["ind"].iloc[-1]

    p1 = page(1, "InfraSense", "A machine-learning system that measures how developed each of Karnataka's 31 districts is, explains why, and helps plan what would lift them. It turns the state's statistical yearbooks into one score per district per year and delivers it through an interactive dashboard.",
              nums([(6, "yearbook editions", ""), (31, "districts", ""), (184, "district-years", ""), (139, "raw indicators", ""), (36, "model features", ""), (9, "parameters", "g")])
              + h(1, "The system at a glance")
              + f'<div class="cols" style="grid-template-columns:270px 1fr;gap:24px;align-items:center"><div>{index_map(D)}<p class="small">Darker districts are more developed. {F["top"]} leads with {hi:.1f}; {F["last"]} is last with {lo:.1f}. The 2011 map draws Vijayanagara inside Ballari.</p></div>{system()}</div>'
              + h(2, "Four questions the project answers")
              + cards([("How developed is each district?", "A 0-100 District Development Index from 36 indicators across nine parameters, with four development tiers."),
                       ("Why does it score that way?", "Nine parameter scores against the state median, and SHAP explanations of what drives each income estimate."),
                       ("What would lift it?", "Suggestions, a what-if simulator and a budget planner that show the new score, rank, tier and estimated income."),
                       ("How should the state spend on SDG 9?", "A planner that splits a budget between districts, guarantees a share to lagging ones and shows the evidence for each choice.")]),
              "Source: Karnataka at a Glance 2018-19 to 2024-25, Directorate of Economics and Statistics, Govt. of Karnataka (no 2020-21 edition)")

    src = [("Source", "Karnataka at a Glance, Directorate of Economics and Statistics, Government of Karnataka"), ("Editions", "2018-19, 2019-20, 2021-22, 2022-23, 2023-24, 2024-25"),
           ("Districts", "30 in the first two editions; 31 from 2021-22 (Vijayanagara)"), ("Rows", "184 district-years (2 × 30 + 4 × 31)"), ("Indicators", "139 raw indicators in nine files; 36 used in the model"),
           ("Target", "Per-capita income, kept out of the index as an independent check")]
    params = "".join(f'<div class="card"><h3>{PARAM[p]}</h3><div class="mono" style="color:{G};margin-bottom:5px">{RAW[p]} raw → {len(USED[p])} used</div>' + "".join(f"<p>{x}</p>" for x in USED[p]) + "</div>" for p in PARAM)
    p2 = page(2, "The dataset", "One row per district per year, built from the state government's official statistical yearbook. The model uses 36 indicators grouped into nine development parameters.",
              "<table>" + "".join(f'<tr><td class="mono" style="width:100px;color:{G}">{a.upper()}</td><td>{b}</td></tr>' for a, b in src) + "</table>"
              + h(1, "Nine parameters, 36 model indicators") + f'<div class="cols c3" style="gap:10px">{params}</div>'
              + '<p class="small">Counts are converted before scoring: per person (using each year\'s projected population), per 100 km² for roads and railways, or as shares. Census 2011 indicators stay constant across years. Three indicators were left out because a higher value does not clearly mean more development: MGNREGA work-days, family-planning operations and normal rainfall.</p>'
              + h(2, "How the data were checked")
              + cards([("Against printed totals", "Each column's district sum is compared with the printed state total. 98% of count columns agree to within 1%."),
                       ("Against the page images", f"Doubtful cells were read again, whole columns at a time. All {D['fixes']} corrections are logged."),
                       ("Against common sense", f"{D['odd']} printed values cannot be right. They stay in the data files, but the model treats them as missing.")], "c3"),
              "Raw counts are the columns in each of the nine dataset files; 'used' are the model indicators built from them")

    rows = [f'<span class="mono">{r.rank_in_year}</span><span>{r.district}{" *" if r.district in KK else ""}</span><span><i style="width:{r.development_index / hi * 62:.0f}%;background:{TIER[int(r.tier[5]) - 1]}"></i><em>{r.development_index:.1f}</em></span>' for r in now.itertuples()]
    tiers = ('<div style="display:flex;height:22px;gap:2px;margin:6px 0 9px">'
             + "".join(f'<span style="flex:{n};background:{c};text-align:center;font-weight:600;font-size:11px;line-height:22px;color:{"#fff" if i in (0, 3) else "#1c2624"}">{n}</span>' for i, (n, c) in enumerate(zip(F["tiers"], TIER))) + "</div>"
             + "".join(f'<div class="small"><i style="display:inline-block;width:9px;height:9px;background:{c};margin-right:7px"></i>Tier {i + 1} · {t}</div>' for i, (t, c) in enumerate(zip(TIERS, TIER))))
    p3 = page(3, "Building the index", "Each indicator is scaled within its year, averaged into nine parameter scores, and combined into one District Development Index from 0 to 100. Districts are then grouped into four tiers.",
              h(1, "From raw count to development index")
              + flow([("Raw count", "e.g. 412 schools"), ("Rate", "per lakh people or per 100 km²"), ("0-100 score", "5th to 95th percentile, within year"), ("9 parameter scores", "average of its indicators"), ("Development index", "weighted mean of nine scores"), ("4 tiers", "k-means natural breaks")], 4)
              + '<p class="mono" style="color:#1c2624">score = 100 × (min(max(x, P5), P95) − P5) / (P95 − P5) &nbsp;&nbsp;&nbsp; index = Σ(w × S) / Σw</p>'
              + '<p class="small">P5 and P95 are the 5th and 95th percentiles of that indicator across districts in the same year, so one extreme district cannot squeeze the others together. For the pupil-teacher ratio the score is reversed. Because scaling is within each year, the index is relative: a flat score means a district kept pace with the rest.</p>'
              + h(2, "Equal versus data-driven weights")
              + f'<div class="cols" style="grid-template-columns:1.35fr 1fr;gap:22px"><div>{weights_chart(D)}{key([(TAN, "Equal"), (G, "Data-driven (PCA)")])}</div><div><p class="small" style="margin-bottom:12px">PCA finds the main pattern that separates districts. In Karnataka it is urban and economic, so human capital, digital connectivity and industry get the most weight. Agriculture and healthcare get zero because rural districts often lead on them.</p><span class="mono">DISTRICTS PER TIER, 2024-25</span>{tiers}</div></div>'
              + h(3, "District Development Index, 2024-25")
              + f'<div class="cols c2" style="gap:22px"><div class="ddi">{"".join(rows[:16])}</div><div class="ddi" style="align-content:start">{"".join(rows[16:])}</div></div>',
              "Bar colour = tier. * = Kalyana Karnataka district (all seven are in the bottom ten). Equal weights shown.")

    rc, st = D["shap"].loc["Raichur"].bank_branches_per_lakh, D["sens"].loc[F["top"]]
    methods = [("K-means (1-D)", "Groups districts into four development tiers", f"Tier breaks at {F['cuts']}"),
               ("Gradient boosting", "Predicts per-capita income (saved model)", f"{F['a']:.1f}% error on the next two years"),
               ("Random forest", "Second income model for comparison", f"{D['score']['random_forest', 'a'].mape_pct:.1f}% error"),
               ("Ridge regression", "Fast income estimate for the live simulator", f"{D['score']['ridge_regression', 'a'].mape_pct:.1f}% error"),
               ("Permutation importance", "Finds the indicators that matter most", "Female literacy, bank branches"),
               ("SHAP", "Explains each district's income estimate", f"Raichur: low bank density −{abs(rc):.1f}%"),
               ("PCA", "Data-driven weights for the nine parameters", f"Main pattern explains {F['pca']}%"),
               ("Random weightings", "Re-ranks districts under 3,000 weight sets", f"{F['top']} stays {ordinal(st.rank_p05)}-{ordinal(st.rank_p95)}"),
               ("Moran's I", "Do neighbouring districts score alike?", f"Yes: {F['moran']}, p = 0.001"),
               ("Fixed effects", "Does a district's own rise go with income?", "No clear link yet"),
               ("Forecast back-test", "Projects scores to 2026-27", f"Flat, error {F['mae']:.1f} points"),
               ("Linear programme", "Splits the SDG 9 budget between districts", "99.9% of the best possible (median)")]
    p4 = page(4, "Machine learning and analysis", "Machine learning checks whether the index reflects real prosperity, explains what drives it, and tests how much the ranking depends on the method's choices.",
              h(1, "How the income model is trained and used")
              + flow([("36 features", "and relative income"), ("Two tests", "next two years · unseen districts"), ("Three models", "ridge · forest · boosting"), ("Lowest error", "on unseen districts"), ("Saved model", "gradient boosting"), ("Explanations", "importance · SHAP")], 4)
              + h(2, "Accuracy and drivers")
              + f'<div class="cols c2" style="gap:24px"><div><span class="mono">MEAN ERROR IN PER-CAPITA INCOME (%)</span>{model_cols(D)}{key([(G, "next two years"), (TAN, "districts never seen")])}</div><div><span class="mono">MOST IMPORTANT INDICATORS (DROP IN ACCURACY WHEN SHUFFLED)</span>{top_features(D)}</div></div>'
              + f'<div class="tint">“No change” assumes each district keeps its last known position. Its error ({F["base"]:.1f}%) is lower than every model\'s, because income rankings barely move in two years. The model\'s value is in showing which indicators go with income, not in forecasting it.</div>'
              + h(3, "Every method used and what it found") + table(["Method", "What it does", "Result"], [(f"<b>{a}</b>", b, c) for a, b, c in methods], "res"),
              f"Income is measured relative to each year's state average. Index vs income rank correlation: {F['corr']} across the six editions.")

    tcol = [t["id"] for t in D["sdgj"]["targets"]]
    all_rows = list(S.itertuples())
    score_rows = [[r.rank, r.district, f"<b>{r.sdg9:.1f}</b>"] + [f"{S.loc[r.Index, t]:.0f}" for t in tcol] for r in all_rows[:5] + all_rows[-5:]]
    p5 = page(5, "The SDG 9 investment planner", "SDG 9 is about industry, innovation and infrastructure. The planner scores every district on it, then splits a state budget between rural roads, home broadband and industrial estates.",
              nums([(kpi[0], "points on the state's average score, from ₹1,000 crore", "g"), (kpi[1].replace(" more", ""), "more gain than splitting the money equally", ""), (kpi[2], "goes to the ten lagging districts, with 27% of the people", ""), ("400", "remade plans behind each confidence figure", "")], 155)
              + h(1, "From yearbook to spending plan")
              + flow([("12 indicators", "from 2024-25 tables"), ("SDG 9 score", "five targets, 0-100"), ("Limits", "budget · guarantee · cap"), ("Best split", "most gain per crore"), ("Confidence", "400 remade plans"), ("Evidence", "page and row shown")], 3)
              + f'<div class="cols" style="grid-template-columns:210px 1fr;gap:22px"><div>{h(2, "SDG 9 score")}<div style="padding:8px 14px 0">{kmap(D["map"], dict(zip(S.district, S.sdg9)))}{legend_ramp(round(S.sdg9.min()), "2024-25", round(S.sdg9.max()))}</div></div><div>{h(3, "Five highest and five lowest")}'
              + table(["#", "District", "SDG 9"] + tcol, score_rows, num=range(2, 8))
              + '<p class="small" style="margin-top:6px">9.1 roads and rail · 9.2 industry · 9.3 small firms and finance · 9.5 innovation · 9.c internet and phones</p></div></div>'
              + f'<div class="cols" style="grid-template-columns:1.3fr 1fr;gap:22px"><div>{h(4, "Districts receiving the most")}{table(["District", "Work", "₹ crore", "Confidence"], plan_rows(D, 3), num=(2, 3))}<p class="small" style="margin-top:5px">* The yearbook value behind it looks wrong: check before funding.</p></div><div>{h(5, "Unit costs assumed")}'
              + "".join(f'<p class="small" style="margin-top:8px"><b style="color:#1c2624">{a}: {b}.</b> {c}.</p>' for a, b, c in COSTS) + "</div></div>"
              + '<div class="tint"><b>Read with care.</b> The road and broadband costs come from press reports, and broadband assumes fibre already reaches the village. Confidence shows how firm a choice is, not whether a project will succeed. Target 9.4 (cleaner industry) is missing for lack of district data, and engineering students are a weak stand-in for innovation.</div>',
              "Checked against an exact solver on 60 random settings: 99.9% of the best possible value at the median, 99.0% at worst")

    disp = [("Heat map", "index or any parameter"), ("Timeline", "play 2018-19 to 2024-25"), ("Ranking", "with rank ranges"), ("Weights", "equal, PCA or custom"), ("District profile", "trend, forecast, drivers"),
            ("Compare", "district, median, Tier 1"), ("Suggestions", "biggest gains"), ("Simulator", "new score and rank"), ("Budget planner", "one district's budget"), ("Downloads", "CSV and PDF")]
    tiles = "".join(f'<div class="card" style="padding:8px 9px"><h3 style="font-size:11.5px;margin:0"><span class="mono" style="color:{G}">{i + 1:02d}</span> {a}</h3><p style="font-size:10px">{b}</p></div>' for i, (a, b) in enumerate(disp))
    p6 = page(6, "The dashboard and its outputs", "Results are delivered through an interactive dashboard in English and Kannada, a REST API and a database. The dashboard recomputes scores in the browser, so every change shows instantly.",
              '<div class="cols c2"><div><img class="shot" src="map.jpg"><span class="mono">Heat map and ranking with rank ranges</span></div><div><img class="shot" src="planner.jpg"><span class="mono">SDG 9 investment planner</span></div></div>'
              + h(1, "How the what-if simulator works")
              + flow([("Move a slider", "any indicator"), ("Rescale", "with that year's bounds"), ("Recompute", "nine scores + index"), ("Re-rank", "against fixed districts"), ("Show", "rank, tier, income")])
              + f'<p class="small">Example: applying all six suggestions for Yadgir lifts its index from {sim["before"][0]} to {sim["after"][0]} and its rank from {ordinal(sim["before"][1])} to {ordinal(sim["after"][1])}. The income change comes from the ridge model and is an association across districts, not a guaranteed effect.</p>'
              + h(2, "How the district budget planner works")
              + flow([("Enter budget", "₹ crore + unit costs"), ("Score every item", "points per rupee"), ("Buy the best item", "update the indicator"), ("Repeat", "until the money runs out"), ("Show the plan", "units, cost, rank")])
              + h(3, "What the dashboard displays") + f'<div class="cols c5" style="gap:9px">{tiles}</div>'
              + f'<div class="tint"><b>Key results.</b> {F["top"]} leads ({hi:.1f}) and {F["last"]} trails ({lo:.1f}). All seven Kalyana Karnataka districts rank in the bottom ten. The index agrees with per-capita income (rank correlation {F["corr"]}), and neighbouring districts score alike (Moran\'s I {F["moran"]}). On SDG 9, {S.district.iloc[0]} leads ({S.sdg9.iloc[0]:.1f}) and {S.district.iloc[-1]} trails ({S.sdg9.iloc[-1]:.1f}).</div>',
              "Code and data: github.com/NirmithMShetty/infrasense &nbsp;·&nbsp; API: FastAPI &nbsp;·&nbsp; Database: PostgreSQL / SQLite &nbsp;·&nbsp; 30 automated tests")
    return shell("InfraSense - Project Summary", PAGES, p1 + p2 + p3 + p4 + p5 + p6, FONTS)


def accuracy(D):
    F, e = facts(D), D["err"]
    page = pager("Model accuracy", 2)
    yrs = "".join(f'<span style="background:{TAN if i < 4 else SAGE};padding:5px 10px;border-radius:3px;font:9px IBM Plex Mono,monospace">{y}</span>' for i, y in enumerate(("18-19", "19-20", "21-22", "22-23", "23-24", "24-25")))
    dots = "".join(f'<i style="width:8px;height:8px;border-radius:50%;background:{SAGE if 5 <= i < 11 else TAN}"></i>' for i in range(31))

    def test(label, title, picture, note, value, colour, verdict):
        return (f'<div class="card" style="display:grid;grid-template-columns:1fr 180px;gap:16px"><div><span class="mono" style="color:{G}">{label}</span><h3 style="margin:3px 0 10px;font-size:14px">{title}</h3><div style="display:flex;gap:5px;margin-bottom:8px">{picture}</div><p>{note}</p></div>'
                f'<div><div class="nums" style="display:block"><div style="max-width:none"><b style="color:{colour}">{value:.1f}%</b>mean error in per-capita income</div></div><div style="color:{colour};font-weight:600;margin-top:6px">{verdict}</div></div></div>')
    p1 = page(1, "Why is the accuracy low?", f"The income model is tested in two ways. It is close when predicting future years for districts it knows ({F['a']:.1f}% error), and weaker at predicting a district it has never seen ({F['b']:.1f}% error). This page explains the difference.",
              h(1, "The two tests") + test("TEST A", "Predict the next two years", yrs, "train on 2018-19 to 2022-23, test on the two latest years", F["a"], G, "Close")
              + test("TEST B", "Predict a district never seen", dots, "hide about one-fifth of the districts, train on the rest, predict the hidden ones (5 rounds)", F["b"], RUST, "Weaker")
              + key([(TAN, "used for training"), (SAGE, "used for testing")], "margin:0")
              + f'<div class="tint"><b>A simple baseline beats the model in test A.</b> Assuming each district keeps its 2022-23 position relative to the state average gives a {F["base"]:.1f}% error, below the model\'s {F["a"]:.1f}%. Income rankings barely move in two years, so the model should not be used as a forecaster. Its use is to show which indicators go with income.</div>'
              + h(2, "A typical district does better than the average")
              + nums([(f"{F['ma']:.1f}%", "middle district's error, test A", ""), (f"{F['mb']:.1f}%", "middle district's error, test B", ""), (f"{F['r2']:.2f}", "share of differences explained, test A", ""), (len(F["big"]), "districts with errors over 50% in test B", "r")], 150)
              + f'<p class="small">The average is pulled up by a few unusual districts. Half the districts are predicted within about {F["ma"]:.0f}% in test A and about {F["mb"]:.0f}% in test B.</p>'
              + h(3, "Four reasons test B is hard")
              + cards([("1. Very little data", "Only 31 districts and 184 rows. When one-fifth are hidden, the model learns from about 25. Machine learning usually needs hundreds or thousands of examples to generalise well."),
                       ("2. Some districts are one of a kind", f"Bengaluru Urban's income (₹{D['pci']['Bengaluru Urban'] / 1e5:.1f} lakh) is far above every other district, and Kodagu's plantation economy is unusual. No model can learn a pattern from a single example."),
                       ("3. The real income drivers are missing", "Bengaluru's IT industry, Kodagu's coffee estates and coastal trade and remittances drive income, but the yearbook indicators only capture schools, roads, banks and similar counts."),
                       ("4. Some indicators are rough", "Census 2011 literacy and workforce figures never change, telecom counts cannot cover every operator, and per-capita income is itself an official estimate.")]),
              "Model: gradient boosting on 36 indicators. Error = mean absolute percentage error in per-capita income.")
    p2 = page(2, "Error by district", "Each district's error in both tests. Most districts are predicted well; a handful of unusual districts account for most of the error.",
              h(1, "Mean error in per-capita income, by district") + pair_bars([(d, r.b, r.a) for d, r in e.iterrows()], row=18)
              + key([(TAN, "Test B: district never seen"), (G, "Test A: next two years"), (RUST, "over 50% in test B")], "margin:0 0 0 150px")
              + '<p class="small">Kodagu has very high service coverage per person, which usually goes with high income, but its income is moderate. Bengaluru Urban has no comparable district to learn from. Vijayanagara has the largest test A error because it only exists from 2021-22, so the model saw just two years of it before the test years.</p>'
              + h(2, "What it means and how to improve it")
              + f'<div class="tint">The model\'s job is to check that the index tracks prosperity (rank correlation {F["corr"]}) and to explain which factors go with income. It is not meant to estimate income for a brand-new district, and the {F["b"]:.1f}% is reported so nobody over-trusts it.</div>'
              + cards([("Taluk-level data", "About 240 taluks instead of 31 districts: far more examples."), ("Economic signals", "Satellite night lights, or each district's industry and services share."), ("More years", "Each new yearbook adds 31 rows through the update script."), ("Treat outliers apart", "Model Bengaluru Urban separately so it does not distort the other 30.")], "c4", False),
              "Per-district errors from 5-fold district hold-out (test B) and the 2023-24 / 2024-25 hold-out (test A).")
    return shell("InfraSense - Model Accuracy", PAGES, p1 + p2, FONTS)
