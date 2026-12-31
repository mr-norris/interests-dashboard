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
  - Closing stories that name a place on the owner's Restaurants, Drinks or Quick Bites lists are kept as
    `closings`, for a re-check (fetchers/place_flags.py opens a GitHub issue for each). A closing story is
    one in a `closing_categories` category or with a closing word in its headline. Nothing here pauses or
    removes a place: a match is a name in a headline or web address, so it may be another place or a
    temporary closure.

Then the other feeds in `more_feeds` (L.A. TACO's food feed, Time Out Los Angeles, Food Journal Magazine; RSS, no
key), read once a run each.
  - They have no "openings" category, so a story is kept when its headline, web address or one of its tags
    names an Eastside neighborhood, and none of its tags is in the feed's `skip_categories` (guides, news,
    opinion). Best-of lists are left out, and a feed that isn't only about food (Time Out) also needs one of its
    `need_words` in the headline or web address. Its kind is "Feature". The one-line summary isn't used: it names places in passing.
  - A story whose headline, web address or tags name a place on the owner's lists isn't a new lead, so it
    isn't kept. The place must be in a neighborhood the story names: a story can mention a listed place
    elsewhere on its way to a new one.
  - Such a feed failing leaves the rest alone: its earlier stories stay, and its error is kept under `feeds`,
    which the health check reads.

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
from email.utils import parsedate_to_datetime
from functools import lru_cache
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


# ---------- closing stories that name a place on the owner's lists ----------

# Whole words or phrases in a headline, after words() has evened it out. Bare "close" is left out ("close to").
CLOSING_WORDS = ("closing", "closes", "closed", "closure", "closures", "to close", "will close", "shutter", "shutters",
                 "shuttered", "shuttering", "last day", "final day", "final service", "last call", "last dinner", "serve its last", "shutting its doors",
                 "shutting down", "says goodbye", "calls it quits")
# The owner's lists of places: file, the key its entries sit under, and the list's name on the page.
PLACE_LISTS = (("date-night-candidates.json", "candidates", "Restaurants"), ("drinks.json", "bars", "Drinks"),
               ("quick-bites.json", "places", "Quick Bites"))
# Words a headline often drops from the end of a name ("Justine's Wine Bar" as "Justine's").
NAME_TAILS = ("wine bar", "cocktail bar", "bar", "restaurant", "cafe", "kitchen", "brewing company", "brewing", "brewery",
              "lounge", "los angeles", "la")


def is_closing(title: str, categories, closing_categories) -> bool:
    """True for a story filed under a closing category, or whose headline has a closing word."""
    if set(categories or ()) & set(closing_categories or ()):
        return True
    hay = words(title)
    return any(f" {w} " in hay for w in CLOSING_WORDS)


@lru_cache(maxsize=1)
def hood_names() -> frozenset[str]:
    """Every name an Eastside neighborhood goes by, as words() text."""
    return frozenset(words(n).strip() for h in load_eastside() for n in h["names"])


def name_keys(name: str) -> list[str]:
    """The forms of a place's name to look for, as words() text: the name without a leading "The", and the
    same without a generic last word when at least two words are left ("Justine's Wine Bar" as "Justine's"),
    unless what is left is only a neighborhood ("Highland Park Brewery" isn't every Highland Park story)."""
    w = words(name).split()
    if len(w) > 1 and w[0] == "the":
        w = w[1:]
    if not w:
        return []
    keys = [" ".join(w)]
    for tail in NAME_TAILS:
        t = tail.split()
        if len(w) - len(t) >= 2 and w[-len(t):] == t:
            short = " ".join(w[:-len(t)])
            if short not in hood_names():
                keys.append(short)
            break
    return keys


