"""NOAA helpers shared by the sailing and surfing fetchers.

- NDBC realtime observations: www.ndbc.noaa.gov/data/realtime2/<ID>.txt
  Metric units and UTC times; converted here to knots, feet, °F and compass points.
  "MM" means missing, which is normal (stations and buoys go offline for maintenance).
- CO-OPS tide predictions: api.tidesandcurrents.noaa.gov (high/low, feet above MLLW).
"""

from __future__ import annotations

import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from common import USER_AGENT, get_json

COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
MS_TO_KN = 1.943844
M_TO_FT = 3.28084


def compass(deg: float | None) -> str | None:
    if deg is None:
        return None
    return COMPASS[int((float(deg) % 360) / 22.5 + 0.5) % 16]


def c_to_f(c: float | None) -> float | None:
    return None if c is None else round(c * 9 / 5 + 32, 1)


def _num(v: str) -> float | None:
    return None if v in ("MM", "") else float(v)


def ndbc_latest(station: str, need: list[str]) -> dict | None:
    """Newest NDBC observation where every field in `need` is present, converted to display units.

    Returns None if the file has no such row. Raises if the station file can't be read.
    """
    url = f"https://www.ndbc.noaa.gov/data/realtime2/{station.upper()}.txt"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        lines = resp.read().decode("utf-8", "replace").splitlines()
    if not lines or not lines[0].startswith("#"):
        raise ValueError(f"unexpected NDBC file format for {station}")
    cols = lines[0].lstrip("#").split()
    for line in lines[2:]:
        vals = line.split()
        if len(vals) != len(cols):
            continue
        row = dict(zip(cols, vals))
        if any(row.get(f, "MM") == "MM" for f in need):
            continue
        t = datetime(int(row["YY"]), int(row["MM"]), int(row["DD"]), int(row["hh"]), int(row["mm"]), tzinfo=timezone.utc)
        g = {k: _num(row.get(k, "MM")) for k in ("WDIR", "WSPD", "GST", "WVHT", "DPD", "APD", "MWD", "ATMP", "WTMP")}
        return {
            "time": t.isoformat(),
            "wind_kn": None if g["WSPD"] is None else round(g["WSPD"] * MS_TO_KN, 1),
            "gust_kn": None if g["GST"] is None else round(g["GST"] * MS_TO_KN, 1),
            "wind_dir": compass(g["WDIR"]),
            "wave_ft": None if g["WVHT"] is None else round(g["WVHT"] * M_TO_FT, 1),
            "dominant_period_s": g["DPD"],
            "average_period_s": g["APD"],
            "wave_dir": compass(g["MWD"]),
            "water_f": c_to_f(g["WTMP"]),
            "air_f": c_to_f(g["ATMP"]),
        }
    return None


def tide_highs_lows(station: str, hours: int = 78) -> list[dict]:
    """High and low tide predictions from a few hours ago through `hours` ahead, times in UTC."""
    begin = (datetime.now(timezone.utc) - timedelta(hours=6)).strftime("%Y%m%d %H:%M")
    params = {
        "product": "predictions", "interval": "hilo", "datum": "MLLW", "station": station,
        "begin_date": begin, "range": hours, "units": "english", "time_zone": "gmt",
        "format": "json", "application": "InterestsDashboard",
    }
    d = get_json("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?" + urllib.parse.urlencode(params))
    if "error" in d:
        raise ValueError(f"CO-OPS {station}: {d['error'].get('message')}")
    out = []
    for p in d.get("predictions", []):
        t = datetime.strptime(p["t"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        out.append({"time": t.isoformat(), "type": "High" if p["type"] == "H" else "Low", "height_ft": round(float(p["v"]), 1)})
    return out


def epoch_iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
