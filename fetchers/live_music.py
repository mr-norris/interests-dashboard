"""Live music (section 5): venue calendar links, plus shows from the hand-entered shows file.

No outside service is called. None of the owner's venues has a calendar feed (checked November 28, 2026),
so shows come from config/music-shows.json: nights the owner hears about, or what the owner's Muse agent
finds on Instagram (Muse runs outside this project; the dashboard never reads Instagram), plus JamBase
(data/jambase.json, written by fetchers/jambase.py just before this runs): tracked artists' LA County dates,
Despacio anywhere, and the next two weeks at the owner's venues. A hand-entered show wins over a JamBase
show on the same date at the same venue.

  - Weekly nights ("jazz every Thursday") are entered once and expanded into the window.
  - Shows by artists in config/live-artists.json (name, 'also' names, matched as whole words in the title
    or performers) go under "Your artists" however far ahead they are; the rest only in the next
    `window_days` (14).

Run daily. Writes data/live_music.json.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from common import DATA_DIR, load_config, run

LA = ZoneInfo("America/Los_Angeles")
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
HORIZON_DAYS = 400  # how far ahead one-off shows for tracked artists are kept


def words(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    return " " + " ".join("".join(ch if ch.isalnum() else " " for ch in s).split()) + " "


def load_venues() -> tuple[list[dict], int]:
    cfg = load_config("music-venues.json")
    venues = cfg.get("venues") if isinstance(cfg, dict) else None
    if not isinstance(venues, list) or not venues:
        raise SystemExit("config/music-venues.json needs a non-empty 'venues' list")
    for i, v in enumerate(venues, 1):
        if not v.get("name"):
            raise SystemExit(f"config/music-venues.json: venue {i} needs a 'name'")
        if not str(v.get("calendar_url", "")).startswith("https://"):
            raise SystemExit(f"config/music-venues.json: {v['name']} needs a 'calendar_url' starting with https://")
    return venues, int(cfg.get("window_days", 14))


def tracked_names() -> dict[str, str]:
    """Every name to look for (each artist's name and its 'also' names) → the artist's name to show."""
    cfg = load_config("live-artists.json")
    names = {}
    for a in cfg.get("artists", []):
        for n in [a["name"], *a.get("also", [])]:
            names[n] = a["name"]
    return names


def artist_kinds() -> dict[str, str]:
    """Artists with a 'kind' (Game Changer Wrestling and Lucha VaVOOM are "wrestling") → that kind, so their shows
    get the same label on the page whichever source found them."""
    return {a["name"]: a["kind"] for a in load_config("live-artists.json").get("artists", []) if a.get("kind")}


def kind_for(hits: list[str], kinds: dict[str, str]) -> str | None:
    return next((kinds[h] for h in hits if h in kinds), None)


def load_shows() -> list[dict]:
    cfg = load_config("music-shows.json")
    shows = cfg.get("shows") if isinstance(cfg, dict) else None
    if not isinstance(shows, list):
        raise SystemExit("config/music-shows.json needs a 'shows' list (it can be empty)")
    for i, s in enumerate(shows, 1):
        label = s.get("title") or f"entry {i}"
        for k in ("title", "venue", "time"):
            if not s.get(k):
                raise SystemExit(f"config/music-shows.json: {label} is missing '{k}'")
        if not HHMM.match(s["time"]) or (s.get("doors") and not HHMM.match(s["doors"])):
            raise SystemExit(f"config/music-shows.json: {label} times must look like 20:00")
        if bool(s.get("weekly")) == bool(s.get("date")):
            raise SystemExit(f"config/music-shows.json: {label} needs either 'weekly' (a day name) or 'date', not both")
        if s.get("weekly") and s["weekly"].lower() not in DAYS:
            raise SystemExit(f"config/music-shows.json: {label} 'weekly' should be a day name like Thursday")
        if s.get("link") and not str(s["link"]).startswith("https://"):
            raise SystemExit(f"config/music-shows.json: {label} link must start with https://")
        for k in ("date", "starts", "ends", *s.get("skip", [])):
            v = s.get(k) if k in ("date", "starts", "ends") else k
            if v:
                try:
                    date.fromisoformat(v)
                except ValueError:
                    raise SystemExit(f"config/music-shows.json: {label} has a date that isn't YYYY-MM-DD: {v}")
    return shows


def dates_for(show: dict, first: date, last: date) -> list[date]:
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


def at(day: date, hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(day, time(h, m), tzinfo=LA).isoformat()


def load_jambase() -> tuple[list[dict], dict]:
    try:
        f = json.loads((DATA_DIR / "jambase.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return [], {}
    return (f.get("data") or {}).get("events", []), f


def jambase_usage(f: dict) -> dict | None:
    """Calls used this JamBase billing period (as of the last run) against this dashboard's stop, for the page."""
    q = (f.get("data") or {}).get("quota") or {}
    if not isinstance(q.get("used_before_run"), int):
        return None
    return {"used": q["used_before_run"] + int(q.get("calls_this_run") or 0), "stop_at": q.get("stop_at"),
            "period_end": q.get("period_end"), "plan": q.get("plan")}


def fetch() -> dict:
    venues, window = load_venues()
    shows = load_shows()
    names = tracked_names()
    kinds = artist_kinds()
    today = datetime.now(LA).date()
    soon = today + timedelta(days=window)
    horizon = today + timedelta(days=HORIZON_DAYS)
    known = {v["name"] for v in venues}

    out = []
    for s in shows:
        # Tribute acts ("Peenus (Ween tribute)") aren't the artist, so they don't count as a match.
        performers = [p for p in s.get("performers", []) if " tribute " not in words(p)]
        hay = words(" ".join([s["title"] if " tribute " not in words(s["title"]) else "", *performers]))
        hits = sorted({artist for n, artist in names.items() if words(n) in hay})
        last = horizon if (hits and s.get("date")) else soon  # weekly nights only ever fill the window
        if s["venue"] not in known:
            print(f"[live_music] {s['title']}: venue '{s['venue']}' isn't in config/music-venues.json; shown anyway", file=sys.stderr)
        for d in dates_for(s, today, last):
            out.append({
                "title": s["title"],
                "venue": s["venue"],
                "start": at(d, s["time"]),
                "doors": at(d, s["doors"]) if s.get("doors") else None,
                "cover": s.get("cover"),
                "performers": s.get("performers", []),
                "link": s.get("link"),
                "recurring": bool(s.get("weekly")),
                "tracked": hits,
                "kind": s.get("kind") or kind_for(hits, kinds),
                "source": "manual",
            })

    # Venue pages (venue_pages.py): shows read from a venue's own calendar, which lists more than JamBase
    # (trivia, comedy, free nights). For those venues the page is used instead of JamBase.
    try:
        vp = json.loads((DATA_DIR / "venue_pages.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        vp = {}
    page_venues = set((vp.get("venues") or {}).keys())
    manual_keys = {(x["start"][:10], words(x["venue"])) for x in out}
    for s in vp.get("shows", []):
        day = s["start"][:10]
        perf = [p for p in s.get("performers", []) if " tribute " not in words(p)]
        hay = words(" ".join([s["title"] if " tribute " not in words(s["title"]) else "", *perf]))
        hits = sorted({artist for n, artist in names.items() if words(n) in hay})
        if day < today.isoformat() or (day > soon.isoformat() and not hits):
            continue
        if (day, words(s["venue"])) in manual_keys:
            continue
        out.append({"title": s["title"], "venue": s["venue"], "start": s["start"], "doors": None, "cover": s.get("cover"),
                    "performers": s.get("performers", []), "link": s.get("link"), "recurring": False, "tracked": hits,
                    "kind": s.get("kind") or kind_for(hits, kinds), "source": "venue page"})
    manual_keys = {(x["start"][:10], words(x["venue"])) for x in out if x.get("source") == "manual"}

    # JamBase: tracked artists however far ahead; other shows at the owner's venues only inside the window.
    jb_events, jb_file = load_jambase()
    jb_count = 0
    for e in jb_events:
        day = e["start"][:10]
        # JamBase links shows to tracked artists by its artist IDs; also match their names and 'also' names in
        # the title and performers, for shows billed differently (Gibby Haynes as "Love, Gibby").
        eb_perf = [p for p in e.get("performers", []) if " tribute " not in words(p)]
        hay = words(" ".join([e.get("title", "") if " tribute " not in words(e.get("title", "")) else "", *eb_perf]))
        tracked = sorted(set(e.get("tracked") or []) | {artist for n, artist in names.items() if words(n) in hay})
        if day < today.isoformat() or not (tracked or (e.get("at_followed_venue") and day <= soon.isoformat())):
            continue
        if (day, words(e.get("venue") or "")) in manual_keys or (e.get("venue") in page_venues):
            continue  # a hand-entered show wins that night; a venue read from its own page doesn't need JamBase
        venue = e.get("venue") or "Venue TBA"
        if e.get("anywhere"):
            venue = ", ".join(x for x in (venue, e.get("city"), e.get("country")) if x)
        elif venue not in known and e.get("city"):
            venue = f"{venue}, {e['city']}"
        performers = [p for p in e.get("performers", []) if words(p) != words(e["title"])]
        out.append({
            "title": e["title"],
            "venue": venue,
            "start": e["start"],
            "doors": e.get("doors"),
            "cover": None,
            "tz": e.get("tz") if e.get("anywhere") else None,
            "performers": performers[:6] + ([f"+{len(performers) - 6} more"] if len(performers) > 6 else []),
            "link": e.get("ticket_link") or e.get("link"),  # straight to the ticket seller when JamBase has one
            "seller": e.get("seller"),
            "recurring": False,
            "tracked": tracked,
            "kind": kind_for(tracked, kinds),
            "status": e.get("status") if e.get("status") not in (None, "scheduled") else None,
            "source": "jambase",
        })
        jb_count += 1
    out.sort(key=lambda x: datetime.fromisoformat(x["start"]))
    return {
        "window_days": window,
        "jambase": {"shows": jb_count, "fetched_at": jb_file.get("fetched_at"), "error": jb_file.get("error"),
                    "usage": jambase_usage(jb_file)} if jb_file else None,
        "shows": out,
        "venues": [{"name": v["name"], "neighborhood": v.get("neighborhood"), "calendar_url": v["calendar_url"],
                    "pop_in": bool(v.get("pop_in"))} for v in venues],
    }


if __name__ == "__main__":
    sys.exit(run("live_music", fetch))
