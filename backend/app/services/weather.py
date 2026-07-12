"""
Weather integration service using Open-Meteo (free, no key, high quality).
"""

import httpx
from datetime import datetime
from typing import Dict, Any
from collections import OrderedDict

MAX_CACHE_SIZE = 500
_cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

CURRENT_VARS = "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m"
HOURLY_VARS = "temperature_2m,precipitation,wind_speed_10m"
DAILY_VARS = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max"


def _cache_key(lat: float, lon: float, days: int = 7) -> str:
    return f"{lat:.4f},{lon:.4f},{days}"


async def get_weather(lat: float, lon: float, days: int = 7) -> Dict[str, Any]:
    """Fetch current + forecast from Open-Meteo. Caches for ~10 min, max 500 entries."""
    key = _cache_key(lat, lon, days)
    now = datetime.utcnow()

    if key in _cache:
        cached = _cache[key]
        if (now - cached["fetched_at"]).total_seconds() < 600:
            _cache.move_to_end(key)
            return cached["data"]

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": CURRENT_VARS,
        "hourly": HOURLY_VARS,
        "daily": DAILY_VARS,
        "timezone": "auto",
        "forecast_days": min(days, 16),
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(OPEN_METEO_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    result = {
        "latitude": lat,
        "longitude": lon,
        "source": "Open-Meteo (ECMWF/NOAA models)",
        "fetched_at": now.isoformat() + "Z",
        "units": data.get("current_units", {}),
        "current": data.get("current", {}),
        "hourly": data.get("hourly", {}),
        "daily": data.get("daily", {}),
        "note": "Real-time weather for field/ops planning. Always verify with on-site observations.",
    }

    _cache[key] = {"data": result, "fetched_at": now}
    _cache.move_to_end(key)
    while len(_cache) > MAX_CACHE_SIZE:
        _cache.popitem(last=False)

    return result


def get_weather_sync(lat: float, lon: float, days: int = 7) -> Dict[str, Any]:
    """Sync wrapper for places that can't await."""
    import asyncio
    return asyncio.run(get_weather(lat, lon, days))
