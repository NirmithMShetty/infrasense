"""Facts, styles and charts used by more than one of the PDFs. Numbers come from data.collect()."""
from data import KK, LABEL, PARAM
from parts import G, TAN, bars, columns, kmap, legend_ramp, pair_bars

MODELS = [("ridge_regression", "Ridge regression"), ("random_forest", "Random forest"), ("gradient_boosting", "Gradient boosting")]
RAW = {"agriculture": 22, "education": 20, "healthcare": 8, "industry_economy": 30, "road_transport": 12, "digital_connectivity": 9,
       "human_capital": 11, "energy_environment": 15, "public_amenities": 12}
USED = {"agriculture": ["Irrigated share of sown area (%)", "Cropping intensity (%)", "Foodgrain yield (t per ha)", "Milk per person (kg)"],
        "education": ["Enrolment per 1,000 people", "Schools per lakh people", "Primary pupil-teacher ratio (lower is better)", "Literacy rate, 2011 (%)", "Engineering students per lakh"],
        "healthcare": ["Children immunised per 1,000 people", "Measles-to-DPT coverage ratio"],
        "industry_economy": ["Factories per lakh people", "Factory workers per 1,000", "Small-scale units per lakh", "Bank branches per lakh", "Bank deposits per person (₹)", "Credit-deposit ratio (%)"],
        "road_transport": ["Highway and district road km per 100 km²", "Rural road km per 100 km²", "Habitations with all-weather road (%)", "Railway km per 100 km²"],
        "digital_connectivity": ["Mobile connections per 1,000", "Internet connections per 1,000", "Landlines per 1,000", "Post offices per lakh"],
        "human_capital": ["Non-farm worker share, 2011", "Main-worker share, 2011", "Female literacy, 2011 (%)"],
        "energy_environment": ["Electricity use per person (kWh)", "Electricity connections per 1,000", "Forest cover (%)"],
        "public_amenities": ["Anganwadis per lakh", "Police stations per lakh", "Ration shops per lakh", "Piped water schemes per lakh", "Habitations with 50+ litres/person/day (%)"]}
COSTS = [("Paved rural road", "₹75 lakh per km", "Pragati Patha phase 1: 2,248 km for ₹1,693 crore (PTI, December 2026)"),
         ("Home broadband", "₹9,800 per connection", "Amended BharatNet: ₹14,686 crore for 1.5 crore home connections (Industry Odisha)"),
         ("Industrial estate", "₹15 crore each", "State tenders of ₹16.8 and ₹13.8 crore; central grant ceiling of ₹15 crore")]

CSS = """*{box-sizing:border-box}body{margin:0;-webkit-print-color-adjust:exact}p{margin:0}table{border-collapse:collapse;width:100%}
svg{display:block}.flow{display:flex;align-items:stretch}.box{flex:1;border:1px solid #cfcab9;border-radius:5px;background:#fcfbf6;padding:8px 6px;text-align:center;display:flex;flex-direction:column;justify-content:center;gap:2px}
.box b{font-size:11.5px;line-height:1.25;font-weight:600}.box span{font-size:9.5px;line-height:1.3;color:#69716e}.box.hot{background:#dceae5;border-color:#1f6f63}.box.hot span{color:#1f6f63}
.arr{flex:none;width:16px;position:relative}.arr:before{content:"";position:absolute;top:50%;left:1px;right:5px;border-top:1px solid #69716e}.arr:after{content:"";position:absolute;top:calc(50% - 3px);right:1px;border:3.5px solid transparent;border-left:6px solid #69716e;border-right:0}
.sys{display:grid}.down{height:15px;position:relative}.down:before{content:"";position:absolute;left:50%;top:0;bottom:5px;border-left:1px solid #69716e}.down:after{content:"";position:absolute;left:calc(50% - 3px);bottom:0;border:3.5px solid transparent;border-top:6px solid #69716e;border-bottom:0}
.sys>.box{width:72%;justify-self:center}.rowx{display:flex;gap:7px}
.ramp{display:flex;flex-wrap:wrap;justify-content:space-between;font-size:9.5px;color:#69716e;width:78%;margin:6px auto}.ramp i{width:100%;height:7px;margin-bottom:3px}
.n{text-align:right;font-variant-numeric:tabular-nums}.key{display:flex;gap:20px;font-size:10px;color:#69716e;margin-top:6px}.key i{display:inline-block;width:11px;height:8px;margin-right:6px}
"""


def shell(title, css, body, fonts=""):
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>{fonts}<style>{CSS}{css}</style></head><body>{body}</body></html>'


def ordinal(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def facts(D):
    s, e, now = D["score"], D["err"], D["now"].set_index("district")
    best = D["best"]
    f = {"a": s[best, "a"].mape_pct, "b": s[best, "b"].mape_pct, "base": s["no_change_baseline", "a"].mape_pct, "r2": s[best, "a"].r2_relative,
         "ma": e.a.median(), "mb": e.b.median(), "big": list(e.index[e.b > 50]),
         "corr": f"{min(D['corr'].values()):.2f}-{max(D['corr'].values()):.2f}", "moran": f"{D['moran'].min():.2f}-{D['moran'].max():.2f}",
         "cuts": ", ".join(f"{c:.1f}" for c in D["cuts"]), "pca": round(D["summary"]["pca_explained_variance"][0] * 100),
         "mae": D["summary"]["forecast_backtest_mae"], "ind": now.development_index, "rank": now.rank_in_year,
         "tiers": [int((now.tier.str.slice(0, 6) == f"Tier {i}").sum()) for i in range(1, 5)],
         "top": D["now"].district.iloc[0], "last": D["now"].district.iloc[-1]}
    # sentences in the PDFs that would be wrong if these changed
    assert set(D["now"].district.iloc[-10:]) >= KK, "a Kalyana Karnataka district left the bottom ten"
    assert best == "gradient_boosting" and f["base"] < f["a"], "the baseline no longer beats the model"
    assert D["summary"]["forecast_method"] == "naive" and D["fe"].p_value.min() > .05
    assert f["top"] == "Kodagu" and D["err"].a.idxmax() == "Vijayanagara" and list(D["imp"].feature[:3]) == ["female_literacy_2011", "bank_branches_per_lakh", "literacy_rate_2011"]
    return f


def index_map(D, mid="INDEX 2024-25"):
    v = dict(zip(D["now"].district, D["now"].development_index))
    return kmap(D["map"], v) + legend_ramp(round(min(v.values())), mid, round(max(v.values())))


def weights_chart(D):
    return pair_bars([(PARAM[p], 100 / 9, 100 * w) for p, w in D["pca"].items()], w=430, label_w=136, row=23, top=20, grid=5, mark=999)


def model_cols(D):
    S = D["score"]
    return columns([("No change", [S["no_change_baseline", "a"].mape_pct, None])]
                   + [(n.replace(" regression", ""), [S[m, "a"].mape_pct, S[m, "b"].mape_pct]) for m, n in MODELS], [G, TAN])


def top_features(D, n=8):
    return bars([(LABEL[r.feature], r.importance, G) for r in D["imp"].head(n).itertuples()], label_w=158, w=390, fmt="{:.3f}")


def plan_rows(D, n):
    """Every work in the n districts that receive the most."""
    top = list(dict.fromkeys(r[0] for r in D["plan"]))[:n]
    return [[d, w, c, p + (" *" if f else "")] for d, w, c, p, f in D["plan"] if d in top]
