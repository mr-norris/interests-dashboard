"""Comedy in LA (section 4): a link card to each venue's own calendar.

The owner chose links only on November 28, 2026 (no show list, no tracked comedians), so this
fetcher calls no outside service. It validates config/comedy-venues.json and writes the cards.

Run daily. Writes data/comedy.json.
"""

from __future__ import annotations

import sys

from common import eastside_hood, eastside_names, load_config, run


def fetch() -> dict:
    cfg = load_config("comedy-venues.json")
    venues = cfg.get("venues") if isinstance(cfg, dict) else None
    hoods = eastside_names()
    if not isinstance(venues, list) or not venues:
        raise SystemExit("config/comedy-venues.json needs a non-empty 'venues' list")
    cards, seen = [], set()
    for i, v in enumerate(venues, 1):
        name = v.get("name")
        if not name:
            raise SystemExit(f"config/comedy-venues.json: venue {i} needs a 'name'")
        if name in seen:
            raise SystemExit(f"config/comedy-venues.json: {name} is listed twice")
        seen.add(name)
        url = v.get("calendar_url") or ""
        if not url.startswith("https://"):
            raise SystemExit(f"config/comedy-venues.json: {name} needs a 'calendar_url' starting with https://")
        cards.append({
            "name": name,
            "neighborhood": v.get("neighborhood"),
            "hood": eastside_hood(v.get("neighborhood"), hoods),  # for the page's neighborhood filter
            "calendar_url": url,
            "only_show": v.get("only_show"),
        })
    return {"venues": cards}


if __name__ == "__main__":
    sys.exit(run("comedy", fetch))
