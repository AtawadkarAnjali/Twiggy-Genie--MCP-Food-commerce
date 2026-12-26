"""Haversine distance and delivery ETA estimation (clearly labelled as estimates)."""
from __future__ import annotations

import math

from backend.config import settings


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(min(1.0, a))), 2)


def get_reference_coords(city: str, user_lat: float | None = None, user_lng: float | None = None) -> tuple[float, float]:
    if user_lat is not None and user_lng is not None:
        return user_lat, user_lng
    return settings.CITY_COORDS.get(city, (12.9716, 77.5946))


def estimate_delivery(
    prep_minutes: int,
    rest_lat: float,
    rest_lng: float,
    city: str,
    user_lat: float | None = None,
    user_lng: float | None = None,
) -> dict:
    """Compute realistic ETA = prep_minutes + travel time (~20 km/h urban + 3 min pickup)."""
    ulat, ulng = get_reference_coords(city, user_lat, user_lng)
    distance_km = haversine_km(rest_lat, rest_lng, ulat, ulng)
    # Clamp road distance factor 1.25x straight-line, avg city speed 20 km/h => 3.75 min/km
    travel_minutes = max(5, int(math.ceil(distance_km * 3.75)) + 3)
    eta_minutes = int(prep_minutes) + travel_minutes
    return {
        "distance_km": distance_km,
        "prep_minutes": int(prep_minutes),
        "travel_minutes": travel_minutes,
        "eta_minutes": eta_minutes,
        "eta_label": f"~{eta_minutes} mins (estimated)",
        "is_estimate": True,
    }


def calculate_delivery_fee(subtotal: float, distance_km: float) -> float:
    if subtotal <= 0:
        return 0.0
    if subtotal >= settings.FREE_DELIVERY_THRESHOLD:
        return 0.0
    fee = settings.BASE_DELIVERY_FEE + max(0.0, distance_km - 2.0) * settings.PER_KM_DELIVERY_FEE
    return round(min(fee, 79.0), 2)
