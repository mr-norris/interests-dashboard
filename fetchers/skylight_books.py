"""Talks: Skylight Books' in-store author events, from the store's RSVP listing on Humanitix (issue #56).

The owner asked for Skylight Books (1818 N Vermont Ave, Los Feliz) as a talks source on December 29, 2026.
Checked the same day:
  - The store's own site (skylightbooks.com/events) answers a plain request with a bot check's page (HTTP 403,
    "Just a moment..."), its robots.txt included. That isn't worked around (rule 4), so the site is not read.
  - The store takes RSVPs for its in-store events on Humanitix, a ticketing service, and its listing page
    there (events.humanitix.com/host/skylight-books) carries each event as schema.org data: name, start,
    place, status and the RSVP link; 12 events a page, about three weeks ahead. No key and no cost. Humanitix
    has an API, but only for a host's own key.
  - Humanitix's robots.txt allows everything. **Its terms bar reading its sites by automated means without
    written permission; the owner chose to read the listing anyway.**

One request a day reads the listing's first page. What is kept:
  - Only a listing named as the store names its RSVPs, "RSVP for <who> at Skylight Books <date>": an author
    reading or conversation, which the owner counts as a talk. The row's title is <who>. Anything named another
    way (a ticketed tarot session was one) is left out and listed in the job output and under 'left_out', not
    guessed.
  - Only events that are scheduled, in person and at the store's address ('address' in
    config/skylight-books.json); the rest are left out and listed too.
Only the name, start time, RSVP link and whether the RSVP is free are kept; never the description or the
picture.

Not on that listing, so not on the page: the store's book clubs, events with no RSVP, and events it holds or
sells somewhere else.

Every kept event goes in the data; live_music.py puts the ones inside the week into the merged list, where
the page shows them under Before/After Dinner's Talks button and the Los Feliz button.

Run daily, before live_music.py. Writes data/skylight_books.json. If Humanitix ever refuses the job, rule 4
applies: stop, don't work around it.
"""

from __future__ import annotations

import html
import json
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from common import empty_page_note, get_page, load_config, run

LA = ZoneInfo("America/Los_Angeles")
CONFIG = "config/skylight-books.json"


def settings(cfg: dict) -> dict:
    """config/skylight-books.json, checked. Stops with a message naming the field when something is off."""
    if not isinstance(cfg, dict):
        raise SystemExit(f"{CONFIG}: should be an object with 'listing', 'venue', 'neighborhood' and 'address'")
    out = {}
    for key in ("listing", "venue", "neighborhood", "address"):
        if not isinstance(cfg.get(key), str) or not cfg[key].strip():
            raise SystemExit(f"{CONFIG}: '{key}' is missing or empty")
        out[key] = cfg[key].strip()
    if not out["listing"].startswith("https://"):
        raise SystemExit(f"{CONFIG}: 'listing' should be an https link to the store's RSVP listing")
    return out


# ---------- reading the listing ----------

def as_list(x) -> list:
    return x if isinstance(x, list) else [] if x is None else [x]


