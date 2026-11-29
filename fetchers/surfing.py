"""Surfing conditions at County Line. Measurements only: no ratings or "worth the drive" verdicts.

Sources (all free, no key):
  - Swell forecast:  Open-Meteo Marine API at a point just offshore of the break (CC BY 4.0, credit on the page)
  - Wind, sunrise/sunset: Open-Meteo forecast API at the break, wind in knots
  - Swell observed:  NDBC buoys 46268 Topanga Nearshore and 46025 Santa Monica Basin (reality check)
  - Tides:           NOAA CO-OPS predictions, Santa Monica 9410840
Forecast text and alerts come from the shared marine zone file (marine_zone.py).

Offshore swell height is not wave height at the break, so the page labels it "swell".
Run hourly. Writes data/surfing.json.
"""

from __future__ import annotations

import sys
import urllib.parse

from common import get_json, load_config, run
from noaa import c_to_f, compass, epoch_iso, ndbc_latest, tide_highs_lows


def fetch() -> dict:
    cfg = load_config("marine.json")
    s = cfg.get("surfing") or {}
    for key in ("break_point", "swell_point", "buoys", "tide_station"):
        if not s.get(key):
            raise SystemExit(f"config/marine.json 'surfing' is missing '{key}'")
    days = int(s.get("days", 3))

    out: dict = {
        "label": s.get("label", "County Line surf"),
        "stale_after_hours": cfg.get("stale_after_hours", 3),
        "offline_after_hours": cfg.get("offline_after_hours", 24),
        "errors": {},
    }

    # Hourly forecast: swell from the Marine API, wind from the forecast API, joined by time.
    hours: dict[int, dict] = {}
    try:
        sp = s["swell_point"]
        m = get_json("https://marine-api.open-meteo.com/v1/marine?" + urllib.parse.urlencode({
            "latitude": sp["latitude"], "longitude": sp["longitude"],
            "hourly": "swell_wave_height,swell_wave_period,swell_wave_direction,wave_height,wind_wave_height,sea_surface_temperature",
            "length_unit": "imperial", "timezone": "America/Los_Angeles",
            "forecast_days": days, "timeformat": "unixtime",
        }))
        h = m["hourly"]
        for i, t in enumerate(h["time"]):
            hours.setdefault(t, {})
            hours[t].update({
                "swell_ft": h["swell_wave_height"][i],
                "swell_period_s": h["swell_wave_period"][i],
                "swell_dir": compass(h["swell_wave_direction"][i]),
                "wave_ft": h["wave_height"][i],
                "wind_wave_ft": h["wind_wave_height"][i],
                "water_f": c_to_f(h["sea_surface_temperature"][i]),
            })
        if all(v.get("swell_ft") is None for v in hours.values()):
            raise ValueError("marine forecast returned no swell values at this point")
    except Exception as e:  # noqa: BLE001
        out["errors"]["swell"] = str(e)

    sun = []
    try:
        bp = s["break_point"]
        f = get_json("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
            "latitude": bp["latitude"], "longitude": bp["longitude"],
            "hourly": "wind_speed_10m,wind_gusts_10m,wind_direction_10m",
            "daily": "sunrise,sunset",
            "wind_speed_unit": "kn", "timezone": "America/Los_Angeles",
            "forecast_days": days, "timeformat": "unixtime",
        }))
        h = f["hourly"]
        for i, t in enumerate(h["time"]):
            hours.setdefault(t, {})
            hours[t].update({
                "wind_kn": h["wind_speed_10m"][i],
                "gust_kn": h["wind_gusts_10m"][i],
                "wind_dir": compass(h["wind_direction_10m"][i]),
            })
        d = f["daily"]
        sun = [{"sunrise": epoch_iso(d["sunrise"][i]), "sunset": epoch_iso(d["sunset"][i])} for i in range(len(d["time"]))]
    except Exception as e:  # noqa: BLE001
        out["errors"]["wind"] = str(e)

    out["hourly"] = [{"time": epoch_iso(t), **hours[t]} for t in sorted(hours)]
    out["sun"] = sun

    buoys = []
    for b in s["buoys"]:
        try:
            obs = ndbc_latest(b["id"], ["WVHT"])
        except Exception as e:  # noqa: BLE001
            out["errors"][f"buoy {b['id']}"] = str(e)
            obs = None
        buoys.append({"buoy": b["name"], "id": b["id"], **(obs or {"time": None})})
    out["buoys"] = buoys

    try:
        out["tides"] = {"station": s["tide_station"]["name"], "events": tide_highs_lows(s["tide_station"]["id"], hours=24 * days + 6)}
    except Exception as e:  # noqa: BLE001
        out["tides"] = None
        out["errors"]["tides"] = str(e)

    if not out["hourly"] and not out["tides"] and not any(b.get("time") for b in buoys):
        raise RuntimeError("every surfing source failed: " + "; ".join(f"{k}: {v}" for k, v in out["errors"].items()))
    return out


if __name__ == "__main__":
    sys.exit(run("surfing", fetch))
