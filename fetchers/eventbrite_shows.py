"""Live music (section 5): music and comedy at small venues that sell on Eventbrite, and tracked acts that
sell their own shows there (Game Changer Wrestling, LA shows only).

The owner, November 29, 2026: for small rooms such as Nico's and Club Tee Gee, list both the comedy and the
music in What's on. Neither is on JamBase as a music venue, and both sell on Eventbrite, so this reads each
venue's Eventbrite organizer page through the Eventbrite API ("list events by organizer").

  - Venues opt in with an "eventbrite" block in config/music-venues.json:
      {"organizers": ["77451581323"], "kinds": ["music", "comedy"]}
    'kinds' says which shows to keep. A show counts as comedy when its title or Eventbrite category says
    comedy, stand-up or open mic; as music when Eventbrite files it under Music or its title names music
    (jazz, live band, DJ…). Anything else (wine tastings, private events) is left out. A hand correction in
    config/show-kinds.json wins over both.
  - Tracked acts opt in from config/live-artists.json with "eventbrite_organizers" (and optionally
    "eventbrite_title_words" to keep only shows whose title names them). Their shows are kept only when the
    venue's city is in Los Angeles County (config/la-county.json), however far ahead, and go under
    "Coming up: your artists" on the page.
  - Needs a free personal token from the owner's Eventbrite account, in the EVENTBRITE_TOKEN secret.
    Without it the script does nothing.

Eventbrite's API Terms (May 30, 2025) shape how this runs:
  - 3.1: no storing content about past events. So this output is NEVER committed to the repo
    (data/eventbrite_shows.json is in .gitignore). The deploy workflow runs this script and puts the file
    straight into the published site, which only ever holds the latest deployment. The page reads it
    separately from data/live_music.json.
  - 3.2: every listing shows its title and a direct link to its Eventbrite page.
  - 3.3: no Eventbrite name or logo on the page.
  - 3.5: 1,000 calls an hour per token; this makes a few calls per deploy (one or two per organizer).
Eventbrite's API is free; nothing here can cost money.

Writes data/eventbrite_shows.json.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from common import USER_AGENT, classify_show, load_config, run, show_kind_override, show_kind_rules

LA = ZoneInfo("America/Los_Angeles")
API = "https://www.eventbriteapi.com/v3/"
MUSIC_CATEGORY = "103"  # Eventbrite's "Music" category
COMEDY_WORDS = ["comedy", "comedian", "comedians", "stand up", "standup", "open mic", "improv", "sketch"]
MUSIC_WORDS = ["jazz", "live music", "band", "concert", "dj", "djs", "quartet", "trio", "quintet", "songwriter",
               "songwriters", "orchestra", "performed live", "live performance", "soul", "funk", "blues", "folk",
               "country", "punk", "rock", "hip hop", "record release", "residency", "vinyl", "listening party"]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").casefold()
    return " " + " ".join("".join(ch if ch.isalnum() else " " for ch in s).split()) + " "


def has_word(text: str, words: list[str]) -> bool:
    t = norm(text)
    return any(norm(w) in t for w in words)


def eb_get(path: str, token: str, params: dict | None = None) -> dict:
    """GET with the token; on an HTTP error, include Eventbrite's own explanation in the message."""
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            body = json.load(e)
            why = f"{body.get('error')}: {body.get('error_description')}"
        except Exception:  # noqa: BLE001
            why = e.reason
        raise RuntimeError(f"{path} answered {e.code} ({why})") from None


def organizer_events(org_id: str, token: str, last: date) -> list[dict]:
    out, page = [], 1
    while page <= 4:
        d = eb_get(f"organizers/{org_id}/events/", token, {
            "status": "live", "order_by": "start_asc", "only_public": "true",
            "start_date.range_start": datetime.now(LA).strftime("%Y-%m-%dT00:00:00"),
            "start_date.range_end": f"{last.isoformat()}T23:59:59",
            "expand": "venue,category,subcategory", "page": page,
        })
        events = d.get("events", [])
        out.extend(events)
        if not events or not (d.get("pagination") or {}).get("has_more_items"):
            break
        if (events[-1].get("start") or {}).get("local", "9999")[:10] > last.isoformat():
            break
        page += 1
    return out


def kind_of(ev: dict) -> str | None:
    title = (ev.get("name") or {}).get("text") or ""
    cat = " ".join(filter(None, [(ev.get("category") or {}).get("name"), (ev.get("subcategory") or {}).get("name")]))
    if has_word(f"{title} {cat}", COMEDY_WORDS):
        return "comedy"
    if str(ev.get("category_id")) == MUSIC_CATEGORY or has_word(title, MUSIC_WORDS):
        return "music"
    return None


def same_place(ev: dict, venue: dict) -> bool:
    """An organizer can list events elsewhere; when both addresses are known, the street numbers must match."""
    want = (venue.get("address") or "").split()
    have = ((ev.get("venue") or {}).get("address") or {}).get("address_1") or ""
    if not want or not have or not want[0].isdigit():
        return True
    return have.split()[0] == want[0] if have.split() else True