def watched_places(paused: bool = False) -> list[dict]:
    """Every active place on the three lists, or every paused one. A list that can't be read is skipped here with a note: its own
    job reports the mistake, and the feed job shouldn't fail over it."""
    out = []
    for file, key, label in PLACE_LISTS:
        try:
            rows = load_config(file).get(key) or []
        except (SystemExit, AttributeError) as e:
            print(f"[restaurants] closings: skipping config/{file}: {e}", file=sys.stderr)
            continue
        for p in rows:
            if isinstance(p, dict) and p.get("name") and bool(p.get("paused")) == paused:
                out.append({"name": p["name"], "list": label, "neighborhood": p.get("neighborhood")})
    return out


def closing_matches(text: str, story_hoods: list[str], places: list[dict]) -> list[dict]:
    """The listed places a closing story names, by whole words. A one-word name under four letters ("Ine")
    counts only when the story also names the place's neighborhood. A place on two lists is given once, with both."""
    hay = words(text)
    found: dict[str, dict] = {}
    for p in places:
        keys = name_keys(p["name"])
        if not keys or not any(f" {k} " in hay for k in keys):
            continue
        if " " not in keys[0] and len(keys[0]) < 4 and p.get("neighborhood") not in story_hoods:
            continue
        hit = found.setdefault(p["name"], {"name": p["name"], "lists": [], "neighborhood": p.get("neighborhood")})
        if p["list"] not in hit["lists"]:
            hit["lists"].append(p["list"])
    return list(found.values())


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


def parse_rss(xml: bytes) -> list[dict]:
    """The stories in an RSS feed: headline, link, date and tags."""
    out = []
    for e in ET.fromstring(xml).iter("item"):
        title = unescape(e.findtext("title") or "").strip()
        link = (e.findtext("link") or "").strip()
        published = e.findtext("pubDate")
        if not (title and link.startswith("https://") and published):
            continue
        out.append({
            "title": title,
            "link": link,
            "published": parsedate_to_datetime(published).astimezone(timezone.utc).isoformat(),
            "categories": [c.text.strip() for c in e.findall("category") if c.text and c.text.strip()],
        })
    if not out:
        raise ValueError("no stories found in the feed")
    return out


def read_rss(url: str) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return parse_rss(resp.read())


def story_slug(link: str) -> str:
    return link.split("://", 1)[-1].split("/", 1)[-1].replace("-", " ").replace("/", " ")


def is_guide(title: str) -> bool:
    """True for a best-of list: "The 13 best pizzas…", "Best French Restaurants…", "Where to eat…"."""
    return bool(re.match(r" (the )?(\d+ )?best | where to ", words(title)))


def feature_story(item: dict, feed: dict, hoods: list[dict], places: list[dict],
                  paused: list[dict] = ()) -> tuple[dict | None, dict | None]:
    """(the story to keep, the closing to flag) for one story from a feed without an openings category.
    A place the owner has paused is still one he knows, so a story about it isn't a new lead either."""
    tags = item["categories"]
    lower = {t.casefold() for t in tags}
    text = f"{item['title']} {story_slug(item['link'])}"
    # Each tag is matched by itself, so two side by side can't make a name.
    found = set(eastside_matches(text, hoods)).union(*(eastside_matches(t, hoods) for t in tags))
    hits = [h["name"] for h in hoods if h["name"] in found]
    named = {p["name"]: p for t in (text, *tags) for p in closing_matches(t, hits, places)}
    base = {"title": item["title"], "link": item["link"], "published": item["published"]}
    closing_cats = {c.casefold() for c in feed.get("closing_categories") or []}
    if is_closing(item["title"], lower, closing_cats):
        return None, ({**base, "places": list(named.values()), "source": feed["source_name"]} if named else None)
    known = [*named.values(), *(p for t in (text, *tags) for p in closing_matches(t, hits, paused))]
    need = feed.get("need_words") or []
    if is_guide(item["title"]) or (need and not any(words(w) in words(text) for w in need)):
        return None, None
    if not hits or any(p["neighborhood"] in hits for p in known) or lower & {c.casefold() for c in feed.get("skip_categories") or []}:
        return None, None
    return {**base, "kind": "Feature", "eastside": hits, "source": feed["source_name"]}, None


