"""Quick Bites: three casual Eastside counter spots each week from the owner's list.

No outside service is called. Rules (CLAUDE.md, Quick Bites):
  - Places come from config/quick-bites.json: Eastside only (neighborhoods from config/eastside.json), priced
    $ or $$, each with one or more kinds of food (tacos, burgers, pizza, sandwiches, noodles, other). 'paused'
    entries are skipped. The list may be empty: the section then says so.
  - Three picks per week (Monday to Sunday, Los Angeles time), kept all week; no repeats until every active
    place has been picked once; spread over neighborhoods and kinds, avoiding last week's picks. The check and
    the pick are shared with Drinks (drinks.py).
  - No distance weighting and no home location.

Run daily (it only picks once per week). Writes data/quick_bites.json, and data/quick_bites_pool.json (every
active place's card) for the page's food search and Refresh.
"""

from __future__ import annotations

import json
import sys

from common import DATA_DIR, load_config, run
from date_night import map_url
from drinks import check_list, types_of, week_of_picks

TYPES = ("tacos", "burgers", "pizza", "sandwiches", "noodles", "other")
PRICES = {"$", "$$"}


def check(cfg, hoods: set[str]) -> tuple[list[dict], int]:
    """The active places and the number of picks a week; stops with a clear message when the file is wrong."""
    return check_list(cfg, hoods, file="quick-bites.json", key="places", noun="places", types=TYPES, prices=PRICES,
                      required=("name", "address", "neighborhood", "type", "price"), allow_empty=True)


def card(b: dict) -> dict:
    """What the page shows for one place."""
    return {
        "name": b["name"],
        "neighborhood": b["neighborhood"],
        "area": b.get("area"),
        "types": types_of(b),
        "cuisine": b.get("cuisine"),
        "price": b.get("price"),
        "note": b.get("note"),
        "website": b.get("website"),
        "map": map_url(b),
    }


def fetch() -> dict:
    hoods = {h["name"] for h in load_config("eastside.json")["neighborhoods"]}
    places, per_week = check(load_config("quick-bites.json"), hoods)
    by_name = {b["name"]: b for b in places}
    picked = week_of_picks("quick_bites", places, per_week)

    # Every active place, card fields only: the page reads it when the search box or Refresh is used. The places
    # are already public in config/quick-bites.json; nothing here reveals a location.
    (DATA_DIR / "quick_bites_pool.json").write_text(json.dumps(
        {"week": picked["week"], "places": [card(b) for b in places]}, ensure_ascii=False, separators=(",", ":")) + "\n")

    return {
        "week": picked["week"],
        "picks": [card(by_name[n]) for n in picked["names"]],
        "pool_size": len(places),
        "counts": {t: sum(1 for b in places if t in types_of(b)) for t in TYPES},
        "left_this_cycle": picked["left_this_cycle"],
        "cycle_used": picked["cycle_used"],
        "history": picked["history"],
    }


if __name__ == "__main__":
    sys.exit(run("quick_bites", fetch))
