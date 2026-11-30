"""Los Angeles weather tile: current conditions, seven-day forecast, NWS alerts.

Sources:
  - Open-Meteo forecast API (no key, free for non-commercial use, credit required on the page)
  - National Weather Service active alerts for the configured point (public domain)

Run hourly. Writes data/weather.json.
"""

from __future__ import annotations

import sys
import urllib.parse
from datetime import datetime, timedelta, timezone

from common import get_json, load_config, run

COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


def compass(deg: float | None) -> str | None:
    if deg is None:
        return None
    return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


def validate(cfg: dict) -> None:
    for key in ("label", "latitude", "longitude", "timezone"):
        if key not in cfg:
            raise SystemExit(f"config/weather.json is missing '{key}'")
    if not (-90 <= float(cfg["latitude"]) <= 90 and -180 <= float(cfg["longitude"]) <= 180):
        raise SystemExit("config/weather.json has an out-of-range latitude or longitude")


def fetch() -> dict:
    cfg = load_config("weather.json")
    validate(cfg)
    lat, lon = cfg["latitude"], cfg["longitude"]

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,weather_code,wind_speed_10m,wind_direction_10m,is_day",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "timezone": cfg["timezone"],
        "forecast_days": cfg.get("forecast_days", 7),
    }
    # Open-Meteo occasionally stalls on the connection from GitHub's runners ("handshake operation timed out",
    # November 30, 2026), so give it a longer timeout and more tries before giving up on this run.
    om = get_json("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params), timeout=30, retries=4)

    # Open-Meteo returns local times without an offset; attach it so the page can do the math.
    tz = timezone(timedelta(seconds=om["utc_offset_seconds"]))
    cur = om["current"]
    reading = datetime.fromisoformat(cur["time"]).replace(tzinfo=tz)

    d = om["daily"]
    daily = [
        {
            "date": d["time"][i],
            "weather_code": d["weather_code"][i],
            "high_f": d["temperature_2m_max"][i],
            "low_f": d["temperature_2m_min"][i],
            "precip_prob": d["precipitation_probability_max"][i],
        }
        for i in range(len(d["time"]))
    ]

    # Alerts are fetched separately so a failure there doesn't drop the forecast,
    # but the page is told so it never implies "no alerts" when it doesn't know.
    alerts, alerts_error = [], None
    try:
        nws = get_json(
            f"https://api.weather.gov/alerts/active?point={lat},{lon}",
            headers={"Accept": "application/geo+json"},
        )
        for f in nws.get("features", []):
            p = f["properties"]
            alerts.append({
                "event": p.get("event"),
                "headline": p.get("headline"),
                "severity": p.get("severity"),
                "onset": p.get("onset"),
                "ends": p.get("ends") or p.get("expires"),
            })
    except Exception as e:  # noqa: BLE001
        alerts, alerts_error = None, str(e)
        print(f"[weather] alerts unavailable: {e}", file=sys.stderr)

    return {
        "label": cfg["label"],
        "stale_after_hours": cfg.get("stale_after_hours", 3),
        "current": {
            "time": reading.isoformat(),
            "temperature_f": cur["temperature_2m"],
            "weather_code": cur["weather_code"],
            "is_day": bool(cur.get("is_day", 1)),
            "wind_mph": cur.get("wind_speed_10m"),
            "wind_dir": compass(cur.get("wind_direction_10m")),
        },
        "daily": daily,
        "alerts": alerts,
        "alerts_error": alerts_error,
        "forecast_link": f"https://forecast.weather.gov/MapClick.php?lat={lat}&lon={lon}",
    }


if __name__ == "__main__":
    sys.exit(run("weather", fetch))
