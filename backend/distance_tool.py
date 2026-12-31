"""Illustrative port-to-port distances in nautical miles, valid both ways."""


class DistanceToolFailure(Exception):
    """The example route catalog does not contain the requested pair."""


def normalize_port(value: str) -> str:
    return " ".join(value.split())


# Single source for the route picker and the lookup, in display order.
DISTANCE_MAP = {
    ("Singapore", "Shanghai"): 2450,
    ("Singapore", "Mumbai"): 1920,
    ("Singapore", "Rotterdam"): 9800,
    ("Shanghai", "Los Angeles"): 5600,
    ("Shanghai", "Seattle"): 4800,
    ("New York", "Rotterdam"): 3600,
    ("New York", "Hamburg"): 3700,
    ("Houston", "Rotterdam"): 4700,
    ("Houston", "Antwerp"): 4800,
    ("Tokyo", "Vancouver"): 4200,
    ("Tokyo", "Los Angeles"): 4700,
    ("Sydney", "Singapore"): 3800,
    ("Cape Town", "Singapore"): 6000,
    ("Dubai", "Rotterdam"): 7000,
    ("Dubai", "Mumbai"): 1200,
    ("Santos", "Houston"): 4900,
    ("Santos", "Rotterdam"): 5800,
    ("Busan", "Long Beach"): 5500,
}

_LOOKUP = {
    frozenset((origin.casefold(), target.casefold())): miles
    for (origin, target), miles in DISTANCE_MAP.items()
}


def calculate_distance(start_port: str, end_port: str) -> float:
    key = frozenset(normalize_port(p).casefold() for p in (start_port, end_port))
    try:
        return _LOOKUP[key]
    except KeyError:
        raise DistanceToolFailure("No distance available for this pair") from None
