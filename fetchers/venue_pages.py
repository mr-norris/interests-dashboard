"""Live music (section 5): shows read from music venues' own calendar pages, where JamBase misses things.

The owner approved reading Permanent Records Roadhouse's calendar on November 29, 2026, and The High Low's
public calendar feed on November 30, 2026. For the Roadhouse: JamBase lists only
its ticketed concerts, and its own page also lists trivia, comedy and free events (and had a show JamBase
lacked). The site has no robots.txt (so no limits) and no terms of use were found. One request a day, with
the dashboard's generic User-Agent; only date, time, acts, price and ticket link are kept.

When a venue's page is read, live_music.py uses it instead of JamBase for that venue, so shows don't appear
twice; a hand-entered show still wins on the same night. A venue whose page fails or stops parsing keeps its
last good shows and its error is recorded.

Largo at the Coronet is read from its ticket seller's listing instead (the owner's choice, December 29, 2026;
see the note above largo_listing below).

Rows with a DICE ticket link and no kind get the kind DICE gives the event (see add_dice_kinds below).

Run daily. Writes data/venue_pages.json.
"""

from __future__ import annotations

import html
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import common
from common import DATA_DIR, USER_AGENT, load_config, now_iso, run, title_kind

LA = ZoneInfo("America/Los_Angeles")
AHEAD_DAYS = 180
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"], 1)}
SKIP = re.compile(r"(?i)closed for|record store open|details coming soon|private event")


def get(url: str) -> str:
    return common.get_page(url)


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def next_date(month: str, day: int, today: date) -> date:
    m = MONTHS[month.lower()]
    d = date(today.year, m, day)
    return d if d >= today - timedelta(days=1) else date(today.year + 1, m, day)


def start_time(s: str) -> tuple[int, int]:
    """'6PM', '9:30', '12-8PM' (noon to 8), '9PM'. Evening is assumed when no AM/PM is given."""
    m = re.match(r"\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?(?:\s*-\s*\d{1,2}(?::\d{2})?\s*(am|pm))?", s, re.I)
    if not m:
        return 20, 0
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    suffix = (m.group(3) or m.group(4) or "").lower()
    if suffix == "am":
        h = h % 12
    elif suffix == "pm" or h < 12:
        h = h % 12 + 12 if h != 12 else 12
    return h, mi


def tidy_price(price: str) -> str | None:
    """'$10 ADVANCE / $15 DOS' -> '$10 advance, $15 at the door'; '$5 PER / PLAYER' -> '$5 per player'."""
    if re.search(r"(?i)\bfree\b", price):
        return "Free"
    parts: list[str] = []
    for tok in [t.strip() for t in price.split("/") if t.strip()]:
        if tok.startswith("$") or not parts:
            parts.append(tok)
        else:
            parts[-1] += " " + tok
    words = {"ADVANCE": "advance", "DOS": "at the door", "PER": "per", "PLAYER": "player", "DOOR": "at the door"}
    out = ", ".join(" ".join(words.get(w.upper(), w) for w in p.split()) for p in parts)
    return out[:40] if out and out != "$" else None


def permanent_records_roadhouse(today: date) -> list[dict]:
    s = get("https://www.permanentrecordsroadhouse.com/")
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", s, re.S | re.I):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)
        if len(cells) < 2:
            continue
        mid = cells[1]
        when = re.search(r"<i>\s*[A-Za-z]+,\s*([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s*(?:-\s*([^<]*))?</i>", mid)
        if not when or when.group(1).lower() not in MONTHS:
            continue
        acts_html = mid[when.end():]
        acts = [clean(a) for a in re.split(r"(?i)<br\s*/?>", acts_html) if clean(a)]
        if not acts or SKIP.search(" ".join(acts)) or not when.group(3):
            continue
        right = cells[2] if len(cells) > 2 else ""
        link = re.search(r'href="(https://[^"]+)"', right)
        price = clean(re.sub(r"(?i)<a .*?</a>", " ", re.sub(r"(?i)<br\s*/?>", " / ", right))).strip(" /")
        cover = tidy_price(price)
        d = next_date(when.group(1), int(when.group(2)), today)
        h, mi = start_time(when.group(3))
        title = acts[0]
        out.append({
            "title": title,
            "start": datetime(d.year, d.month, d.day, h, mi, tzinfo=LA).isoformat(),
            "doors": None,
            "cover": cover,
            "performers": acts[1:8],
            "link": link.group(1) if link else "https://www.permanentrecordsroadhouse.com/",
            "kind": title_kind(title),
        })
    return out


