"""Fuel consumption at a user-supplied, constant daily burn rate."""

from decimal import ROUND_HALF_UP, Decimal
from math import isfinite


class FuelToolFailure(Exception):
    """Raised when the fuel tool cannot complete."""


def calculate_fuel_and_cost(
    distance_nm: float, speed_knots: float, consumption_tpd: float, fuel_price_per_ton: float
) -> tuple[float, float, float]:
    """Return unrounded voyage days and tons, then fuel expense to two decimals."""
    values = (distance_nm, speed_knots, consumption_tpd, fuel_price_per_ton)
    if any(not isfinite(x) or x <= 0 for x in values):
        raise FuelToolFailure("Distance, speed, daily burn and fuel price must be positive.")
    distance, speed, consumption, price = (Decimal(str(v)) for v in values)
    hours_per_day_at_speed = speed * 24
    days = distance / hours_per_day_at_speed
    tons = distance * consumption / hours_per_day_at_speed
    cost = (distance * consumption * price / hours_per_day_at_speed).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return float(days), float(tons), float(cost)
