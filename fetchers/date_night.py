"""Date night (section 2): three Eastside restaurant picks each week from the owner's candidate list.

No outside service is called. Rules (CLAUDE.md, Restaurants):
  - Candidates come from config/date-night-candidates.json: Eastside only (neighborhoods from
    config/eastside.json), price $$ and up, tagged new or proven. 'paused' entries are skipped.
  - Three picks per week (Monday to Sunday, Los Angeles time), stored with their week so the page shows
    the same picks all week. A run later in the week keeps them; nothing is re-picked on page load.
  - No restaurant repeats until every active candidate has been picked once (a "cycle").
  - Each week mixes new and proven places and spreads across neighborhoods where the pool allows.
  - No distance weighting (the owner chose not to use a home location).
  - Eastside opening stories from the New restaurants section that aren't on the list yet are passed
    along as suggestions for the owner to consider adding.

Run daily (it only picks once per week). Writes data/date_night.json.
"""

from __future__ import annotations

import json
import random
import re
import sys
import unicodedata
import urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from common import DATA_DIR, eastside_buttons, load_config, run
from restaurants import closing_matches, watched_places

LA = ZoneInfo("America/Los_Angeles")
PRICES = {"$$", "$$$", "$$$$"}
TAGS = {"new", "proven"}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in s).split())


def load_candidates() -> tuple[list[dict], int]:
    cfg = load_config("date-night-candidates.json")
    cands = cfg.get("candidates") if isinstance(cfg, dict) else None
    if not isinstance(cands, list) or not cands:
        raise SystemExit("config/date-night-candidates.json needs a non-empty 'candidates' list")
    hoods = {h["name"] for h in load_config("eastside.json")["neighborhoods"]}
    problems, seen = [], set()
    for i, c in enumerate(cands, 1):
        label = c.get("name") or f"entry {i}"
        for k in ("name", "address", "neighborhood", "price", "tag"):
            if not c.get(k):
                problems.append(f"{label} is missing '{k}'")
        if c.get("neighborhood") and c["neighborhood"] not in hoods:
            problems.append(f"{label}: neighborhood '{c['neighborhood']}' isn't one of the Eastside neighborhoods in config/eastside.json")
        if c.get("price") and c["price"] not in PRICES:
            problems.append(f"{label}: price must be $$, $$$ or $$$$ (never $)")
        if c.get("tag") and c["tag"] not in TAGS:
            problems.append(f"{label}: tag must be new or proven")
        if c.get("reservations") and c["reservations"] not in ("walk-in", "phone"):
            problems.append(f"{label}: reservations must be walk-in or phone (or leave it out and give a booking link)")
        for k in ("website", "booking"):
            if c.get(k) and not str(c[k]).startswith("https://"):
                problems.append(f"{label}: {k} must start with https://")
        key = norm(c.get("name", ""))
        if key in seen:
            problems.append(f"{label} is listed twice")
        seen.add(key)
    if problems:
        raise SystemExit("config/date-night-candidates.json: " + "; ".join(problems[:6]))
    per_week = int(cfg.get("picks_per_week", 3))
    active = [c for c in cands if not c.get("paused")]
    if len(active) < per_week:
        raise SystemExit(f"config/date-night-candidates.json has {len(active)} active candidates; it needs at least {per_week}")
    return active, per_week


def choose(available: list[dict], n: int, rng: random.Random, avoid: set[str]) -> list[dict]:
    """Pick n: at least one new and one proven when both exist, different neighborhoods where possible,
    and nothing from `avoid` (last week's picks) unless there's no other way."""
    pool = available[:]
    rng.shuffle(pool)
    pool.sort(key=lambda c: c["name"] in avoid)  # stable: last week's picks go to the back
    picks: list[dict] = []

    def take(pred) -> None:
        for c in pool:
            if c not in picks and pred(c):
                picks.append(c)
                return

    used_hoods = lambda: {p["neighborhood"] for p in picks}  # noqa: E731
    for tag in ("new", "proven"):
        if len(picks) < n and any(c["tag"] == tag for c in pool):
            take(lambda c, t=tag: c["tag"] == t and c["neighborhood"] not in used_hoods())
            if not any(p["tag"] == tag for p in picks):
                take(lambda c, t=tag: c["tag"] == t)
    while len(picks) < n:
        before = len(picks)
        take(lambda c: c["neighborhood"] not in used_hoods())
        if len(picks) == before:
            take(lambda c: True)
        if len(picks) == before:
            break
    return picks


