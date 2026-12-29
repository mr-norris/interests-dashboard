"""Comedy (section 4): the next two weeks of shows at the comedy clubs whose calendar pages can be read.

The owner asked for comedy shows in one list (November 29, 2026). No club has a feed or open API, so this
reads each club's own public calendar page once a day. The owner approved it club by club after a check of
each site's robots.txt and terms (CLAUDE.md, Comedy; the checks themselves are in HISTORY.md, section 4):
  - Hollywood Improv   improv.com/hollywood/calendar/        robots allows all; terms say nothing on automated access
  - The Upstairs       theupstairsla.com (homepage list)     robots blocks only /wp-admin/; no terms found
  - Dynasty Typewriter calendar.dynastytypewriter.com        robots allows all; no terms found
  - The Elysian        calendar.elysiantheater.com           robots allows all on the calendar subdomain; no terms found
  - The Comedy Store   thecomedystore.com/calendar/by-week/  no robots.txt (404); no terms found (added November 29, 2026)
  - The Ice House      Tockify's iCal feed for its calendar   robots.txt disallows /api/; the owner chose the feed anyway
                                                             (added November 29, 2026)
Laugh Factory, Lyric Hyperion, Nico's and Peacock come through the Eventbrite API instead
(eventbrite_shows.py).

Each club is read separately. A club whose page fails or no longer parses keeps its last good shows, and its
error is recorded, so one redesign never blanks the list. One request per club per run (two or three for The Comedy Store, one per
week), with the dashboard's generic User-Agent. Only show name, date, time, room, lineup and link are kept.

Run daily. Writes data/comedy_shows.json.
"""

from __future__ import annotations

import html
import json
import re
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import common
from common import DATA_DIR, ahead_days, load_config, now_iso, run

LA = ZoneInfo("America/Los_Angeles")
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def get(url: str) -> str:
    return common.get_page(url)


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def month_day(mon: str, day: int, today: date) -> date:
    """A month and day with no year: the next one on or after yesterday."""
    m = MONTHS[mon[:3].lower()]
    d = date(today.year, m, day)
    return d if d >= today - timedelta(days=1) else date(today.year + 1, m, day)


def clock(s: str) -> tuple[int, int] | None:
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m", s, re.I)
    if not m:
        return None
    h, mi = int(m.group(1)) % 12, int(m.group(2) or 0)
    return (h + 12 if m.group(3).lower() == "p" else h), mi


def at(d: date, hm: tuple[int, int] | None) -> str:
    h, m = hm or (20, 0)
    return datetime(d.year, d.month, d.day, h, m, tzinfo=LA).isoformat()


# ---------- one reader per club ----------

def improv(today: date) -> list[dict]:
    base = "https://improv.com"
    s = get(base + "/hollywood/calendar/")
    out = []
    for href, body in re.findall(r'<a class="item[^"]*"\s+href="(/hollywood/event/[^"]+)"[^>]*>(.*?)</a>', s, re.S):
        m = re.search(r"<dt>\s*([A-Za-z]{3})\s*</dt>\s*<dd>\s*(\d{1,2})", body)
        title = clean((re.search(r'class="lt-main">(.*?)</span>', body, re.S) or [None, ""])[1])
        rest = clean((re.search(r'class="lt-rest">(.*?)</span>', body, re.S) or [None, ""])[1])
        room = clean((re.search(r'class="city">(.*?)</div>', body, re.S) or [None, ""])[1]).lstrip("@ ").strip()
        times = [clock(t) for t in re.findall(r"<span>\s*(\d{1,2}:\d{2}\s*[ap]m)\s*</span>", body, re.I)]
        if not (m and title):
            continue
        d = month_day(m.group(1), int(m.group(2)), today)
        performers = [p.strip() for p in re.sub(r"^ft\.?\s*", "", rest).replace(" and more TBA", "").split(",") if p.strip()] if rest.startswith("ft") else []
        for t in times or [None]:
            out.append({"title": title, "start": at(d, t), "room": room or None, "performers": performers[:8],
                        "link": base + href})
    return out