def fetch() -> dict:
    cfg = load_config("restaurants.json")
    for k in ("feed_url", "opening_categories", "roundup_url"):
        if not cfg.get(k):
            raise SystemExit(f"config/restaurants.json is missing '{k}'")
    more_feeds = cfg.get("more_feeds") or []
    for f in more_feeds:
        if not (isinstance(f, dict) and f.get("source_name") and str(f.get("feed_url", "")).startswith("https://")):
            raise SystemExit("config/restaurants.json: each entry in 'more_feeds' needs 'source_name' and an https 'feed_url'")
    hoods = load_eastside()
    keep_days = int(cfg.get("keep_days", 60))
    openings = set(cfg["opening_categories"])
    reviews = set(cfg.get("review_categories") or [])
    guides = set(cfg.get("guide_categories") or [])
    roundup = cfg["roundup_url"].rstrip("/")

    # Previous stories, so the list keeps growing past the feed's 10 newest.
    try:
        previous_data = json.loads((DATA_DIR / "restaurants.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        previous_data = {}
    previous = previous_data.get("stories", [])
    stories = {s["link"]: s for s in previous}
    closing_cats = set(cfg.get("closing_categories") or [])
    places, paused = watched_places(), watched_places(paused=True)
    closings = {c["link"]: c for c in previous_data.get("closings", [])}

    for item in read_feed(cfg["feed_url"]):
        if item["link"].rstrip("/") == roundup:
            continue
        cats = set(item["categories"])
        slug = story_slug(item["link"])
        hits = eastside_matches(f"{item['title']} {slug}", hoods)
        if is_closing(item["title"], cats, closing_cats):
            named = closing_matches(f"{item['title']} {slug}", hits, places)
            if named:
                closings[item["link"]] = {"title": item["title"], "link": item["link"], "published": item["published"],
                                          "places": named, "source": cfg.get("source_name", "Eater LA")}
            else:
                closings.pop(item["link"], None)  # the place it named has since been paused or removed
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

    feeds = {}
    for feed in more_feeds:
        name = feed["source_name"]
        try:
            items = read_rss(feed["feed_url"])
        except Exception as e:  # one feed failing leaves the others, and its own earlier stories, alone
            feeds[name] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
            print(f"[restaurants] {name}: {feeds[name]['error']}", file=sys.stderr)
            continue
        kept_now = 0
        for item in items:
            story, closing = feature_story(item, feed, hoods, places, paused)
            for store, row in ((stories, story), (closings, closing)):
                if row:
                    store[item["link"]] = row
                else:
                    store.pop(item["link"], None)
            kept_now += bool(story)
        feeds[name] = {"ok": True, "error": None, "in_feed": len(items)}
        print(f"[restaurants] {name}: {len(items)} stories in the feed, {kept_now} on the Eastside kept", file=sys.stderr)

    cutoff = (datetime.now(timezone.utc) - timedelta(days=keep_days)).isoformat()
    kept = sorted((s for s in stories.values() if s["published"] >= cutoff), key=lambda s: s["published"], reverse=True)
    flagged = sorted((c for c in closings.values() if c["published"] >= cutoff), key=lambda c: c["published"], reverse=True)
    for c in flagged:
        print(f"[restaurants] closing story names {', '.join(p['name'] for p in c['places'])}: {c['title']}", file=sys.stderr)
    return {
        "stories": kept,
        "closings": flagged,
        "feeds": feeds,
        "keep_days": keep_days,
        "roundup_url": cfg["roundup_url"],
        "source_name": cfg.get("source_name", "Eater LA"),
        "neighborhoods": [h["name"] for h in hoods],
    }


if __name__ == "__main__":
    sys.exit(run("restaurants", fetch))
