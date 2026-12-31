"""Business rules for the Voyage scenario calculator."""

from decimal import Decimal
from math import isfinite


class DecisionEngineFailure(Exception):
    """Raised when the decision engine cannot complete."""


PROFIT_HIGH_THRESH = 15.0
PROFIT_MEDIUM_THRESH = 5.0
FUEL_DOMINANT_THRESH = 60.0
PORT_HEAVY_THRESH = 20.0
HIGH_SPEED_THRESH = 18.0


def decide_voyage(
    profit: float,
    total_expense: float,
    fuel_cost: float,
    port_charges: float,
    speed_knots: float | None = None,
) -> dict:
    """Classify return on expense, then apply the cost concentration rules."""
    amounts = (profit, total_expense, fuel_cost, port_charges)
    if (
        any(x is None or not isfinite(x) for x in amounts)
        or total_expense <= 0
        or fuel_cost < 0
        or port_charges < 0
    ):
        return {
            "net_profit": profit,
            "profit_percent": None,
            "profit_zone": None,
            "fuel_percent_of_expense": None,
            "port_percent_of_expense": None,
            "decision": "MANUAL_REVIEW",
            "suggestions": ["Inputs invalid or incomplete. Please review voyage parameters."],
            "risk_flags": ["INVALID_INPUT"],
        }

    # Compare unrounded percentages. Decimal prevents floating point noise at
    # exact break-even, 5%, 15%, and the two concentration boundaries.
    net, expense, fuel, ports = (Decimal(str(x)) for x in amounts)
    profit_pct = net * 100 / expense
    fuel_pct = fuel * 100 / expense
    port_pct = ports * 100 / expense
    suggestions = []
    flags = []

    if net < 0:
        zone, decision = "LOSS", "DO NOT SAIL"
        flags.append("Voyage loss expected")
        suggestions.append("Review this loss-making scenario and the freight needed to break even.")
    elif profit_pct >= PROFIT_HIGH_THRESH:
        zone, decision = "HIGH", "STRONG GO"
    elif profit_pct >= PROFIT_MEDIUM_THRESH:
        zone, decision = "MEDIUM", "GO WITH CAUTION"
    else:
        zone, decision = "LOW", "RISKY"
        flags.append("LOW_MARGIN")
        suggestions.append("Test how a change in freight or costs affects the narrow return.")

    if fuel_pct > FUEL_DOMINANT_THRESH:
        flags.append("FUEL_DOMINANT")
        suggestions.append(
            "Fuel accounts for over 60% of expense. Compare alternative fuel prices."
        )
    if port_pct > PORT_HEAVY_THRESH:
        flags.append("PORT_HEAVY_ROUTE")
        suggestions.append("Port charges exceed 20% of expense. Review the assumed fees.")
    if decision == "STRONG GO" and flags:
        decision = "GO WITH CAUTION"
    if speed_knots is not None and speed_knots > HIGH_SPEED_THRESH:
        flags.append("HIGH_SPEED_FUEL_BURN")
        suggestions.append(
            "Compare slow steaming with a revised daily burn rate. Speed alone does not change daily fuel consumption in this model."
        )

    return {
        "net_profit": float(net),
        "profit_percent": float(profit_pct),
        "profit_zone": zone,
        "fuel_percent_of_expense": float(fuel_pct),
        "port_percent_of_expense": float(port_pct),
        "decision": decision,
        "suggestions": suggestions,
        "risk_flags": flags,
    }


def totals(
    fuel_cost: float, port_charges: float, freight_income: float, other_costs: float
) -> tuple[float, float]:
    fuel, ports, income, other = (
        Decimal(str(x)) for x in (fuel_cost, port_charges, freight_income, other_costs)
    )
    expense = fuel + ports + other
    return float(expense), float(income - expense)


def decision_engine(
    fuel_cost: float,
    port_charges: float,
    freight_income: float,
    speed_knots: float,
    other_costs: float = 0,
) -> dict:
    costs = (fuel_cost, port_charges, freight_income, other_costs)
    if any(not isfinite(x) or x < 0 for x in costs):
        raise DecisionEngineFailure("Amounts must be nonnegative and finite.")
    expense, profit = totals(*costs)
    if expense <= 0:
        raise DecisionEngineFailure("Return cannot be computed on zero expense.")
    return decide_voyage(profit, expense, fuel_cost, port_charges, speed_knots)
