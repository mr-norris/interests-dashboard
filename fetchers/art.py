"""Art galleries and openings, for the Before/After Dinner section (supports date night).

No outside service is called. Galleries and their openings are found by Muse, the owner's Instagram agent,
and added to config/galleries.json by pull request (see MUSE.md); the owner can add to it too. This
validates the file and writes what the page needs:
  - every gallery, sorted by neighborhood then name, with 'favorite' (set by the owner, not Muse) passed
    through so the page can keep favorites' openings on their own rows when a night gets busy;
  - events that haven't ended: openings and one-day events from today on, and exhibitions still on view
    (their 'ends' date is today or later), up to `AHEAD_DAYS` out.

Watched artists (the owner's list, 'artists' at the top of the file): an event whose title or 'artists' list
names one of them, as whole words, carries that name in 'picks', and the page lists it under My Picks. Such
an event is kept however far ahead it is, as tracked artists' concerts are.

Each event carries a neighborhood: its own 'neighborhood' when it has one (for a gallery with more than one
Los Angeles space), otherwise its gallery's. A sub-area the Eastside list files under a neighborhood is
written as that neighborhood (Chinatown and the Arts District become Downtown LA), so the page has one name
for each place. Galleries and events left with none are listed in the job output.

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


def squash(text: str) -> str:
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def eastside_names() -> dict:
    """Every name and variant in config/eastside.json, squashed, mapped to its neighborhood's name."""
    cfg = load_config("eastside.json")
    return {squash(n): hood["name"] for hood in cfg.get("neighborhoods", []) for n in [hood["name"], *hood.get("names", [])]}


def neighborhood(item: dict, label: str, names: dict) -> str | None:
    """An entry's 'neighborhood', as the page names it; None when it has none."""
    raw = item.get("neighborhood")
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise SystemExit(f"config/galleries.json: {label} neighborhood must be a name, like \"Highland Park\"")
    return names.get(squash(raw), raw.strip())


def words(text: str) -> str:
    """Lower case, letters and digits only, one space between words: for matching names as whole words."""
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text.casefold()).split())


def watched(cfg: dict) -> list[str]:
    """The owner's watched artists ('artists' at the top of config/galleries.json), checked."""
    raw = cfg.get("artists", [])
    if not isinstance(raw, list):
        raise SystemExit("config/galleries.json: 'artists' must be a list, like [{ \"name\": \"Raymond Pettibon\" }]")
    names, seen = [], set()
    for i, a in enumerate(raw, 1):
        name = (a.get("name") if isinstance(a, dict) else None) or ""
        if not isinstance(name, str) or not name.strip():
            raise SystemExit(f"config/galleries.json: watched artist {i} needs a 'name'")
        if words(name) in seen:
            raise SystemExit(f"config/galleries.json: {name.strip()} is in 'artists' twice")
        seen.add(words(name))
        names.append(name.strip())
    return names


def picks_for(event: dict, artists: list[str]) -> list[str]:
    """The watched artists an event names, in its title or its 'artists' list, as whole words."""
    texts = [f" {words(t)} " for t in [event.get("title") or "", *(event.get("artists") or [])]]
    return [a for a in artists if any(f" {words(a)} " in t for t in texts)]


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

    artists = watched(cfg)
    names = eastside_names()
    eastside = set(names.values())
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
        if "address" in g and (not isinstance(g["address"], str) or not g["address"].strip()):
            raise SystemExit(f"config/galleries.json: {name} address must be a street address")
        out_galleries.append({**{k: g.get(k) for k in ("name", "address", "link", "note")},
                              "neighborhood": neighborhood(g, name, names), "favorite": bool(g.get("favorite"))})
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
        shown = e.get("artists")
        if shown is not None and (not isinstance(shown, list) or not all(isinstance(x, str) and x.strip() for x in shown)):
            raise SystemExit(f"config/galleries.json: {label} artists must be a list of names, like [\"Raymond Pettibon\"]")
        own = neighborhood(e, label, names)
        picks = picks_for(e, artists)
        if ends < today or (start > last and not picks):
            continue
        g = next((x for x in out_galleries if x["name"].casefold() == e["gallery"].casefold()), None)
        out_events.append({
            "title": e["title"],
            "gallery": e["gallery"],
            "neighborhood": own or (g or {}).get("neighborhood"),
            # The same name when it's one of the Eastside neighborhoods, else None: what the page's filter compares.
            "hood": (own or (g or {}).get("neighborhood")) if (own or (g or {}).get("neighborhood")) in eastside else None,
            "date": start.isoformat(),
            "time": e.get("time"),
            "ends": ends.isoformat() if e.get("ends") else None,
            "kind": kind,
            "favorite": bool((g or {}).get("favorite")),
            "link": e.get("link") or (g or {}).get("link"),
            "note": e.get("note"),
            "picks": picks,
        })
    out_events.sort(key=lambda e: (e["date"], e.get("time") or ""))

    bare = [g["name"] for g in out_galleries if not g["neighborhood"]]
    if bare:
        print(f"[art] {len(bare)} galleries have no neighborhood: {', '.join(bare)}", file=sys.stderr)
    lost = [f"{e['title']} ({e['gallery']})" for e in out_events if not e["neighborhood"]]
    if lost:
        print(f"[art] {len(lost)} events have no neighborhood (set one on the event or its gallery): "
              f"{'; '.join(lost)}", file=sys.stderr)
    return {"galleries": out_galleries, "events": out_events}


if __name__ == "__main__":
    sys.exit(run("art", fetch))
