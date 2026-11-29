"""Sailing conditions in San Pedro. Measurements only: no ratings, verdicts or advice.

Sources (all free, no key):
  - Wind now:      NDBC/CO-OPS station AGXC1, Angels Gate (harbor entrance)
  - Waves now:     NDBC buoy 46222 San Pedro, with 46253 San Pedro South as backup
  - Wind forecast: Open-Meteo forecast API, hourly, in knots (credit on the page)
  - Tides:         NOAA CO-OPS predictions, Los Angeles 9410660
Forecast text and alerts come from the shared marine zone file (marine_zone.py).

Each part is fetched separately; a part that fails is recorded in "errors" and the rest still shows.
Run hourly. Writes data/sailing.json.
"""

from __future__ import annotations

import sys
import urllib.parse
from datetime import datetime, timezone

from common import get_json, load_config, run
from noaa import compass, epoch_iso, ndbc_latest, tide_highs_lows


def hours_old(iso: str) -> float:
    return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() / 3600


def wind_forecast(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat, "longitude": lon,
        "current": "wind_speed_10m,wind_gusts_10m,wind_direction_10m",
        "hourly": "wind_speed_10m,wind_gusts_10m,wind_direction_10m",
        "wind_speed_unit": "kn", "timezone": "America/Los_Angeles",
        "forecast_days": 2, "timeformat": "unixtime",
    }
    d = get_json("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params))
    h, c = d["hourly"], d["current"]
    return {
        "now": {
            "time": epoch_iso(c["time"]), "wind_kn": c["wind_speed_10m"],
            "gust_kn": c["wind_gusts_10m"], "wind_dir": compass(c["wind_direction_10m"]),
        },
        "hourly": [
            {"time": epoch_iso(h["time"][i]), "wind_kn": h["wind_speed_10m"][i],
             "gust_kn": h["wind_gusts_10m"][i], "wind_dir": compass(h["wind_direction_10m"][i])}
            for i in range(len(h["time"]))
        ],
    }


def fetch() -> dict:
    cfg = load_config("marine.json")
    s = cfg.get("sailing") or {}
    for key in ("wind_station", "wave_buoys", "forecast_point", "tide_station"):
        if not s.get(key):
            raise SystemExit(f"config/marine.json 'sailing' is missing '{key}'")
    stale = cfg.get("stale_after_hours", 3)

    out: dict = {
        "label": s.get("label", "San Pedro sailing"),
        "stale_after_hours": stale,
        "offline_after_hours": cfg.get("offline_after_hours", 24),
        "errors": {},
    }

    try:
        obs = ndbc_latest(s["wind_station"]["id"], ["WSPD"])
        out["wind_obs"] = {"station": s["wind_station"]["name"], "id": s["wind_station"]["id"], **(obs or {})} if obs else None
    except Exception as e:  # noqa: BLE001
        out["wind_obs"] = None
        out["errors"]["wind_obs"] = str(e)

    # Waves: the first buoy with a recent reading, else the freshest one found.
    best = None
    for b in s["wave_buoys"]:
        try:
            obs = ndbc_latest(b["id"], ["WVHT"])
        except Exception as e:  # noqa: BLE001
            out["errors"][f"buoy {b['id']}"] = str(e)
            continue
        if not obs:
            continue
        obs = {"buoy": b["name"], "id": b["id"], **obs}
        if hours_old(obs["time"]) <= stale:
            best = obs
            break
        if best is None or obs["time"] > best["time"]:
            best = obs
    out["waves"] = best

    try:
        p = s["forecast_point"]
        out["forecast"] = wind_forecast(p["latitude"], p["longitude"])
    except Exception as e:  # noqa: BLE001
        out["forecast"] = None
        out["errors"]["forecast"] = str(e)

    try:
        out["tides"] = {"station": s["tide_station"]["name"], "events": tide_highs_lows(s["tide_station"]["id"])}
    except Exception as e:  # noqa: BLE001
        out["tides"] = None
        out["errors"]["tides"] = str(e)

    if not any([out.get("wind_obs"), out.get("waves"), out.get("forecast"), out.get("tides")]):
        raise RuntimeError("every sailing source failed: " + "; ".join(f"{k}: {v}" for k, v in out["errors"].items()))
    return out


if __name__ == "__main__":
    sys.exit(run("sailing", fetch))