def upstairs(today: date) -> list[dict]:
    s = get("https://theupstairsla.com/")
    out, unread = [], []
    # Each show: a post title link, then a line reading "Thu, Dec 3 at 8:00 PM PST at The Upstairs Comedy Club".
    # The line is typed by hand, with its tags in a different place from one show to the next
    # ("<i>Thu, Dec 3</i> at <var>08:00 PM PST</var>", "<var>Fri, Dec 18</var>&nbsp;at 7<var>:45 PM PST</var>"),
    # so it is read as plain text with the tags taken out.
    for href, title, rest in re.findall(r'<h2 class="elementor-heading-title[^"]*"><a href="(https://theupstairsla\.com/[^"]+)">(.*?)</a></h2>(.*?)(?=<h2 class="elementor-heading-title|$)', s, re.S):
        m = None
        for para in re.findall(r"<p[^>]*>(.*?)</p>", rest, re.S):
            line = " ".join(html.unescape(re.sub(r"<[^>]+>", "", para)).split())
            m = re.match(r"[A-Za-z]{3,9},\s*([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})\s+at\s+(\d{1,2}(?::\d{2})?\s*[AaPp]\.?[Mm])", line)
            if m:
                break
        if not m or m.group(1).lower() not in MONTHS:
            unread.append(clean(title))
            continue
        d = month_day(m.group(1), int(m.group(2)), today)
        tix = re.search(r'href="(https://(?:www\.)?tixr\.com/[^"]+)"', rest)
        out.append({"title": clean(title).title() if clean(title).isupper() else clean(title), "start": at(d, clock(m.group(3))),
                    "room": None, "performers": [], "link": tix.group(1) if tix else href})
    if unread:
        print(f"[comedy_shows] The Upstairs Comedy Club: {len(unread)} of {len(unread) + len(out)} shows on the page have no "
              f"date line the reader could read (left out): {'; '.join(unread)[:300]}", file=sys.stderr)
        if len(unread) > len(out):
            raise ValueError(f"only {len(out)} of {len(unread) + len(out)} shows on the page could be read; its layout may have changed")
    return out


def dynasty(today: date) -> list[dict]:
    base = "https://calendar.dynastytypewriter.com"
    s = get(base + "/")
    out = []
    for href, title, body in re.findall(r'<a href="(/shows/[^"]+)"[^>]*>((?:(?!</a>).)*?class="uui-heading-xxsmall-2">[^<]+</h3>)((?:(?!</a>).)*?)</a>', s, re.S):
        name = clean(re.search(r'class="uui-heading-xxsmall-2">([^<]+)</h3>', title).group(1))
        dm = re.search(r'cal-start-date">([A-Z][a-z]+) (\d{1,2}), (\d{4})</div>', body)
        show = re.search(r'Show:</div>\s*<div[^>]*>([^<]+)</div>', body)
        if not dm:
            continue
        d = date(int(dm.group(3)), MONTHS[dm.group(1)[:3].lower()], int(dm.group(2)))
        out.append({"title": name, "start": at(d, clock(show.group(1)) if show else None), "room": None,
                    "performers": [], "link": base + href})
    return out


def elysian(today: date) -> list[dict]:
    s = get("https://calendar.elysiantheater.com/")
    out = []
    for room, card in re.findall(r'<div data-room="([^"]*)"[^>]*>\s*<article class="card"(.*?)</article>', s, re.S):
        if room.lower() == "livestream":
            continue
        a = re.search(r'<a href="(https://calendar\.elysiantheater\.com/shows/[^"]+)"[^>]*>(.*?)<span class="visually-hidden"[^>]*>\s*—\s*[A-Za-z]+, ([A-Za-z]+) (\d{1,2}), (\d{4})', card, re.S)
        meta = clean((re.search(r'class="card__meta"[^>]*>(.*?)</p>', card, re.S) or [None, ""])[1])
        if not a:
            continue
        d = date(int(a.group(5)), MONTHS[a.group(3)[:3].lower()], int(a.group(4)))
        show = re.search(r"([\d:]+\s*[AP]M)\s*show", meta, re.I)
        out.append({"title": clean(a.group(2)), "start": at(d, clock(show.group(1)) if show else clock(meta)),
                    "room": room or None, "performers": [], "link": a.group(1)})
    return out


