"""Comedy in LA (section 4): shows at the owner's venues in the next two weeks, and a link card per venue.

The venue audit (config/comedy-venues.json, November 28, 2026) found no official feed or keyless API at
any of the seven venues, so this fetcher calls no outside service yet. It:
  - expands hand-entered shows from config/manual-shows.json (weekly or one-off) into the window,
  - marks shows whose lineup or title names a comedian in config/comedians.json,
  - passes each venue's calendar link through for its link card.
Venue fetchers (Eventbrite, Ticketmaster) can add shows here later.

Run daily. Writes data/comedy.json.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from common import load_config, run

LA = ZoneInfo("America/Los_Angeles")
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in s).split())


def load_venues() -> tuple[list[dict], int]:
    cfg = load_config("comedy-venues.json")
    venues = cfg.get("venues") if isinstance(cfg, dict) else None
    if not isinstance(venues, list) or not venues:
        raise SystemExit("config/comedy-venues.json needs a non-empty 'venues' list")
    for i, v in enumerate(venues, 1):
        if not v.get("name"):
            raise SystemExit(f"config/comedy-venues.json: venue {i} needs a 'name'")
        if v.get("calendar_url") and not str(v["calendar_url"]).startswith("https://"):
            raise SystemExit(f"config/comedy-venues.json: {v['name']} calendar_url must start with https://")
    return venues, int(cfg.get("window_days", 14))


def load_comedians() -> list[str]:
    cfg = load_config("comedians.json")
    people = cfg.get("comedians") if isinstance(cfg, dict) else None
    if not isinstance(people, list):
        raise SystemExit("config/comedians.json needs a 'comedians' list (it can be empty)")
    names, seen = [], set()
    for i, c in enumerate(people, 1):
        name = c.get("name") if isinstance(c, dict) else c
        if not isinstance(name, str) or not name.strip():
            raise SystemExit(f"config/comedians.json: entry {i} needs a 'name'")
        if norm(name) in seen:
            raise SystemExit(f"config/comedians.json: {name} is listed twice")
        seen.add(norm(name))
        names.append(name.strip())
    return names


def load_manual(section: str) -> list[dict]:
    cfg = load_config("manual-shows.json")
    shows = cfg.get("shows") if isinstance(cfg, dict) else None
    if not isinstance(shows, list):
        raise SystemExit("config/manual-shows.json needs a 'shows' list (it can be empty)")
    out = []
    for i, s in enumerate(shows, 1):
        if s.get("section") != section:
            continue
        label = s.get("title") or f"entry {i}"
        for k in ("title", "venue", "time"):
            if not s.get(k):
                raise SystemExit(f"config/manual-shows.json: {label} is missing '{k}'")
        if not HHMM.match(s["time"]) or (s.get("doors") and not HHMM.match(s["doors"])):
            raise SystemExit(f"config/manual-shows.json: {label} times must look like 20:00")
        if bool(s.get("weekly")) == bool(s.get("date")):
            raise SystemExit(f"config/manual-shows.json: {label} needs either 'weekly' (a day name) or 'date', not both")
        if s.get("weekly") and s["weekly"].lower() not in DAYS:
            raise SystemExit(f"config/manual-shows.json: {label} 'weekly' should be a day name like Thursday")
        if s.get("link") and not str(s["link"]).startswith("https://"):
            raise SystemExit(f"config/manual-shows.json: {label} link must start with https://")
        for k in ("date", "starts", "ends"):
            if s.get(k):
                try:
                    date.fromisoformat(s[k])
                except ValueError:
                    raise SystemExit(f"config/manual-shows.json: {label} '{k}' should be YYYY-MM-DD")
        out.append(s)
    return out


def at(day: date, hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(day, time(h, m), tzinfo=LA).isoformat()


def expand(show: dict, first: date, last: date) -> list[date]:
    if show.get("date"):
        d = date.fromisoformat(show["date"])
        return [d] if first <= d <= last else []
    target = DAYS.index(show["weekly"].lower())
    starts = date.fromisoformat(show["starts"]) if show.get("starts") else first
    ends = date.fromisoformat(show["ends"]) if show.get("ends") else last
    skip = {date.fromisoformat(x) for x in show.get("skip", [])}
    d = first + timedelta(days=(target - first.weekday()) % 7)
    out = []
    while d <= last:
        if starts <= d <= ends and d not in skip:
            out.append(d)
        d += timedelta(days=7)
    return out


def tracked_in(show: dict, comedians: list[str]) -> tuple[list[str], str | None]:
    """Tracked comedians in the lineup (exact names), else in the title. Returns (names, how)."""
    lineup = {norm(p) for p in show.get("performers") or []}
    hits = [c for c in comedians if norm(c) in lineup]
    if hits:
        return hits, "lineup"
    title = f" {norm(show['title'])} "
    hits = [c for c in comedians if f" {norm(c)} " in title]
    return (hits, "title") if hits else ([], None)


def fetch() -> dict:
    venues, window = load_venues()
    comedians = load_comedians()
    manual = load_manual("comedy")
    names = {v["name"] for v in venues}

    today = datetime.now(LA).date()
    last = today + timedelta(days=window)
    shows = []
    for s in manual:
        if s["venue"] not in names:
            print(f"[comedy] {s['title']}: venue '{s['venue']}' isn't in config/comedy-venues.json; shown anyway", file=sys.stderr)
        hits, how = tracked_in(s, comedians)
        for d in expand(s, today, last):
            shows.append({
                "title": s["title"],
                "venue": s["venue"],
                "start": at(d, s["time"]),
                "doors": at(d, s["doors"]) if s.get("doors") else None,
                "performers": s.get("performers") or [],
                "price": s.get("price"),
                "link": s.get("link"),
                "source": "manual",
                "recurring": bool(s.get("weekly")),
                "tracked": hits,
                "tracked_by": how,
            })
    shows.sort(key=lambda x: x["start"])

    return {
        "window_days": window,
        "shows": shows,
        "venues": [
            {"name": v["name"], "neighborhood": v.get("neighborhood"), "calendar_url": v.get("calendar_url"),
             "only_show": v.get("only_show"), "automated": False}
            for v in venues
        ],
        "tracked_comedians": len(comedians),
    }


if __name__ == "__main__":
    sys.exit(run("comedy", fetch))