def start_time(value) -> datetime | None:
    """'2027-01-12T19:00:00-0800' in Los Angeles time, or None when it has no time of day or can't be read."""
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})(?::\d{2}(?:\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?", str(value or "").strip())
    if not m:
        return None
    zone = m.group(2) or ""
    zone = "+00:00" if zone == "Z" else zone if ":" in zone or not zone else f"{zone[:3]}:{zone[3:]}"
    try:
        when = datetime.fromisoformat(m.group(1) + zone)
    except ValueError:
        return None
    return (when if when.tzinfo else when.replace(tzinfo=LA)).astimezone(LA)


def listing(page: str) -> list[dict]:
    """Every event in the listing page's schema.org data: name, start, link, place, street address, whether it
    is scheduled and in person, and whether its RSVP is free."""
    found = []
    for block in re.findall(r"(?is)<script[^>]*type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>", page):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        for doc in as_list(data):
            if not isinstance(doc, dict) or doc.get("@type") != "ItemList":
                continue
            for el in as_list(doc.get("itemListElement")):
                item = el.get("item") if isinstance(el, dict) else None
                if not isinstance(item, dict) or item.get("@type") != "Event":
                    continue
                place = item.get("location") if isinstance(item.get("location"), dict) else {}
                address = place.get("address")
                street = address.get("streetAddress") if isinstance(address, dict) else address
                prices = [o.get("price") for o in as_list(item.get("offers")) if isinstance(o, dict) and "price" in o]
                link = str(item.get("url") or "")
                found.append({
                    "name": re.sub(r"\s+", " ", html.unescape(str(item.get("name") or ""))).strip(),
                    "start": start_time(item.get("startDate")),
                    "day": str(item.get("startDate") or "")[:10],
                    "link": link if link.startswith("https://") else None,
                    "place": str(place.get("name") or ""),
                    "street": str(street or ""),
                    "scheduled": str(item.get("eventStatus") or "").endswith("EventScheduled"),
                    "in_person": str(item.get("eventAttendanceMode") or "").endswith("OfflineEventAttendanceMode"),
                    "free": bool(prices) and all(p in (0, "0", "0.00") for p in prices),
                })
    return found


# ---------- which events are talks to show ----------

def squash(s: str) -> str:
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def rsvp_for(name: str, venue: str) -> str | None:
    """Who an RSVP listing is for: 'RSVP for Thomas Page McBee at Skylight Books 1/13/27' gives 'Thomas Page
    McBee'. None when the listing isn't named that way."""
    m = re.fullmatch(rf"(?i)RSVP\s+for\s+(.+?)\s+at\s+{re.escape(venue)}(?:\s+\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?)?[\s.!]*", name)
    return m.group(1).strip() if m else None


def sort_events(found: list[dict], cfg: dict, today: str) -> tuple[list[dict], list[dict]]:
    """(the talks to show, the events left out with why), from today on. A past event still on the listing is
    dropped without a word."""
    home = squash(cfg["address"])
    shows, left_out = [], []
    for ev in found:
        day = ev["start"].date().isoformat() if ev["start"] else ev["day"]
        if not day or day < today:
            continue
        who = rsvp_for(ev["name"], cfg["venue"])
        why = None
        if not who:
            why = "not named as an RSVP for someone at the store"
        elif not ev["scheduled"]:
            why = "not marked as scheduled"
        elif not ev["in_person"]:
            why = "not in person"
        elif not ev["start"]:
            why = "no time of day"
        elif home not in squash(ev["street"]):
            why = "not at the store: " + (ev["street"][:80] or ev["place"][:80] or "no place given")
        if why:
            left_out.append({"title": ev["name"], "date": day, "why": why})
            continue
        shows.append({"title": who, "venue": cfg["venue"], "start": ev["start"].isoformat(), "link": ev["link"],
                      "neighborhood": cfg["neighborhood"], **({"cover": "Free"} if ev["free"] else {})})
    shows.sort(key=lambda s: s["start"])
    return shows, left_out


def fetch() -> dict:
    cfg = settings(load_config("skylight-books.json"))
    found = listing(get_page(cfg["listing"]))
    if not found:
        raise ValueError("no events in the store's RSVP listing" + empty_page_note())
    shows, left_out = sort_events(found, cfg, datetime.now(LA).date().isoformat())
    print(f"[skylight_books] {len(found)} events on the listing, {len(shows)} talks kept", file=sys.stderr)
    if left_out:
        print("[skylight_books] left out: " + "; ".join(f"{x['date']} {x['title']} ({x['why']})" for x in left_out), file=sys.stderr)
    # 'on_page': every event read, past and left-out ones included (what the health check watches).
    return {"venue": cfg["venue"], "neighborhood": cfg["neighborhood"], "on_page": len(found), "shows": shows, "left_out": left_out}


if __name__ == "__main__":
    sys.exit(run("skylight_books", fetch))
