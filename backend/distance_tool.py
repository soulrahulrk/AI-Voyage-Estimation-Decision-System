"""Published port-to-port references. The map waypoints are schematic only."""

import json
from pathlib import Path


class DistanceToolFailure(Exception):
    """The table does not contain this pair."""


def normalize_port(value: str) -> str:
    return " ".join(value.split())


ROUTES = json.loads(Path(__file__).with_name("routes.json").read_text(encoding="utf-8"))
DISTANCE_MAP = {(r["start_port"], r["end_port"]): r["distance_nm"] for r in ROUTES}
ALIASES = {
    "bombay": "mumbai",
    "jebel ali": "dubai",
    "aejea": "dubai",
    "nhava sheva": "mumbai",
    "innsa": "mumbai",
}


def _port(name):
    key = normalize_port(name).casefold()
    return ALIASES.get(key, key)


_LOOKUP = {frozenset([_port(r["start_port"]), _port(r["end_port"])]): r for r in ROUTES}


def route_details(start_port: str, end_port: str) -> dict:
    a, b = _port(start_port), _port(end_port)
    row = _LOOKUP.get(frozenset((a, b)))
    # Nhava Sheva has its own terminal reference only on the Jebel Ali route.
    explicit_terminal = any(
        normalize_port(port).casefold() in {"nhava sheva", "innsa"} for port in (start_port, end_port)
    )
    if not row or (explicit_terminal and "dubai" not in (a, b)):
        raise DistanceToolFailure("No published reference for this pair")
    if a == _port(row["start_port"]):
        return row
    return {
        **row,
        "start_port": row["end_port"],
        "end_port": row["start_port"],
        "via": " · ".join(reversed(row["via"].split(" · "))),
        "legs_nm": row["legs_nm"][::-1],
        "waypoints": row["waypoints"][::-1],
    }


def calculate_distance(start_port: str, end_port: str) -> float:
    return route_details(start_port, end_port)["distance_nm"]
