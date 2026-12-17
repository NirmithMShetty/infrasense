"""The index is reproducible and the income model stays accurate."""
import joblib
import pandas as pd
from conftest import ROOT
from features import load, build_features, impute
from index import development_index


def test_index_reproducible():
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    keys, X_raw, meta = build_features(df)
    idx, _ = development_index(keys, impute(keys, X_raw), meta)
    saved = pd.read_csv(ROOT / "outputs" / "development_index.csv")
    m = idx.merge(saved, on=["year", "district"], suffixes=("", "_saved"))
    assert len(m) == len(saved)
    assert (m.development_index - m.development_index_saved).abs().max() < 0.02


def test_index_range_and_ranks():
    saved = pd.read_csv(ROOT / "outputs" / "development_index.csv")
    assert saved.development_index.between(0, 100).all()
    for _, g in saved.groupby("year"):
        assert sorted(g.rank_in_year) == list(range(1, len(g) + 1)) or g.rank_in_year.nunique() >= len(g) - 2


def test_model_accuracy_threshold():
    s = pd.read_csv(ROOT / "outputs" / "model_scores.csv")
    s = s[s.model != "no_change_baseline"]
    best_time = s[s.test.str.startswith("time")].mape_pct.min()
    best_unseen = s[s.test.str.startswith("unseen")].mape_pct.min()
    assert best_time < 12, best_time
    assert best_unseen < 25, best_unseen


def test_saved_model_loads_and_predicts():
    m = joblib.load(ROOT / "models" / "income_model.joblib")
    df = load(ROOT / "data" / "all_parameters_combined.csv")
    keys, X_raw, _ = build_features(df)
    X = impute(keys, X_raw)
    p = m["model"].predict(X[m["features"]].head(5))
    assert len(p) == 5 and abs(p).max() < 2