def card(c: dict) -> dict:
    """What the page shows for one place."""
    return {
        "name": c["name"],
        "neighborhood": c["neighborhood"],
        "area": c.get("area"),
        "price": c["price"],
        "tag": c["tag"],
        "cuisine": c.get("cuisine"),
        "note": c.get("note"),
        "website": c.get("website"),
        "booking": c.get("booking"),
        "reservations": c.get("reservations"),
        "phone": c.get("phone"),
        "map": map_url(c),
    }


def map_url(c: dict) -> str:
    q = f"{c['name']}, {c['address']}, Los Angeles, CA"
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)


def leads(cands: list[dict]) -> list[dict]:
    """Eastside opening, review and feature stories from data/restaurants.json whose headline names no candidate
    and no place on the three lists, paused ones included, in the story's neighborhood. place_flags.py opens an
    issue for each; the page lists the newest five."""
    try:
        stories = (json.loads((DATA_DIR / "restaurants.json").read_text()).get("data") or {}).get("stories", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    names = [norm(c["name"]) for c in cands]
    listed = watched_places() + watched_places(paused=True)
    out = []
    for s in stories:
        if not s.get("eastside") or s.get("kind") not in ("Opening", "Review", "Feature"):
            continue
        title = f" {norm(s['title'])} "
        if any(f" {n} " in title for n in names) or any(
                p["neighborhood"] in s["eastside"] for p in closing_matches(s["title"], s["eastside"], listed)):
            continue
        out.append({"title": s["title"], "link": s["link"], "eastside": s["eastside"], "published": s["published"],
                    "source": s.get("source", "Eater LA")})
    return out


def fetch() -> dict:
    cands, per_week = load_candidates()
    by_name = {c["name"]: c for c in cands}
    today = datetime.now(LA).date()
    week = today - timedelta(days=today.weekday())  # Monday

    try:
        prev = json.loads((DATA_DIR / "date_night.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    history = prev.get("history", [])
    cycle_used = [n for n in prev.get("cycle_used", []) if n in by_name]

    current = next((h for h in history if h["week"] == week.isoformat()), None)
    if current and all(n in by_name for n in current["picks"]) and len(current["picks"]) == per_week:
        names = current["picks"]
        repicked = False
    else:
        history = [h for h in history if h["week"] != week.isoformat()]
        last_week = set(history[-1]["picks"]) if history else set()
        available = [c for c in cands if c["name"] not in cycle_used]
        rng = random.Random(f"date-night-{week.isoformat()}")
        if len(available) < per_week:
            # Everyone has had a turn: finish the old cycle with its leftovers, and start the new cycle
            # with the rest of this week's picks (only those count as used in the new cycle).
            leftovers = available
            fill = choose([c for c in cands if c not in leftovers], per_week - len(leftovers), rng, last_week)
            chosen = leftovers + fill
            cycle_used = [c["name"] for c in fill]
        else:
            chosen = choose(available, per_week, rng, last_week)
            cycle_used = cycle_used + [c["name"] for c in chosen]
        names = [c["name"] for c in chosen]
        history.append({"week": week.isoformat(), "picks": names})
        repicked = True

    picks = [card(by_name[n]) for n in names]
    # Every active candidate, card fields only, for the page's "Show 3 others" button (owner, November 30, 2026).
    # A separate file, so the page loads it only when the button is pressed. The candidates are already public in
    # config/date-night-candidates.json; nothing here reveals a location.
    (DATA_DIR / "date_night_pool.json").write_text(json.dumps(
        {"week": week.isoformat(), "candidates": [card(c) for c in cands]}, ensure_ascii=False, separators=(",", ":")) + "\n")
    if repicked:
        print(f"[date_night] picks for the week of {week.isoformat()}: {', '.join(names)}", file=sys.stderr)

    return {
        "week": week.isoformat(),
        # The page's neighborhood filter buttons (issue #27): a label and the neighborhoods it covers.
        "neighborhoods": eastside_buttons(),
        "picks": picks,
        "pool_size": len(cands),
        "left_this_cycle": len([c for c in cands if c["name"] not in cycle_used]),
        "cycle_used": cycle_used,
        "history": history[-52:],
        "suggestions": leads(cands)[:5],
    }


if __name__ == "__main__":
    sys.exit(run("date_night", fetch))
