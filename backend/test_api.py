import pytest
from fastapi.testclient import TestClient

from . import main

client = TestClient(main.app)
example = {
    "start_port": "Singapore",
    "end_port": "Shanghai",
    "speed": 14,
    "fuel_consumption": 30,
    "fuel_price": 540,
    "port_charges": 25000,
    "freight_income": 180000,
    "currency": "USD",
}


def estimate(**inputs):
    r = client.post("/estimate", json=example | inputs)
    assert r.status_code == 200, r.text
    return r.json()


def test_happy_path():
    r = estimate()
    assert r["distance_nm"] == 2207
    assert r["total_fuel_cost"] == 106408.93
    assert r["total_expense"] == 131408.93
    assert r["net_profit"] == 48591.07
    assert r["profit_percent"] == pytest.approx(48591.07 / 131408.93 * 100)
    assert r["profit_zone"] == "HIGH" and r["final_decision"] == "GO WITH CAUTION"
    assert "FUEL_DOMINANT" in r["risk_flags"]


def test_routes_and_clients():
    for path in ("/", "/planner", "/classic/", "/health"):
        assert client.get(path).status_code == 200
    routes = client.get("/routes").json()["routes"]
    assert len(routes) == 18
    for row in routes:
        assert (
            estimate(start_port="  " + row["end_port"].upper(), end_port=row["start_port"])[
                "distance_nm"
            ]
            == row["distance_nm"]
        )


def test_overrides_and_unknown():
    missing = estimate(end_port="Chennai")
    assert missing["needs_manual_distance"] and missing["net_profit"] is None
    manual = estimate(
        end_port="Chennai",
        manual_distance=336,
        manual_fuel_cost=1000,
        other_costs=800,
        port_charges=200,
        freight_income=2300,
        currency="INR",
    )
    assert manual["voyage_days"] == 1 and manual["total_fuel_used"] == 30
    assert manual["profit_percent"] == 15 and manual["final_decision"] == "STRONG GO"
    assert manual["other_percent_of_expense"] == 40 and manual["currency"] == "INR"
    assert estimate(manual_distance=100)["distance_nm"] == 100
    assert estimate(freight_income=0)["final_decision"] == "DO NOT SAIL"


def test_fallbacks(monkeypatch):
    def fuel(*_):
        raise main.FuelToolFailure()

    def decision(*_):
        raise main.DecisionEngineFailure()

    monkeypatch.setattr(main, "calculate_fuel_and_cost", fuel)
    assert estimate()["needs_manual_fuel_cost"]
    monkeypatch.setattr(main, "decision_engine", decision)
    out = estimate(manual_fuel_cost=100000)
    assert out["net_profit"] == 55000 and out["final_decision"] == "MANUAL REVIEW REQUIRED"


@pytest.mark.parametrize(
    "change",
    [
        {"speed": 0},
        {"speed": True},
        {"fuel_price": -2},
        {"start_port": "  "},
        {"end_port": "  singapore"},
        {"currency": "GBP"},
        {"manual_distance": -1},
        {"other_costs": -1},
    ],
)
def test_error(change):
    assert client.post("/estimate", json=example | change).status_code == 422


def test_provenance_and_reversal():
    rows = client.get("/routes").json()["routes"]
    assert len({frozenset([r["start_port"], r["end_port"]]) for r in rows}) == 18
    for row in rows:
        r = estimate(start_port=row["end_port"], end_port=row["start_port"])
        assert r["route_reference"]["source_url"].startswith("https://")
        assert r["route_reference"]["legs_nm"] == row["legs_nm"][::-1]
        assert r["distance_nm"] == sum(row["legs_nm"])
        assert r["route_reference"]["waypoints"] == row["waypoints"][::-1]
    assert estimate(manual_distance=100)["route_reference"] is None
    assert estimate(start_port="Singapore", end_port="Nhava Sheva")["needs_manual_distance"]
    assert estimate(start_port="Jebel Ali", end_port="Nhava Sheva")["distance_nm"] == 1161.4
    assert estimate(start_port="Singapore", end_port="Rotterdam")["distance_nm"] == 8340
