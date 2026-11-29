"""New restaurants (section 3): Eater LA opening stories, with the owner's Eastside highlighted.

Source: Eater LA's Atom feed (https://la.eater.com/rss/index.xml), no key.
  - Openings are stories tagged with a category in config/restaurants.json ("LA Restaurant Openings").
    The running roundup ("All the New Restaurant Openings to Know…") is linked under the section, not listed.
  - Reviews ("Dining Reports") are kept only when they're in the Eastside.
  - Guides and roundups ("Dining Out in LA": weekend guides, best-of lists) are kept as guides.
  - Eastside matching uses the headline and the story's web address only, which nearly always name the
    neighborhood. The article text often mentions other places in passing, so it isn't used.
  - The feed holds only the 10 newest stories (about four days), so this runs daily and keeps its own
    running list for `keep_days`. Only headline, date, category and link are stored; no article text.

Run daily. Writes data/restaurants.json.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from html import unescape

from common import DATA_DIR, USER_AGENT, load_config, run

ATOM = {"a": "http://www.w3.org/2005/Atom"}


def words(s: str) -> str:
    s = unicodedata.normalize("NFKD", unescape(s)).casefold()
    return " " + " ".join("".join(ch if ch.isalnum() else " " for ch in s).split()) + " "


def load_eastside() -> list[dict]:
    cfg = load_config("eastside.json")
    hoods = cfg.get("neighborhoods") if isinstance(cfg, dict) else None
    if not isinstance(hoods, list) or not hoods:
        raise SystemExit("config/eastside.json needs a non-empty 'neighborhoods' list")
    for h in hoods:
        if not h.get("name") or not isinstance(h.get("names"), list) or not h["names"]:
            raise SystemExit("config/eastside.json: each neighborhood needs 'name' and a 'names' list")
    return hoods


def eastside_matches(text: str, hoods: list[dict]) -> list[str]:
    hay = words(text)
    return [h["name"] for h in hoods if any(words(n) in hay for n in h["names"])]


def read_feed(url: str) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        root = ET.fromstring(resp.read())
    out = []
    for e in root.findall("a:entry", ATOM):
        link = next((l.get("href") for l in e.findall("a:link", ATOM) if l.get("rel", "alternate") == "alternate"), None)
        title = unescape(e.findtext("a:title", default="", namespaces=ATOM)).strip()
        published = e.findtext("a:published", namespaces=ATOM) or e.findtext("a:updated", namespaces=ATOM)
        if not (link and title and published):
            continue
        out.append({
            "title": title,
            "link": link,
            "published": datetime.fromisoformat(published).astimezone(timezone.utc).isoformat(),
            "categories": [c.get("term") for c in e.findall("a:category", ATOM) if c.get("term")],
        })
    if not out:
        raise ValueError("no stories found in the feed")
    return out


def fetch() -> dict:
    cfg = load_config("restaurants.json")
    for k in ("feed_url", "opening_categories", "roundup_url"):
        if not cfg.get(k):
            raise SystemExit(f"config/restaurants.json is missing '{k}'")
    hoods = load_eastside()
    keep_days = int(cfg.get("keep_days", 60))
    openings = set(cfg["opening_categories"])
    reviews = set(cfg.get("review_categories") or [])
    guides = set(cfg.get("guide_categories") or [])
    roundup = cfg["roundup_url"].rstrip("/")

    # Previous stories, so the list keeps growing past the feed's 10 newest.
    try:
        previous = (json.loads((DATA_DIR / "restaurants.json").read_text()).get("data") or {}).get("stories", [])
    except (FileNotFoundError, json.JSONDecodeError):
        previous = []
    stories = {s["link"]: s for s in previous}

    for item in read_feed(cfg["feed_url"]):
        if item["link"].rstrip("/") == roundup:
            continue
        cats = set(item["categories"])
        slug = item["link"].split("://", 1)[-1].split("/", 1)[-1].replace("-", " ").replace("/", " ")
        hits = eastside_matches(f"{item['title']} {slug}", hoods)
        if cats & openings:
            kind = "Opening"
        elif cats & reviews and hits:
            kind = "Review"
        elif cats & guides:
            kind = "Guide"
        else:
            continue
        stories[item["link"]] = {
            "title": item["title"],
            "link": item["link"],
            "published": item["published"],
            "kind": kind,
            "eastside": hits,
            "source": cfg.get("source_name", "Eater LA"),
        }

    cutoff = (datetime.now(timezone.utc) - timedelta(days=keep_days)).isoformat()
    kept = sorted((s for s in stories.values() if s["published"] >= cutoff), key=lambda s: s["published"], reverse=True)
    return {
        "stories": kept,
        "keep_days": keep_days,
        "roundup_url": cfg["roundup_url"],
        "source_name": cfg.get("source_name", "Eater LA"),
        "neighborhoods": [h["name"] for h in hoods],
    }


if __name__ == "__main__":
    sys.exit(run("restaurants", fetch))
