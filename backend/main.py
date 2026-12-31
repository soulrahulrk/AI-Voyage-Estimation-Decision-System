"""Voyage estimates and two same-origin clients. Run python -m uvicorn backend.main:app."""

from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .decision_engine import DecisionEngineFailure, decision_engine, totals
from .distance_tool import (
    DISTANCE_MAP,
    ROUTES,
    DistanceToolFailure,
    calculate_distance,
    normalize_port,
    route_details,
)
from .fuel_tool import FuelToolFailure, calculate_fuel_and_cost

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Voyage Estimation & Decision System", version="2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class VoyageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    start_port: str = Field(min_length=1, max_length=100)
    end_port: str = Field(min_length=1, max_length=100)
    speed: float = Field(ge=0.01, le=100, description="Knots")
    fuel_consumption: float = Field(ge=0.01, le=10000, description="Tons per day")
    fuel_price: float = Field(ge=0.01, le=1e8)
    port_charges: float = Field(ge=0, le=1e12)
    other_costs: float = Field(default=0, ge=0, le=1e12)
    freight_income: float = Field(ge=0, le=1e12)
    currency: Literal["USD", "INR", "EUR"] = "USD"
    manual_distance: float | None = Field(default=None, ge=0.01, le=100000)
    manual_fuel_cost: float | None = Field(default=None, ge=0.01, le=1e12)

    @field_validator("start_port", "end_port")
    @classmethod
    def clean_port(cls, value):
        value = normalize_port(value)
        if not value:
            raise ValueError("Enter a port name.")
        return value

    @model_validator(mode="after")
    def different_ports(self):
        if self.start_port.casefold() == self.end_port.casefold():
            raise ValueError("Choose two different ports.")
        return self


class VoyageResponse(BaseModel):
    route_reference: dict | None = None
    distance_nm: float | None = None
    distance_source: Literal["manual", "catalog"] | None = None
    voyage_days: float | None = None
    total_fuel_used: float | None = None
    total_fuel_cost: float | None = None
    total_expense: float | None = None
    net_profit: float | None = None
    profit_percent: float | None = None
    profit_zone: str | None = None
    fuel_percent_of_expense: float | None = None
    port_percent_of_expense: float | None = None
    other_percent_of_expense: float | None = None
    final_decision: str = "MANUAL INPUT REQUIRED"
    suggestions: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    banners: list[str] = Field(default_factory=list)
    needs_manual_distance: bool = False
    needs_manual_fuel_cost: bool = False
    currency: str


@app.get("/", include_in_schema=False)
@app.get("/planner", include_in_schema=False)
def planner():
    return FileResponse(ROOT / "browser-demo" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "routes": len(DISTANCE_MAP)}


@app.get("/routes")
def routes():
    return {"routes": ROUTES}


def run_with_retry(error, func, *args):
    try:
        return func(*args)
    except error:
        return func(*args)


@app.post("/estimate", response_model=VoyageResponse)
def estimate_voyage(payload: VoyageRequest):
    p = payload
    out = VoyageResponse(currency=p.currency)
    if p.manual_distance is not None:
        out.distance_nm = p.manual_distance
        out.distance_source = "manual"
        out.warnings.append("Using the supplied sailing distance.")
    else:
        try:
            out.distance_nm = run_with_retry(
                DistanceToolFailure, calculate_distance, p.start_port, p.end_port
            )
            out.distance_source = "catalog"
            out.route_reference = route_details(p.start_port, p.end_port)
        except DistanceToolFailure:
            out.needs_manual_distance = True
            out.banners.append(
                "No published distance for this pair. Enter a distance in nautical miles."
            )
            return out
    try:
        days, used, fuel = run_with_retry(
            FuelToolFailure,
            calculate_fuel_and_cost,
            out.distance_nm,
            p.speed,
            p.fuel_consumption,
            p.fuel_price,
        )
        out.voyage_days, out.total_fuel_used = days, used
    except FuelToolFailure:
        out.voyage_days = out.distance_nm / (24 * p.speed)
        out.total_fuel_used = out.voyage_days * p.fuel_consumption
        fuel = None
    if p.manual_fuel_cost is not None:
        fuel = p.manual_fuel_cost
        out.warnings.append("Using the supplied total fuel cost.")
    if fuel is None:
        out.needs_manual_fuel_cost = True
        out.banners.append("The fuel calculation failed. Enter a total fuel cost.")
        return out
    out.total_fuel_cost = fuel
    out.total_expense, out.net_profit = totals(
        fuel, p.port_charges, p.freight_income, p.other_costs
    )
    try:
        result = run_with_retry(
            DecisionEngineFailure,
            decision_engine,
            fuel,
            p.port_charges,
            p.freight_income,
            p.speed,
            p.other_costs,
        )
    except DecisionEngineFailure:
        out.final_decision = "MANUAL REVIEW REQUIRED"
        out.banners.append("Return unavailable. Review the estimated costs manually.")
        return out
    out.final_decision = result.pop("decision")
    out.other_percent_of_expense = 100 * p.other_costs / out.total_expense
    if out.net_profit < 0:
        out.banners.append("Estimated expenses exceed freight income.")
    elif result["profit_zone"] == "LOW":
        out.banners.append("Estimated return on cost is below 5%.")
    return out.model_copy(update=result)


app.mount("/classic", StaticFiles(directory=ROOT / "frontend", html=True), name="classic")