def comedy_store(today: date) -> list[dict]:
    """The Comedy Store's week pages (/calendar/by-week/<Monday>, Monday to Sunday) are plain HTML with every
    show, room and lineup; only its main /calendar page loads later days with JavaScript. Reads each week
    the job keeps ('ahead_days': five or six pages for 30 days; it was two or three for a week until the owner
    approved the rest for the page's date menu, December 29, 2026)."""
    base = "https://thecomedystore.com"
    cfg = load_config("comedy-venues.json")
    ahead = ahead_days(cfg, int(cfg.get("window_days", 14)), "comedy-venues.json")
    monday = today - timedelta(days=today.weekday())
    out, seen = [], set()
    while monday <= today + timedelta(days=ahead):
        s = get(f"{base}/calendar/by-week/{monday.isoformat()}")
        for item in s.split('class="bg-black bg-opacity-75')[1:]:
            a = re.search(r'class="font-cooper display-6 show-title">\s*<a href="(/calendar/show/[^"]+)">(.*?)</a>', item, re.S)
            # The phone layout's line: "Mon | Nov 30 … 7:30 PM", then the room after its two-letter badge.
            when = re.search(r"([A-Za-z]{3}) \| ([A-Za-z]{3}) (\d{1,2})\s*<i[^>]*fa-clock[^>]*></i>&nbsp;([^<]+)</div>", item)
            if not (a and when) or a.group(1) in seen:
                continue
            seen.add(a.group(1))
            room = re.search(r'slidevenue"><span[^>]*>[^<]*</span>([^<]+)</h3>', item)
            lineup = re.search(r'class="lineup-head[^"]*">(.*?)</h4>', item, re.S)
            performers = [clean(p) for p in re.findall(r'<a href="[^"]*/comedians/[^"]*"[^>]*>(.*?)</a>', lineup.group(1))] if lineup else []
            d = month_day(when.group(2), int(when.group(3)), today)
            # Straight to the ticket page when the listing has one (its "Buy Tickets" button, on Leap Events or
            # ShowClix); otherwise the club's own show page.
            tix = re.search(r'<a href="(https://[^"]*(?:leapevents|showclix)[^"]*)"[^>]*class="[^"]*the-ticket', item)
            out.append({"title": clean(a.group(2)), "start": at(d, clock(when.group(4))),
                        "room": clean(room.group(1)) if room else None, "performers": performers[:8],
                        "link": tix.group(1) if tix else base + a.group(1)})
        monday += timedelta(days=7)
    return out


