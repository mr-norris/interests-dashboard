"""NWS marine zone PZZ655 (Point Mugu to San Mateo Point): forecast text and active alerts.

Fetched once and shared by the sailing (San Pedro) and surfing (County Line) tiles.

Sources (National Weather Service, public domain):
  - Zone forecast text: tgftp.nws.noaa.gov/data/forecasts/marine/coastal/pz/<zone>.txt
  - Active alerts:      api.weather.gov/alerts/active?zone=<ZONE>

The forecast is free text. It is split into periods and shown as is; no numbers are parsed out of it.
Run hourly. Writes data/marine_zone.json.
"""

from __future__ import annotations

import re
import sys
import urllib.request
from datetime import datetime, timezone

from common import USER_AGENT, get_json, load_config, run

# A period starts with a single dot (".TONIGHT..."); headlines start with three ("...GALE WATCH...").
PERIOD = re.compile(r"(?<![.\w])\.([A-Z][A-Z ]*?)\.\.\.(.*?)(?=\s\.[A-Z][A-Z ]*?\.\.\.|$)")


def get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", "replace")


def parse_forecast(raw: str, zone: str) -> dict:
    lines = raw.replace("\r", "").split("\n")

    expires = None
    m = re.search(r"Expires:(\d{12})", raw)
    if m:  # WMO header time is UTC
        expires = datetime.strptime(m.group(1), "%Y%m%d%H%M").replace(tzinfo=timezone.utc).isoformat()

    # The zone block starts with a line like "PZZ655-291115-" and ends with "$$".
    start = next((i for i, l in enumerate(lines) if l.upper().startswith(zone.upper() + "-")), None)
    if start is None:
        raise ValueError(f"zone {zone} not found in forecast text")
    end = next((i for i in range(start, len(lines)) if lines[i].strip() == "$$"), len(lines))
    block = lines[start + 1:end]

    # Zone name runs until the issue-time line (e.g. "213 PM PST Sat Nov 28 2026").
    issue_re = re.compile(r"^\d{3,4} (AM|PM) [A-Z]{3} ")
    i = 0
    name_parts = []
    while i < len(block) and not issue_re.match(block[i]):
        if block[i].strip():
            name_parts.append(block[i].strip().rstrip("-"))
        i += 1
    issued = block[i].strip() if i < len(block) else None
    body = " ".join(l.strip() for l in block[i + 1:] if l.strip())

    first = PERIOD.search(body)
    head_text = body[: first.start()] if first else body
    headlines = [h.strip() for h in re.findall(r"\.\.\.(.+?)\.\.\.", head_text)]
    periods = [{"name": p.title(), "text": re.sub(r"\s+", " ", t).strip()} for p, t in PERIOD.findall(body)]
    if not periods:
        raise ValueError("no forecast periods found in zone text")
    return {"name": " ".join(name_parts), "issued": issued, "expires": expires, "headlines": headlines, "periods": periods}


def fetch() -> dict:
    cfg = load_config("marine.json")
    zone = cfg.get("zone")
    if not zone or not re.fullmatch(r"[A-Z]{3}\d{3}", zone):
        raise SystemExit("config/marine.json needs 'zone' like \"PZZ655\"")

    raw = get_text(f"https://tgftp.nws.noaa.gov/data/forecasts/marine/coastal/{zone[:2].lower()}/{zone.lower()}.txt")
    forecast = parse_forecast(raw, zone)

    alerts, alerts_error = [], None
    try:
        d = get_json(f"https://api.weather.gov/alerts/active?zone={zone}", headers={"Accept": "application/geo+json"})
        for f in d.get("features", []):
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
        print(f"[marine_zone] alerts unavailable: {e}", file=sys.stderr)

    return {
        "zone": zone,
        **forecast,
        "alerts": alerts,
        "alerts_error": alerts_error,
        "link": f"https://forecast.weather.gov/shmrn.php?mz={zone.lower()}",
    }


if __name__ == "__main__":
    sys.exit(run("marine_zone", fetch))
