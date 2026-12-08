"""Drinks: three Eastside bar picks each week from the owner's list (issue #28).

No outside service is called. Rules (CLAUDE.md, Drinks):
  - Bars come from config/drinks.json: Eastside only (neighborhoods from config/eastside.json), each with one
    or more types (wine, cocktails, beer, bars). 'paused' entries are skipped.
  - Three picks per week (Monday to Sunday, Los Angeles time), stored with their week so the page shows the
    same picks all week. A run later in the week keeps them; nothing is re-picked on page load.
  - No bar repeats until every active bar has been picked once (a "cycle").
  - Each week spreads across neighborhoods and types where the list allows, and avoids last week's picks.
  - No distance weighting and no home location.

Run daily (it only picks once per week). Writes data/drinks.json, and data/drinks_pool.json (every active
bar's card) for the page's filter buttons and Refresh.
"""

from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from common import DATA_DIR, load_config, run
from date_night import map_url, norm

LA = ZoneInfo("America/Los_Angeles")
TYPES = ("wine", "cocktails", "beer", "bars")
PRICES = {"$", "$$", "$$$", "$$$$"}


def types_of(bar: dict) -> list[str]:
    """A bar's types as a list: 'type' may be one word or a list, most fitting first."""
    t = bar.get("type")
    return [t] if isinstance(t, str) else list(t) if isinstance(t, list) else []


def check(cfg, hoods: set[str]) -> tuple[list[dict], int]:
    """The active bars and the number of picks a week; stops with a clear message when the file is wrong."""
    bars = cfg.get("bars") if isinstance(cfg, dict) else None
    if not isinstance(bars, list) or not bars:
        raise SystemExit("config/drinks.json needs a non-empty 'bars' list")
    problems, seen = [], set()
    for i, b in enumerate(bars, 1):
        if not isinstance(b, dict):
            problems.append(f"entry {i} isn't an object")
            continue
        label = b.get("name") or f"entry {i}"
        for k in ("name", "address", "neighborhood", "type"):
            if not b.get(k):
                problems.append(f"{label} is missing '{k}'")
        if b.get("neighborhood") and b["neighborhood"] not in hoods:
            problems.append(f"{label}: neighborhood '{b['neighborhood']}' isn't one of the Eastside neighborhoods in config/eastside.json")
        kinds = types_of(b)
        if b.get("type") and (not kinds or any(k not in TYPES for k in kinds) or len(set(kinds)) != len(kinds)):
            problems.append(f"{label}: type must be one or more of {', '.join(TYPES)}")
        if b.get("price") and b["price"] not in PRICES:
            problems.append(f"{label}: price must be $, $$, $$$ or $$$$ (or leave it out)")
        for k in ("website", "booking"):
            if b.get(k) and not str(b[k]).startswith("https://"):
                problems.append(f"{label}: {k} must start with https://")
        key = norm(str(b.get("name", "")))
        if key and key in seen:
            problems.append(f"{label} is listed twice")
        seen.add(key)
    if problems:
        raise SystemExit("config/drinks.json: " + "; ".join(problems[:6]))
    per_week = int(cfg.get("picks_per_week", 3))
    active = [b for b in bars if not b.get("paused")]
    if len(active) < per_week:
        raise SystemExit(f"config/drinks.json has {len(active)} active bars; it needs at least {per_week}")
    return active, per_week


def load_bars() -> tuple[list[dict], int]:
    hoods = {h["name"] for h in load_config("eastside.json")["neighborhoods"]}
    return check(load_config("drinks.json"), hoods)


def choose(available: list[dict], n: int, rng: random.Random, avoid: set[str]) -> list[dict]:
    """Pick n: different neighborhoods and different (first) types where the list allows, and nothing from
    `avoid` (last week's picks) unless there's no other way."""
    pool = available[:]
    rng.shuffle(pool)
    picks: list[dict] = []

    def take(pred) -> bool:
        for b in pool:
            if b not in picks and pred(b):
                picks.append(b)
                return True
        return False

    fresh = lambda b: b["name"] not in avoid  # noqa: E731
    new_hood = lambda b: b["neighborhood"] not in {p["neighborhood"] for p in picks}  # noqa: E731
    new_type = lambda b: types_of(b)[0] not in {types_of(p)[0] for p in picks}  # noqa: E731
    while len(picks) < n:
        if not (take(lambda b: fresh(b) and new_hood(b) and new_type(b))
                or take(lambda b: fresh(b) and new_hood(b))
                or take(fresh)
                or take(lambda b: new_hood(b) and new_type(b))
                or take(lambda b: True)):
            break
    return picks


def card(b: dict) -> dict:
    """What the page shows for one bar."""
    return {
        "name": b["name"],
        "neighborhood": b["neighborhood"],
        "area": b.get("area"),
        "types": types_of(b),
        "price": b.get("price"),
        "note": b.get("note"),
        "website": b.get("website"),
        "booking": b.get("booking"),
        "map": map_url(b),
    }


def fetch() -> dict:
    bars, per_week = load_bars()
    by_name = {b["name"]: b for b in bars}
    today = datetime.now(LA).date()
    week = today - timedelta(days=today.weekday())  # Monday

    try:
        prev = json.loads((DATA_DIR / "drinks.json").read_text()).get("data") or {}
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
        available = [b for b in bars if b["name"] not in cycle_used]
        rng = random.Random(f"drinks-{week.isoformat()}")
        if len(available) < per_week:
            # Everyone has had a turn: finish the old cycle with its leftovers, and start the new cycle
            # with the rest of this week's picks (only those count as used in the new cycle).
            leftovers = available
            fill = choose([b for b in bars if b not in leftovers], per_week - len(leftovers), rng, last_week)
            chosen = leftovers + fill
            cycle_used = [b["name"] for b in fill]
        else:
            chosen = choose(available, per_week, rng, last_week)
            cycle_used = cycle_used + [b["name"] for b in chosen]
        names = [b["name"] for b in chosen]
        history.append({"week": week.isoformat(), "picks": names})
        repicked = True

    # Every active bar, card fields only: the page reads it when a filter or Refresh is pressed. The bars are
    # already public in config/drinks.json; nothing here reveals a location.
    (DATA_DIR / "drinks_pool.json").write_text(json.dumps(
        {"week": week.isoformat(), "bars": [card(b) for b in bars]}, ensure_ascii=False, separators=(",", ":")) + "\n")
    if repicked:
        print(f"[drinks] picks for the week of {week.isoformat()}: {', '.join(names)}", file=sys.stderr)

    return {
        "week": week.isoformat(),
        "picks": [card(by_name[n]) for n in names],
        "pool_size": len(bars),
        "counts": {t: sum(1 for b in bars if t in types_of(b)) for t in TYPES},
        "left_this_cycle": len([b for b in bars if b["name"] not in cycle_used]),
        "cycle_used": cycle_used,
        "history": history[-52:],
    }


if __name__ == "__main__":
    sys.exit(run("drinks", fetch))
