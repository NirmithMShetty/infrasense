from fastapi.testclient import TestClient
from api.main import app

c = TestClient(app)


def test_lists():
    assert "Raichur" in c.get("/districts").json()
    assert c.get("/years").json()[-1] == "2024-25"


def test_index_sorted():
    rows = c.get("/index", params={"year": "2024-25"}).json()
    assert len(rows) == 31 and rows[0]["rank_in_year"] == 1


def test_district_and_404():
    r = c.get("/district/raichur").json()
    assert r["district"] == "Raichur" and len(r["scores"]) == 9
    assert c.get("/district/Atlantis").status_code == 404


def test_simulate_raises_score():
    r = c.post("/simulate", json={"district": "Raichur", "changes": {"internet_per_1000": 50}}).json()
    assert r["after"]["development_index"] > r["before"]["development_index"]
    assert r["after"]["rank"] <= r["before"]["rank"]
    assert c.post("/simulate", json={"district": "Raichur", "changes": {"nope": 1}}).status_code == 422


def test_predict_income():
    r = c.post("/predict-income", json={"indicators": {"bank_deposits_per_capita_rs": 60000}}).json()
    assert 50_000 < r["per_capita_income_rs"] < 1_500_000


def test_sdg9_plan():
    assert c.get("/sdg9").json()[0]["rank"] == 1
    r = c.post("/sdg9/plan", json={"budget_rs_crore": 2000, "lagging_share": 0.6}).json()
    assert r["spent_rs_crore"] <= 2000.01 and r["lagging_spend_rs_crore"] >= 1199
    assert r["points_gained"] > r["points_gained_equal_split"]
    assert c.post("/sdg9/plan", json={"budget_rs_crore": -5}).status_code == 422