def ice_house(today: date) -> list[dict]:
    """The Ice House's calendar is a Tockify widget; Tockify publishes it as an iCal feed for calendar apps
    (one request). Tockify's robots.txt disallows /api/, where the feed lives; the owner chose to use the feed
    anyway (November 29, 2026). Social Hour and trivia on the bar and patio aren't comedy, so they're left out."""
    s = get("https://tockify.com/api/feeds/ics/theicehouse").replace("\r\n", "\n")
    s = re.sub(r"\n[ \t]", "", s)  # unfold continued lines
    unescape = lambda v: re.sub(r"\\([,;\\])", r"\1", v).replace("\\n", " ").replace("\\N", " ").strip()  # noqa: E731
    out = []
    for ev in s.split("BEGIN:VEVENT")[1:]:
        f = {}
        for line in ev.split("\n"):
            m = re.match(r"([A-Z-]+)((?:;[^:]*)?):(.*)", line)
            if m and m.group(1) not in f:
                f[m.group(1)] = (m.group(2), m.group(3))
        title = re.sub(r":(?=[A-Za-z])", ": ", unescape(f.get("SUMMARY", ("", ""))[1]))  # "Presents:Francisco"
        cat = f.get("CATEGORIES", ("", ""))[1].upper()
        if not title or "PATIO" in cat or re.match(r"(social hour|trivia)\b", title, re.I):
            continue
        params, value = f.get("DTSTART", ("", ""))
        m = re.match(r"(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2}))?", value)
        if not m:
            continue
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if m.group(4) is None:  # all-day entry
            start = at(date(y, mo, d), None)
        else:
            zone = ZoneInfo("UTC") if value.endswith("Z") else LA
            start = datetime(y, mo, d, int(m.group(4)), int(m.group(5)), tzinfo=zone).astimezone(LA).isoformat()
        room = "Legendary Room" if "LEGENDARY" in cat else "California Room" if "CALIFORNIA" in cat else None
        link = (f.get("X-TKF-PROMOTION-BUTTON") or f.get("URL") or ("", ""))[1].strip()
        out.append({"title": title, "start": start, "room": room, "performers": [],
                    "link": link if link.startswith("https://") else "https://tockify.com/theicehouse/"})
    return out


READERS = {"The Comedy Store": comedy_store, "The Ice House": ice_house, "Hollywood Improv": improv, "The Upstairs Comedy Club": upstairs, "Dynasty Typewriter": dynasty, "The Elysian": elysian}


def fetch() -> dict:
    venues = {v["name"]: v for v in load_config("comedy-venues.json").get("venues", [])}
    cfg = load_config("comedy-venues.json")
    window = int(cfg.get("window_days", 14))
    ahead = ahead_days(cfg, window, "comedy-venues.json")  # the page lists `window` days; its date menu reaches `ahead`
    today = datetime.now(LA).date()
    last = today + timedelta(days=ahead)
    try:
        prev = json.loads((DATA_DIR / "comedy_shows.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    prev_clubs = prev.get("clubs", {})

    shows, clubs = [], {}
    for name, reader in READERS.items():
        v = venues.get(name, {})
        try:
            common.last_page = ""  # so an empty result is described by this reader's own page
            found = reader(today)
            if not found:
                raise ValueError("no shows found on the page; its layout may have changed" + common.empty_page_note())
            kept = [s for s in found if today.isoformat() <= s["start"][:10] <= last.isoformat()]
            # 'on_page' is every show the reader read, however far ahead: what the health check watches, so a
            # club's quiet week (The Elysian dark over the holidays) isn't taken for a page that stopped parsing.
            clubs[name] = {"ok": True, "checked": now_iso(), "last_ok": now_iso(), "shows": len(kept),
                           "on_page": len(found), "error": None}
        except Exception as e:  # noqa: BLE001
            kept = [s for s in prev.get("shows", []) if s.get("venue") == name and s["start"][:10] >= today.isoformat()]
            clubs[name] = {"ok": False, "checked": now_iso(), "last_ok": (prev_clubs.get(name) or {}).get("last_ok"),
                           "shows": len(kept), "error": f"{type(e).__name__}: {e}"[:200]}
            print(f"[comedy_shows] {name}: {clubs[name]['error']}; keeping {len(kept)} shows from the last good read", file=sys.stderr)
            shows.extend(kept)
            continue
        for s in kept:
            shows.append({**s, "venue": name, "neighborhood": v.get("neighborhood"), "kind": "comedy", "source": "venue page"})
        print(f"[comedy_shows] {name}: {len(kept)} shows in the next {ahead} days", file=sys.stderr)

    if not any(c["ok"] for c in clubs.values()) and not shows:
        raise RuntimeError("no club's calendar could be read")
    shows.sort(key=lambda s: s["start"])
    return {"window_days": window, "ahead_days": ahead, "shows": shows, "clubs": clubs}


if __name__ == "__main__":
    sys.exit(run("comedy_shows", fetch))
