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
  - Talk series opt in from config/talks.json (issue #56; the owner approved Lectures on Tap and the
    Philosophical Research Society on December 23, 2026): each names its Eventbrite organizer, and its
    lectures, talks, readings, panels and conversations in the area go under the Talks button in
    Before/After Dinner, with kind "talk". A series marked 'hold' is read but kept off the page: its
    listings go under "held" in the output, with how each was judged, so they can be looked over first.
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

from common import USER_AGENT, ahead_days, classify_show, eastside_hood, eastside_names, load_config, run, show_kind_override, show_kind_rules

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


MAX_PAGES = 8  # 50 listings a page: room for a club's month (it was 4 while the job kept a week)


def organizer_events(org_id: str, token: str, last: date, expand: str = "venue,category,subcategory") -> list[dict]:
    out, page = [], 1
    while page <= MAX_PAGES:
        d = eb_get(f"organizers/{org_id}/events/", token, {
            "status": "live", "order_by": "start_asc", "only_public": "true",
            "start_date.range_start": datetime.now(LA).strftime("%Y-%m-%dT00:00:00"),
            "start_date.range_end": f"{last.isoformat()}T23:59:59",
            "expand": expand, "page": page,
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


# ---------- talk series (config/talks.json, issue #56) ----------

# What counts as a talk (the owner, December 23, 2026): lectures, artist talks, author readings, panels and
# conversations. Screenings, classes and workshops don't. For a series whose listings are all talks
# ('keep': "all") nothing is judged. For any other:
#   - a title with one of NOT_TALK_WORDS is never a talk ("Sound Bath and Lecture", "ONLINE CLASS SERIES");
#   - otherwise the format the organizer chose on Eventbrite decides: "Seminar or Talk" and "Appearance or
#     Signing" (an author's book event) are talks, and any other format is not ("Class, Training, or Workshop",
#     "Screening", "Tour", "Meeting or Networking Event"). That is what keeps a reading group, filed as a class,
#     out, and a screening with a conversation after it;
#   - a listing with no format falls back to its title: one of TALK_WORDS makes it a talk. Title words are safe
#     here in a way they aren't for bands, because these are talk organizers' own listings.
# A hand correction in config/show-kinds.json ('venue' is the series' name) wins either way.
TALK_FORMATS = ["seminar or talk", "appearance or signing"]
TALK_WORDS = ["lecture", "lectures", "talk", "talks", "reading", "readings", "panel", "conversation",
              "conversations", "symposium", "book launch", "book talk", "author"]
NOT_TALK_WORDS = ["workshop", "workshops", "class", "classes", "course", "screening", "screenings", "concert",
                  "film", "meditation", "sound bath", "retreat", "training", "yoga"]
KEEP = ("all", "talks")


def talk_series(cfg: dict) -> list[dict]:
    """config/talks.json's series, checked. Stops the run with a clear message on a malformed entry."""
    out, names = [], set()
    if not isinstance(cfg.get("series"), list):
        raise SystemExit("config/talks.json: needs a 'series' list")
    for i, s in enumerate(cfg["series"], 1):
        where = f"config/talks.json series {i}"
        if not isinstance(s, dict) or not str(s.get("name") or "").strip():
            raise SystemExit(f"{where}: needs a 'name'")
        where = f"config/talks.json: {s['name']}"
        if s["name"] in names:
            raise SystemExit(f"{where}: listed twice")
        names.add(s["name"])
        eb = s.get("eventbrite")
        ids = [str(eb.get(k)) for k in ("organizer", "event") if eb.get(k)] if isinstance(eb, dict) else []
        if len(ids) != 1 or not ids[0].isdigit():
            raise SystemExit(f"{where}: 'eventbrite' needs one of 'organizer' (the organizer's number) or 'event' "
                             "(the number at the end of one of its event links), as digits")
        if s.get("keep", "talks") not in KEEP:
            raise SystemExit(f"{where}: 'keep' must be \"all\" or \"talks\"")
        for key in ("venue", "neighborhood"):
            if key in s and (not isinstance(s[key], str) or not s[key].strip()):
                raise SystemExit(f"{where}: '{key}' must be text")
        if "hold" in s and not isinstance(s["hold"], bool):
            raise SystemExit(f"{where}: 'hold' must be true or false")
        out.append(s)
    return out


def is_talk(ev: dict, series: dict, rules: list[dict]) -> bool:
    """Whether this listing is a talk (see TALK_WORDS above)."""
    title = (ev.get("name") or {}).get("text") or ""
    fixed = show_kind_override(rules, title, series["name"])
    if fixed:
        return fixed == "talk"
    if series.get("keep", "talks") == "all":
        return True
    if has_word(title, NOT_TALK_WORDS):
        return False
    fmt = (ev.get("format") or {}).get("name") or ""
    return has_word(fmt, TALK_FORMATS) if fmt.strip() else has_word(title, TALK_WORDS)


def talk_place(ev: dict, series: dict, la_names: set[str], hoods: dict) -> tuple[str, str | None] | None:
    """Where a talk is, as (the row's venue text, its Eastside neighborhood or None); None when it's online or
    outside the area (config/la-county.json). A series with a home ('venue', 'neighborhood') uses those. A
    series that moves around takes Eventbrite's venue name and city; some give only an area as the venue
    ("Silver Lake"), which is then the neighborhood too."""
    venue = ev.get("venue") or {}
    addr = venue.get("address") or {}
    city = addr.get("city") or ""
    if ev.get("online_event") or norm(city) not in la_names or addr.get("region") not in (None, "CA"):
        return None
    if series.get("venue"):
        return series["venue"], eastside_hood(series.get("neighborhood"), hoods)
    name = (venue.get("name") or "").strip()
    hood = eastside_hood(series.get("neighborhood"), hoods) or eastside_hood(name, hoods)
    return ", ".join(x for x in dict.fromkeys((name, city)) if x) or "Venue to be announced", hood


def talk_rows(series: dict, events: list[dict], rules: list[dict], la_names: set[str], hoods: dict,
              today: date, last: date, seen: set) -> tuple[list[dict], list[dict]]:
    """One series' listings as (rows for the page, every listing with how it was judged)."""
    rows, judged = [], []
    for ev in events:
        title = ((ev.get("name") or {}).get("text") or "").strip()
        start_local = (ev.get("start") or {}).get("local")
        url = ev.get("url") or ""
        if not title or not start_local or not url.startswith("https://") or ev.get("id") in seen:
            continue
        if not (today <= date.fromisoformat(start_local[:10]) <= last):
            continue
        place = talk_place(ev, series, la_names, hoods)
        talk = is_talk(ev, series, rules)
        venue = ev.get("venue") or {}
        judged.append({
            "title": title, "start": start_local, "link": url, "talk": talk, "in_area": place is not None,
            "format": (ev.get("format") or {}).get("name"), "category": (ev.get("category") or {}).get("name"),
            "venue_name": venue.get("name"), "city": (venue.get("address") or {}).get("city"),
            "street": (venue.get("address") or {}).get("address_1"), "online": bool(ev.get("online_event")),
            "sold_out": bool((ev.get("ticket_availability") or {}).get("is_sold_out")),
        })
        if not talk or place is None:
            continue
        seen.add(ev.get("id"))
        rows.append({
            "title": title, "venue": place[0], "hood": place[1], "series": series["name"],
            "start": datetime.fromisoformat(start_local).replace(tzinfo=LA).isoformat(),
            "doors": None, "cover": "Free" if ev.get("is_free") else None, "performers": [], "link": url,
            "kind": "talk", "recurring": False, "tracked": [], "source": "eventbrite",
            "status": "Sold out" if (ev.get("ticket_availability") or {}).get("is_sold_out") else None,
        })
    return rows, judged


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
    # The page lists `window` days until a date is chosen in its date menu, which reaches 'ahead_days'.
    ahead = ahead_days(cfg, window, "music-venues.json")
    today = datetime.now(LA).date()
    last = today + timedelta(days=ahead)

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
    clast = today + timedelta(days=ahead_days(ccfg, int(ccfg.get("window_days", 14)), "comedy-venues.json"))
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

    # Talk series (config/talks.json): lectures, talks, readings, panels and conversations in the area, for the
    # Talks button in Before/After Dinner. A series on hold is read but kept off the page.
    # A mistake in config/talks.json stops only the talks: this file is never committed, so there is no last
    # good copy to fall back on, and the venues' and clubs' shows above must still be published.
    hoods = eastside_names()
    held = []
    try:
        tcfg = load_config("talks.json")
        tlast = today + timedelta(days=int(tcfg.get("window_days", 7)))
        series = talk_series(tcfg)
    except (SystemExit, ValueError, TypeError) as e:
        errors.append(f"talks left out: {e}")
        series = []
    for s in series:
        try:
            org = s["eventbrite"].get("organizer")
            if not org:  # one extra call: which organizer runs this event
                org = eb_get(f"events/{s['eventbrite']['event']}/", token).get("organizer_id")
                print(f"[eventbrite] {s['name']}: organizer {org} (from event {s['eventbrite']['event']}); "
                      "put it in config/talks.json as 'organizer' to save the lookup", file=sys.stderr)
            # A series on hold is read six weeks ahead, so there's enough to judge how its listings sort.
            until = today + timedelta(days=45) if s.get("hold") else tlast
            events = organizer_events(str(org), token, until, "venue,category,format,ticket_availability")
        except Exception as e:  # noqa: BLE001
            errors.append(f"{s['name']}: {e}")
            continue
        rows, judged = talk_rows(s, events, rules, la_names, hoods, today, until, seen)
        if s.get("hold"):
            held.append({"series": s["name"], "listings": judged})
        else:
            shows.extend(rows)
        print(f"[eventbrite] {s['name']}: {len(rows)} talks in the area of {len(judged)} listed"
              + (" (on hold: not on the page)" if s.get("hold") else ""), file=sys.stderr)

    if errors and not shows:
        raise RuntimeError("; ".join(errors))
    for e in errors:
        print(f"[eventbrite] {e}", file=sys.stderr)
    shows.sort(key=lambda s: s["start"])
    print(f"[eventbrite] {len(shows)} shows kept", file=sys.stderr)
    return {"window_days": window, "ahead_days": ahead, "shows": shows, **({"held": held} if held else {})}


if __name__ == "__main__":
    if not os.environ.get("EVENTBRITE_TOKEN", "").strip():
        print("[eventbrite] no EVENTBRITE_TOKEN set; skipped (nothing written)")
        sys.exit(0)
    sys.exit(run("eventbrite_shows", fetch))