def the_high_low(today: date) -> list[dict]:
    """The High Low (Atwater Village) publishes its calendar through The Events Calendar's public WordPress feed
    (owner's OK, November 30, 2026; robots.txt allows all). One request covers the next 30 days, which is
    karaoke most nights, Music Mondays and residencies."""
    end = today + timedelta(days=30)
    url = ("https://thehighlowbar.com/wp-json/tribe/events/v1/events?per_page=50"
           f"&start_date={today.isoformat()}&end_date={end.isoformat()}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        status, ctype, body = resp.status, resp.headers.get("Content-Type"), resp.read()
    try:
        data = json.loads(body)
    except ValueError:
        # Say what came back instead of the feed (an empty body, a holding page, a bot check), so the cause shows.
        start = re.sub(r"\s+", " ", body[:60].decode("utf-8", "replace")).strip()
        raise ValueError(f"not the events feed: HTTP {status}, {ctype or 'no content type'}, "
                         f"{len(body)} bytes, starts {start!r}") from None
    out = []
    for e in data.get("events", []):
        title = clean(e.get("title"))
        start = e.get("start_date") or ""
        if not title or not start or e.get("all_day"):
            continue
        dt = datetime.fromisoformat(start).replace(tzinfo=ZoneInfo(e.get("timezone") or "America/Los_Angeles"))
        cost = clean(e.get("cost") or "")
        out.append({
            "title": title,
            "start": dt.isoformat(),
            "doors": None,
            "cover": "Free" if cost.lower() == "free" else (cost or None),
            "performers": [],
            "link": e.get("url") or "https://thehighlowbar.com/events/",
            "kind": title_kind(title),
        })
    return out


# ---------- Largo at the Coronet ----------
#
# Largo's own site sits behind a bot check that refuses the job, which isn't worked around. Every ticket it sells
# goes through See Tickets (Eventim US), whose listing for the room is plain HTML: 12 shows a page, each with a
# name, a date and its ticket link, and nothing about the time or whether it is comedy or music. The time is on
# each show's own ticket page.
#
# Eventim's US terms bar automated access without written permission. The owner chose to read the listing anyway
# (December 29, 2026, issue #37; he had declined on December 2), because hand entry wasn't keeping up.
#
# Requests: the listing's first page once a day (about two weeks of shows), and each show's page once, when the
# show first comes within LARGO_PAGE_DAYS, at most LARGO_PAGES_PER_RUN a run. A page that can't be read ends the
# page reads for that run (nothing is retried, and a refusal is never worked around); the show is listed at
# Largo's usual 8 PM until its page is read on a later day. Only the name, date, time and ticket link are kept.
#
# The listing covers only its first page, so JamBase still supplies the room's concerts after that page's last
# show ('through' in the data; live_music.py). Whether a row is comedy or a concert is settled there too.

LARGO = "Largo at the Coronet"
LARGO_SITE = "https://wl.eventim.us"
LARGO_PAGES_PER_RUN = 8
LARGO_PAGE_DAYS = 14
LARGO_USUAL_TIME = "20:00"


def largo_listing(page: str) -> list[dict]:
    """The shows on the listing: each one's id, name, day and ticket link, in the listing's order."""
    out, seen = [], set()
    for block in re.split(r'<div id="li\d+" class="search-event">', page)[1:]:
        a = re.search(r'<a href="(/event/[^"/]+/(\d+)[^"]*)" aria-label="Buy tickets for ([^"]*) on ([A-Za-z]+) (\d{1,2}) (\d{4})"', block)
        if not a or a.group(4).lower() not in MONTHS or a.group(2) in seen:
            continue
        seen.add(a.group(2))
        name = re.search(r'<div class="event-name">(.*?)</div>', block, re.S)
        title = clean(name.group(1)) if name else clean(a.group(3))
        if not title:
            continue
        out.append({"id": a.group(2), "title": title, "link": LARGO_SITE + html.unescape(a.group(1)),
                    "day": date(int(a.group(6)), MONTHS[a.group(4).lower()], int(a.group(5))).isoformat()})
    return out


def largo_show_page(page: str) -> dict | None:
    """What a show's ticket page says: {'time': '20:00', 'place': 'Largo at the Coronet'}. None when the page
    doesn't give a time (a waiting-room page, a page for a show that has gone)."""
    t = re.search(r"'eventTime'\s*:\s*'(\d{1,2}):(\d{2})\s*([AaPp])[Mm]'", page)
    if not t or not 1 <= int(t.group(1)) <= 12 or int(t.group(2)) > 59:
        return None
    hour = int(t.group(1)) % 12 + (12 if t.group(3).lower() == "p" else 0)
    place = re.search(r"'eventLocation'\s*:\s*'\s*(?:at\s+)?([^']*)'", page)
    return {"time": f"{hour:02d}:{t.group(2)}", "place": clean(place.group(1)) if place else ""}


def largo_rows(listed: list[dict], pages: dict) -> tuple[list[dict], list[str], list[str]]:
    """The listing's shows as rows, with each show's time from its own page when that has been read. Returns the
    rows, the shows still at the usual time, and the shows whose page names another place (left out)."""
    rows, assumed, elsewhere = [], [], []
    for s in listed:
        page = pages.get(s["id"]) or {}
        if page.get("place") and "largo" not in page["place"].lower():
            elsewhere.append(f"{s['title']} ({s['day']}, at {page['place']})")
            continue
        d = date.fromisoformat(s["day"])
        h, mi = (int(x) for x in (page.get("time") or LARGO_USUAL_TIME).split(":"))
        row = {"title": s["title"], "start": datetime(d.year, d.month, d.day, h, mi, tzinfo=LA).isoformat(), "doors": None,
               "cover": None, "performers": [], "link": s["link"], "kind": title_kind(s["title"])}
        if not page.get("time"):
            row["time_assumed"] = True
            assumed.append(f"{s['title']} ({s['day']})")
        rows.append(row)
    return rows, assumed, elsewhere


def largo(today: date, pages: dict | None = None) -> list[dict]:
    """`pages` is what earlier runs read from each show's page, by show id; this adds to it and drops shows that
    have left the listing."""
    pages = {} if pages is None else pages
    listed = largo_listing(get(LARGO_SITE + "/largoatthecoronet"))
    if not listed:
        return []
    for gone in set(pages) - {s["id"] for s in listed}:
        del pages[gone]
    near = (today + timedelta(days=LARGO_PAGE_DAYS)).isoformat()
    unread = sorted((s for s in listed if s["id"] not in pages and today.isoformat() <= s["day"] <= near), key=lambda s: s["day"])
    for s in unread[:LARGO_PAGES_PER_RUN]:
        try:
            found = largo_show_page(get(s["link"]))
        except Exception as e:  # noqa: BLE001
            print(f"[venue_pages] {LARGO}: {s['title']} ({s['day']}): its ticket page couldn't be read "
                  f"({type(e).__name__}: {e})"[:300] + "; no more show pages this run", file=sys.stderr)
            break
        if not found:
            print(f"[venue_pages] {LARGO}: {s['title']} ({s['day']}): its ticket page gave no time "
                  f"(got {common.last_page})"[:300] + "; no more show pages this run", file=sys.stderr)
            break
        pages[s["id"]] = found
    rows, assumed, elsewhere = largo_rows(listed, pages)
    if assumed:
        print(f"[venue_pages] {LARGO}: listed at the usual 8 PM until their ticket pages are read: " + "; ".join(assumed), file=sys.stderr)
    if elsewhere:
        print(f"[venue_pages] {LARGO}: left out, not at Largo: " + "; ".join(elsewhere), file=sys.stderr)
    return rows


READERS = {"Permanent Records Roadhouse": permanent_records_roadhouse, "The High Low": the_high_low, LARGO: largo}
# Readers that see only the start of a venue's calendar: JamBase still supplies that venue's shows after the last
# one read ('through' in the data).
FIRST_PAGE_ONLY = {LARGO}

# DICE event types (owner, December 1, 2026). A venue's calendar row often gives only a show's name (Popular Kids
# Club, a comedy night at the Roadhouse, was shown as music). When the row's ticket link goes to DICE, the
# event's own DICE page says what kind of night it is, so this reads that one tag. DICE has no public API; its
# US Terms of Use (March 10, 2026) forbid crawling its pages with scripts, and its robots.txt allows general
# crawlers but blocks AI crawlers by name. The owner chose to read it anyway, at most DICE_MAX_PER_RUN
# requests a day, only for shows with no kind inside the What's on window, and each show once (the answer is
# kept in data/venue_pages.json). Only the kind is kept, never DICE's text.
DICE_MAX_PER_RUN = 8
DICE_LINK = re.compile(r"^https://(link\.)?dice\.fm/")
DICE_EVENT = re.compile(r"https://dice\.fm/event/[A-Za-z0-9_-]+")


DICE_LD_KINDS = {"MusicEvent": "music", "DanceEvent": "music", "ComedyEvent": "comedy"}
DICE_TAG = re.compile(r'tags_types\\?"\s*:\s*\[.*?value\\?"\s*:\s*\\?"([a-z_]+):([a-z_]+)')


def dice_kind_from_html(page: str) -> str | None:
    """'comedy', 'music' or 'event' from a DICE event page; None when the page names no type.

    Checked December 1, 2026 on a saved copy of the Popular Kids Club page: the event's schema.org JSON-LD has
    "@type": "ComedyEvent", and the page's state has tags_types with value "culture:comedy" (shown as a
    "Comedy" tag). The JSON-LD type is read first; the tag is the fallback. A generic "Event" decides nothing."""
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            t = item.get("@type") if isinstance(item, dict) else None
            if isinstance(t, str) and t.endswith("Event") and t != "Event":
                return DICE_LD_KINDS.get(t, "event")
    tag = DICE_TAG.search(page)
    if tag:
        group, name = tag.groups()
        return "music" if group == "music" else ("comedy" if name == "comedy" else "event")
    return None


def dice_kind(url: str) -> str | None:
    page = get(url)
    kind = dice_kind_from_html(page)
    if kind is None and "dice.fm/event/" not in url:
        # The short link (link.dice.fm) may answer with a page that sends browsers on by script.
        target = DICE_EVENT.search(page.replace("\\/", "/").replace("\\u002F", "/"))
        if target:
            kind = dice_kind_from_html(get(target.group(0)))
    return kind


def add_dice_kinds(shows: list[dict], prev: dict, today: date) -> dict:
    """Give rows with a DICE ticket link and no kind the kind DICE gives them. Returns counts for the output."""
    known = {s["link"]: s["dice_kind"] for s in prev.get("shows", []) if s.get("dice_kind")}
    # Asked only for shows in the page's own week ('window_days'), as before the job kept a month ('ahead_days'):
    # a show further out gets its kind when it comes inside the week.
    try:
        window = int(load_config("music-venues.json").get("window_days", 14))
    except SystemExit:
        window = 14
    last = (today + timedelta(days=window)).isoformat()
    asked = found = failed = 0
    for s in shows:
        link = s.get("link") or ""
        if s.get("kind") or not DICE_LINK.match(link):
            continue
        kind = known.get(link)
        if kind is None and s["start"][:10] <= last and asked < DICE_MAX_PER_RUN:
            asked += 1
            try:
                kind = dice_kind(link)
            except Exception as e:  # noqa: BLE001
                failed += 1
                print(f"[venue_pages] DICE {link}: {type(e).__name__}: {e}"[:200], file=sys.stderr)
        if kind:
            found += 1
            s["dice_kind"] = kind
            if kind != "music":
                s["kind"] = kind
    return {"asked": asked, "found": found, "failed": failed}


def fetch() -> dict:
    today = datetime.now(LA).date()
    last = (today + timedelta(days=AHEAD_DAYS)).isoformat()
    try:
        prev = json.loads((DATA_DIR / "venue_pages.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    shows, venues = [], {}
    largo_pages = dict(prev.get("largo_pages") or {})  # each Largo show's time, read once from its ticket page
    for name, reader in READERS.items():
        try:
            common.last_page = ""  # so an empty result is described by this reader's own page
            found = reader(today, largo_pages) if reader is largo else reader(today)
            if not found:
                raise ValueError("no shows found on the page; its layout may have changed" + common.empty_page_note())
            kept = [s for s in found if today.isoformat() <= s["start"][:10] <= last]
            # 'on_page': every show read, however far ahead (what the health check watches; see comedy_shows.py).
            venues[name] = {"ok": True, "last_ok": now_iso(), "shows": len(kept), "on_page": len(found), "error": None}
            if name in FIRST_PAGE_ONLY:
                venues[name]["through"] = max(s["start"][:10] for s in found)
            shows += [{**s, "venue": name, "source": "venue page"} for s in kept]
            print(f"[venue_pages] {name}: {len(kept)} shows", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            kept = [s for s in prev.get("shows", []) if s.get("venue") == name and s["start"][:10] >= today.isoformat()]
            before = prev.get("venues", {}).get(name) or {}
            venues[name] = {"ok": False, "last_ok": before.get("last_ok"),
                            "shows": len(kept), "error": f"{type(e).__name__}: {e}"[:200]}
            if before.get("through"):
                venues[name]["through"] = before["through"]
            shows += kept
            print(f"[venue_pages] {name}: {venues[name]['error']}; keeping {len(kept)} shows from the last good read", file=sys.stderr)
    if not any(v["ok"] for v in venues.values()) and not shows:
        raise RuntimeError("no venue page could be read")
    dice = add_dice_kinds(shows, prev, today)
    print(f"[venue_pages] DICE: {dice['asked']} pages read, {dice['found']} shows typed, {dice['failed']} failed", file=sys.stderr)
    shows.sort(key=lambda s: s["start"])
    return {"shows": shows, "venues": venues, "dice": dice, "largo_pages": largo_pages}


if __name__ == "__main__":
    sys.exit(run("venue_pages", fetch))
