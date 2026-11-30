"""Art galleries and openings, for the Before/After Dinner section (supports date night).

No outside service is called. Galleries and their openings are found by Muse, the owner's Instagram agent,
and added to config/galleries.json by pull request (see MUSE.md); the owner can add to it too. This
validates the file and writes what the page needs:
  - every gallery, sorted by neighborhood then name, with 'favorite' (set by the owner, not Muse) passed
    through so the page can keep favorites' openings on their own rows when a night gets busy;
  - events that haven't ended: openings and one-day events from today on, and exhibitions still on view
    (their 'ends' date is today or later), up to `AHEAD_DAYS` out.

Run daily. Writes data/art.json.
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from common import load_config, run

LA = ZoneInfo("America/Los_Angeles")
AHEAD_DAYS = 60
KINDS = {"opening", "exhibition", "talk", "event"}


def day(value: str, label: str) -> date:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise SystemExit(f"config/galleries.json: {label} has a date that isn't YYYY-MM-DD: {value}")


def fetch() -> dict:
    cfg = load_config("galleries.json")
    galleries = cfg.get("galleries") if isinstance(cfg, dict) else None
    events = cfg.get("events") if isinstance(cfg, dict) else None
    if not isinstance(galleries, list) or not isinstance(events, list):
        raise SystemExit("config/galleries.json needs 'galleries' and 'events' lists (they can be empty)")

    seen, out_galleries = set(), []
    for i, g in enumerate(galleries, 1):
        name = (g.get("name") or "").strip()
        if not name:
            raise SystemExit(f"config/galleries.json: gallery {i} needs a 'name'")
        if name.casefold() in seen:
            raise SystemExit(f"config/galleries.json: {name} is listed twice")
        seen.add(name.casefold())
        if g.get("link") and not str(g["link"]).startswith("https://"):
            raise SystemExit(f"config/galleries.json: {name} link must start with https://")
        if "favorite" in g and not isinstance(g["favorite"], bool):
            raise SystemExit(f"config/galleries.json: {name} favorite must be true or false")
        out_galleries.append({**{k: g.get(k) for k in ("name", "neighborhood", "address", "link", "note")}, "favorite": bool(g.get("favorite"))})
    out_galleries.sort(key=lambda g: ((g.get("neighborhood") or "~").casefold(), g["name"].casefold()))

    today = datetime.now(LA).date()
    last = today + timedelta(days=AHEAD_DAYS)
    out_events = []
    for i, e in enumerate(events, 1):
        label = e.get("title") or f"event {i}"
        if not e.get("title") or not e.get("gallery") or not e.get("date"):
            raise SystemExit(f"config/galleries.json: {label} needs 'title', 'gallery' and 'date'")
        kind = e.get("kind") or "event"
        if kind not in KINDS:
            raise SystemExit(f"config/galleries.json: {label} kind must be one of {', '.join(sorted(KINDS))}")
        start = day(e["date"], label)
        ends = day(e["ends"], label) if e.get("ends") else start
        if e.get("link") and not str(e["link"]).startswith("https://"):
            raise SystemExit(f"config/galleries.json: {label} link must start with https://")
        if e.get("time"):
            try:
                datetime.strptime(e["time"], "%H:%M")
            except ValueError:
                raise SystemExit(f"config/galleries.json: {label} time must look like 19:00")
        if ends < today or start > last:
            continue
        g = next((x for x in out_galleries if x["name"].casefold() == e["gallery"].casefold()), None)
        out_events.append({
            "title": e["title"],
            "gallery": e["gallery"],
            "neighborhood": (g or {}).get("neighborhood"),
            "date": start.isoformat(),
            "time": e.get("time"),
            "ends": ends.isoformat() if e.get("ends") else None,
            "kind": kind,
            "favorite": bool((g or {}).get("favorite")),
            "link": e.get("link") or (g or {}).get("link"),
            "note": e.get("note"),
        })
    out_events.sort(key=lambda e: (e["date"], e.get("time") or ""))
    return {"galleries": out_galleries, "events": out_events}


if __name__ == "__main__":
    sys.exit(run("art", fetch))