def fetch() -> dict:
    token = os.environ.get("EVENTBRITE_TOKEN", "").strip()
    cfg = load_config("music-venues.json")
    window = int(cfg.get("window_days", 14))
    today = datetime.now(LA).date()
    last = today + timedelta(days=window)

    rules = show_kind_rules()
    shows, errors, seen = [], [], set()
    for v in cfg.get("venues", []):
        eb = v.get("eventbrite")
        if not eb:
            continue
        kinds = set(eb.get("kinds") or ["music"])
        for org in eb.get("organizers") or []:
            try:
                events = organizer_events(str(org), token, last)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{v['name']} (organizer {org}): {e}")
                continue
            for ev in events:
                title = ((ev.get("name") or {}).get("text") or "").strip()
                start_local = (ev.get("start") or {}).get("local")  # "2026-12-03T20:00:00", venue time
                url = ev.get("url") or ""
                if not title or not start_local or not url.startswith("https://"):
                    continue
                if not (today <= date.fromisoformat(start_local[:10]) <= last) or ev.get("id") in seen:
                    continue
                # Kept only when it's filed as one of the venue's kinds (a wine tasting is neither comedy nor
                # music); a hand correction wins. The kind shown on the page comes from the shared rule, so a
                # karaoke or trivia night Eventbrite files under music is labeled as what it is.
                filed = show_kind_override(rules, title, v["name"]) or kind_of(ev)
                if filed not in kinds or not same_place(ev, v):
                    continue
                kind = classify_show(rules, title, v["name"], kind_of(ev))
                seen.add(ev.get("id"))
                shows.append({
                    "title": title,
                    "venue": v["name"],
                    "start": datetime.fromisoformat(start_local).replace(tzinfo=LA).isoformat(),
                    "doors": None,
                    "cover": "Free" if ev.get("is_free") else None,
                    "performers": [],
                    "link": url,
                    "kind": kind,
                    "recurring": bool(ev.get("is_series")),
                    "tracked": [],
                    "source": "eventbrite",
                })
    # Comedy clubs that sell on Eventbrite (Laugh Factory, Lyric Hyperion): every show in the comedy window, as
    # comedy, for the Comedy list. They're marked section "comedy" so Live music leaves them out.
    ccfg = load_config("comedy-venues.json")
    clast = today + timedelta(days=int(ccfg.get("window_days", 14)))
    for v in ccfg.get("venues", []):
        for org in (v.get("eventbrite") or {}).get("organizers") or []:
            try:
                events = organizer_events(str(org), token, clast)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{v['name']} (organizer {org}): {e}")
                continue
            kept = 0
            for ev in events:
                title = ((ev.get("name") or {}).get("text") or "").strip()
                start_local = (ev.get("start") or {}).get("local")
                url = ev.get("url") or ""
                if not title or not start_local or not url.startswith("https://") or ev.get("id") in seen:
                    continue
                if not (today <= date.fromisoformat(start_local[:10]) <= clast):
                    continue
                if has_word(title, (v.get("eventbrite") or {}).get("exclude_title_words") or []):
                    continue  # not comedy (a music open mic, a film night)
                seen.add(ev.get("id"))
                kept += 1
                shows.append({
                    "title": title, "venue": v["name"], "neighborhood": v.get("neighborhood"),
                    "start": datetime.fromisoformat(start_local).replace(tzinfo=LA).isoformat(),
                    "doors": None, "cover": "Free" if ev.get("is_free") else None, "performers": [],
                    "link": url, "kind": "comedy", "section": "comedy", "recurring": bool(ev.get("is_series")),
                    "tracked": [], "source": "eventbrite",
                })
            print(f"[eventbrite] {v['name']}: {kept} comedy shows", file=sys.stderr)

    # Tracked acts that sell their own shows on Eventbrite (Game Changer Wrestling): every announced show in
    # Los Angeles County, however far ahead, under "Coming up: your artists". Shows elsewhere are dropped.
    la = load_config("la-county.json")
    la_names = {norm(n) for n in la.get("cities", []) + la.get("communities", [])}
    horizon = today + timedelta(days=400)
    for a in load_config("live-artists.json").get("artists", []):
        for org in a.get("eventbrite_organizers") or []:
            try:
                events = organizer_events(str(org), token, horizon)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{a['name']} (organizer {org}): {e}")
                continue
            kept = 0
            for ev in events:
                title = ((ev.get("name") or {}).get("text") or "").strip()
                start_local = (ev.get("start") or {}).get("local")
                url = ev.get("url") or ""
                venue = ev.get("venue") or {}
                city = (venue.get("address") or {}).get("city") or ""
                if not title or not start_local or not url.startswith("https://") or ev.get("id") in seen:
                    continue
                if norm(city) not in la_names or (venue.get("address") or {}).get("region") not in (None, "CA"):
                    continue
                if a.get("eventbrite_title_words") and not has_word(title, a["eventbrite_title_words"]):
                    continue  # the organizer's other brands (JCW, Bloodsport) aren't this act
                seen.add(ev.get("id"))
                kept += 1
                shows.append({
                    "title": title,
                    "venue": ", ".join(x for x in (venue.get("name"), city) if x) or "Venue TBA",
                    "start": datetime.fromisoformat(start_local).replace(tzinfo=LA).isoformat(),
                    "doors": None,
                    "cover": None,
                    "performers": [],
                    "link": url,
                    "kind": classify_show(rules, title, venue.get("name") or "", a.get("kind")),
                    "recurring": False,
                    "tracked": [a["name"]],
                    "source": "eventbrite",
                })
            print(f"[eventbrite] {a['name']}: {kept} Los Angeles shows of {len(events)} announced", file=sys.stderr)

    if errors and not shows:
        raise RuntimeError("; ".join(errors))
    for e in errors:
        print(f"[eventbrite] {e}", file=sys.stderr)
    shows.sort(key=lambda s: s["start"])
    print(f"[eventbrite] {len(shows)} shows kept", file=sys.stderr)
    return {"window_days": window, "shows": shows}


if __name__ == "__main__":
    if not os.environ.get("EVENTBRITE_TOKEN", "").strip():
        print("[eventbrite] no EVENTBRITE_TOKEN set; skipped (nothing written)")
        sys.exit(0)
    sys.exit(run("eventbrite_shows", fetch))
