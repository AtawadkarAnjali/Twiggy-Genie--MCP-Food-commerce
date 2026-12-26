"""Bonus Feature E: Optional weather-aware food recommendations using Open-Meteo (graceful fallback)."""
from __future__ import annotations

import httpx

from backend.config import settings


def get_weather_recommendation(city: str) -> dict:
    coords = settings.CITY_COORDS.get(city, (12.9716, 77.5946))
    fallback = {
        "city": city,
        "source": "fallback",
        "available": False,
        "temperature_c": None,
        "condition": "Unknown",
        "recommended_cuisines": ["North Indian", "Biryani", "South Indian"],
        "message": "Weather data unavailable right now — showing popular picks for your city.",
    }
    if not settings.ENABLE_WEATHER_API:
        return fallback

    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={coords[0]}&longitude={coords[1]}&current_weather=true"
        )
        with httpx.Client(timeout=3.5) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json().get("current_weather", {})
        temp = data.get("temperature")
        code = int(data.get("weathercode", 0))
        if code in {51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99}:
            condition = "Rainy"
            cuisines = ["Street Food", "Chinese", "South Indian"]
            msg = f"It's rainy ({temp}°C) in {city}! Perfect for hot sambar, steaming Chinese, or warm street snacks."
        elif temp is not None and temp >= 32:
            condition = "Warm"
            cuisines = ["Healthy", "Desserts", "South Indian"]
            msg = f"It's warm ({temp}°C) in {city}. Light healthy bowls, cool desserts, or dosa hit the spot."
        elif temp is not None and temp <= 20:
            condition = "Cool"
            cuisines = ["North Indian", "Biryani", "Chinese"]
            msg = f"Pleasant & cool ({temp}°C) in {city}! Treat yourself to rich North Indian curries or aromatic biryani."
        else:
            condition = "Pleasant"
            cuisines = ["Biryani", "North Indian", "South Indian"]
            msg = f"Nice weather ({temp}°C) in {city}! Great time to explore top-rated local favorites."

        return {
            "city": city,
            "source": "open-meteo",
            "available": True,
            "temperature_c": temp,
            "condition": condition,
            "recommended_cuisines": cuisines,
            "message": msg,
        }
    except Exception:
        return fallback
