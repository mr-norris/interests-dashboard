"""Live music: club nights from 19hz.info's Southern California listing, for tracked artists and the owner's venues.

The owner approved this source on December 2, 2026, to cover DJ nights that JamBase misses, including nights
listed only on Resident Advisor (which has no public API). 19hz.info is a hand-kept listing of electronic
music events. Checked the same day: no API or feed, no robots.txt (404), no terms or rule on automated access
on the listing page, and the page loads with the dashboard's generic User-Agent.

One request a day reads the listing page (one plain HTML table of a few hundred events). Two kinds of event
are kept (title, date, time, venue, city, price and ticket link): those that bill an artist from
config/live-artists.json, and, since December 3, 2026 (the owner: "keep any night at a venue on the list"),
those at a venue in config/music-venues.json. Everything else on the page is counted and dropped.

A venue counts only when its name on the listing is the config name, ignoring case, punctuation and a leading
"The" ("Fonda Theatre", "Gold Diggers"), and the event's city is in the area. A name that only contains a
config name is reported in the job output, not guessed.

A name counts only when it stands as its own billed act: at the start or end of the title or next to a
separator (a comma, a colon, "b2b", "w/", "with" and so on), with nothing but filler such as "all night long"
or "(DJ set)" in between. Plain whole-word matching would take "Boris Brejcha" for Boris. Titles that contain
a tracked name but fail that test are reported as near misses.

Kept: shows in greater Los Angeles and Long Beach (config/la-county.json), plus shows anywhere on the page by
artists marked 'any_location'. Multi-day events and titles that say "festival" are left out unless the artist
is marked 'allow_festivals'. A tribute night doesn't count as a tracked artist's show; at one of the owner's
venues it is still a night there.

Under the dated table the page has a second one, "Recurring": weekly and monthly club nights with a day label
("Wednesdays", "1st Thursdays") where a dated row has its date, and none of them repeated as dated rows. Since
December 9, 2026 (issue #51, the owner's OK) the job reads it in the same request and turns each row into its
nights inside the Live music window ('window_days' in config/music-venues.json), then keeps them by the same
two rules. A label it can't read is reported, not guessed. A recurring row has no end date: a night that has
stopped keeps showing until 19hz takes the row down.

Run daily, before live_music.py. Writes data/nineteen_hz.json.
"""

from __future__ import annotations

import html
import re
import sys
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from common import USER_AGENT, load_config, run

URL = "https://19hz.info/eventlisting_LosAngeles.php"
LA = ZoneInfo("America/Los_Angeles")
MIN_EVENTS = 20  # fewer rows than this means the page's layout changed

# Punctuation that separates billed acts. A hyphen counts only with a space on each side, so "El-P" stays whole.
SEPARATOR = re.compile(r"[,:;/|()\[\]{}+&•·–—]|\s-\s")
# Words that separate billed acts.
CONNECTIVES = {"b2b", "b3b", "with", "w", "x", "vs", "and", "feat", "featuring", "ft", "presents", "present", "meets", "plus"}
# Words allowed between a name and the nearest separator. "dj" is not a left filler: "DJ Boris" isn't Boris.
LEFT_FILLER = {"an", "evening", "night", "special", "guest", "guests", "live", "headliner"}
RIGHT_FILLER = {"all", "night", "long", "live", "dj", "set", "sets", "extended", "hybrid", "open", "to", "close",
                "friends", "residency", "tour", "show", "solo", "band", "album", "release", "party", "hr", "hour",
                "hours", "la", "debut", "sunset", "sunrise", "only", "performance"}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").casefold()


def tokens(s: str) -> tuple[list[str], list[bool]]:
    """A title's words (letters and digits only) and, for each word, whether a separator comes before it."""
    words, sep_before, last = [], [], 0
    text = fold(s)
    for m in re.finditer(r"[a-z0-9]+", text):
        words.append(m.group(0))
        sep_before.append(not sep_before or bool(SEPARATOR.search(text[last:m.start()])))
        last = m.end()
    return words, sep_before


def name_words(name: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", fold(name))


def billed(title: str, name: str) -> bool | None:
    """True when `name` is billed as its own act in `title`; None when it appears but only inside a longer
    name ("Boris Brejcha" for Boris); False when it doesn't appear at all. "&", "+" and "and" inside a name
    are interchangeable ("King Gizzard and the Lizard Wizard")."""
    joined = re.sub(r"\s*[&+]\s*", " and ", name)
    results = {_billed(title, n) for n in {name, joined, re.sub(r"(?i)\band\b", " ", joined)}}
    return True if True in results else (None if None in results else False)


def _billed(title: str, name: str) -> bool | None:
    words, sep_before = tokens(title)
    want = name_words(name)
    if not want:
        return False
    found = False
    for i in range(len(words) - len(want) + 1):
        if words[i:i + len(want)] != want:
            continue
        found = True
        j = i + len(want)
        k, left = i - 1, None
        while left is None:
            if k < 0 or sep_before[k + 1] or words[k] in CONNECTIVES:
                left = True
            elif words[k] in LEFT_FILLER:
                k -= 1
            else:
                left = False
        k, right = j, None
        while right is None:
            if k >= len(words) or sep_before[k] or words[k] in CONNECTIVES:
                right = True
            elif words[k] in RIGHT_FILLER or words[k].isdigit():
                k += 1
            else:
                right = False
        if left and right:
            return True
    return None if found else False


def start_time(when: str) -> tuple[int, int]:
    """'(9pm-2am)', '(8:15pm)', '(Fri: 12pm-Sun: 2pm)' -> the first time given. 9 PM when there is none."""
    m = re.search(r"\((?:[A-Za-z]{3}:\s*)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)", when, re.I)
    if not m:
        return 21, 0
    h, mi = int(m.group(1)) % 12, int(m.group(2) or 0)
    return (h + 12 if m.group(3).lower() == "pm" else h), mi


def parse(page: str) -> list[dict]:
    """Every event row in the page's first table."""
    tb = page.find("<tbody")
    te = page.find("</tbody>", tb)
    if tb < 0 or te < 0:
        return []
    out = []
    for row in re.findall(r"(?s)<tr>(.*?)</tr>", page[tb:te]):
        cells = re.split(r"(?i)<td[^>]*>", row)[1:]  # the page doesn't close every cell, so split on the opening tags
        if len(cells) < 7:
            continue
        day = re.search(r"(\d{4})/(\d{2})/(\d{2})", cells[6])
        what = clean(cells[1])
        if not day or " @ " not in what:
            continue
        title, _, where = what.rpartition(" @ ")
        city = re.search(r"\(([^()]*)\)\s*$", where)
        venue = where[:city.start()].strip() if city else where.strip()
        when = clean(cells[0])
        h, mi = start_time(when)
        try:
            start = datetime(int(day.group(1)), int(day.group(2)), int(day.group(3)), h, mi, tzinfo=LA)
        except ValueError:
            continue
        link = re.search(r"<a href='(https?://[^']+)'", cells[1])
        price = clean(cells[3]).split("|")[0].strip()
        out.append({
            "title": title.strip(),
            "venue": venue,
            "city": city.group(1).strip() if city else "",
            "start": start.isoformat(),
            "multi_day": "-" in when.split("(")[0],
            "cover": price[:60] or None,
            "link": link.group(1) if link else None,
        })
    return out


WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
ORDINALS = {"1st": 1, "first": 1, "2nd": 2, "second": 2, "3rd": 3, "third": 3, "4th": 4, "fourth": 4,
            "5th": 5, "fifth": 5, "last": -1}


def day_rule(label: str) -> tuple[int | None, int] | None:
    """A Recurring row's day label -> (which one in the month, weekday): "Wednesdays" is (None, 2), every week;
    "1st Thursdays" is (1, 3); "Last Fridays" is (-1, 4). None for anything else ("Mon-Fri", "Every other
    Tuesday"), which the job reports and leaves out."""
    w = re.findall(r"[a-z0-9]+", fold(label.split("(")[0]))
    if w[:1] == ["every"]:
        w = w[1:]
    nth = None
    if len(w) == 2 and w[0] in ORDINALS:
        nth, w = ORDINALS[w[0]], w[1:]
    if len(w) != 1:
        return None
    day = w[0][:-1] if w[0].endswith("s") else w[0]
    return (nth, WEEKDAYS.index(day)) if day in WEEKDAYS else None


def rule_dates(rule: tuple[int | None, int], first: date, last: date) -> list[date]:
    """The days from `first` to `last` that a day rule falls on."""
    nth, weekday = rule
    out = []
    d = first
    while d <= last:
        if d.weekday() == weekday and (
                nth is None
                or (nth > 0 and (d.day - 1) // 7 + 1 == nth)
                or (nth == -1 and (d + timedelta(days=7)).month != d.month)):
            out.append(d)
        d += timedelta(days=1)
    return out


def parse_recurring(page: str) -> list[dict]:
    """Every row of the page's "Recurring" table: the same cells as a dated row, with a day label first and no
    sort date at the end."""
    head = re.search(r"(?i)<h\d[^>]*id=['\"]recurring['\"]", page)
    tb = page.find("<tbody", head.start()) if head else -1
    te = page.find("</tbody>", tb)
    if tb < 0 or te < 0:
        return []
    out = []
    for row in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", page[tb:te]):  # these rows carry a class, unlike the dated ones
        cells = re.split(r"(?i)<td[^>]*>", row)[1:]
        if len(cells) < 4:
            continue
        what = clean(cells[1])
        if " @ " not in what:
            continue
        title, _, where = what.rpartition(" @ ")
        city = re.search(r"\(([^()]*)\)\s*$", where)
        when = clean(cells[0])
        link = re.search(r"<a href='(https?://[^']+)'", cells[1])
        price = clean(cells[3]).split("|")[0].strip()
        if re.fullmatch(r"(?i)\d{1,2}\+|all ages", price):
            price = ""  # a row with no price has only the age limit in this cell
        out.append({
            "title": title.strip(),
            "venue": where[:city.start()].strip() if city else where.strip(),
            "city": city.group(1).strip() if city else "",
            "when": when,
            "cover": price[:60] or None,
            "link": link.group(1) if link else None,
        })
    return out


def alike(a: str, b: str) -> bool:
    """Two titles for the same night: one's words run inside the other's ("Machine Club" and "Machine Club: NYE")."""
    x, y = " ".join(name_words(a)), " ".join(name_words(b))
    short, long_ = (x, y) if len(x) <= len(y) else (y, x)
    return bool(short) and f" {short} " in f" {long_} "


def recurring_nights(rows: list[dict], first: date, last: date, dated: list[dict]) -> tuple[list[dict], list[str]]:
    """The Recurring rows as dated events from `first` to `last`, in the shape parse() gives, each marked
    'recurring' ("weekly" or "monthly"), and the day labels that couldn't be read. A night the dated table
    already lists (same day, same venue, a like title) is left to the dated row."""
    listed: dict[tuple[str, str], list[str]] = {}
    for e in dated:
        listed.setdefault((e["start"][:10], venue_key(e["venue"])), []).append(e["title"])
    out, unread = [], []
    for r in rows:
        rule = day_rule(r["when"])
        if not rule:
            unread.append(f"{r['when']}: {r['title'][:60]} @ {r['venue']}")
            continue
        h, mi = start_time(r["when"])
        for d in rule_dates(rule, first, last):
            if any(alike(r["title"], t) for t in listed.get((d.isoformat(), venue_key(r["venue"])), [])):
                continue
            out.append({"title": r["title"], "venue": r["venue"], "city": r["city"],
                        "start": datetime(d.year, d.month, d.day, h, mi, tzinfo=LA).isoformat(),
                        "multi_day": False, "cover": r["cover"], "link": r["link"],
                        "recurring": "weekly" if rule[0] is None else "monthly"})
    return out, unread


def area_names() -> set[str]:
    la = load_config("la-county.json")
    return {" ".join(name_words(n)) for n in la.get("cities", []) + la.get("communities", [])}


def in_area(city: str, names: set[str]) -> bool:
    """19hz writes some cities as "DTLA/Los Angeles" or "Venice/Los Angeles": any part in the area counts."""
    return any(" ".join(name_words(part)) in names for part in re.split(r"[/,]", city))


def venue_key(s: str) -> str:
    """A venue's name for comparing with config/music-venues.json: no case, punctuation or leading "The"."""
    w = name_words(s)
    return " ".join(w[1:] if w[:1] == ["the"] and len(w) > 1 else w)


def select(events: list[dict], artists: list[dict], area: set[str], venues: dict[str, str]) -> tuple[list, list, list, list]:
    """The events to keep (a tracked artist is billed, or the venue is one of the owner's), then three lists for
    the job output: tracked names that appear but not as their own act, tracked artists' shows outside the area,
    and listing venues whose name only contains one of the owner's venue names. `venues` maps venue_key(name)
    to the name in config/music-venues.json."""
    shows, near, outside, unsure = [], [], [], set()
    for e in events:
        tribute = " tribute " in f" {' '.join(name_words(e['title']))} "
        festival = e["multi_day"] or bool(re.search(r"(?i)\bfest(ival)?\b", e["title"]))
        local = in_area(e["city"], area)
        key = venue_key(e["venue"])
        at_venue = venues.get(key) if local and not festival else None
        if local and not at_venue and key not in venues:
            for k, name in venues.items():
                if re.search(rf"\b{re.escape(k)}\b", key):
                    unsure.add(f"{e['venue']} ({e['city']}) for {name}")
        hits, anywhere = [], False
        for a in [] if tribute else artists:
            results = [billed(e["title"], n) for n in [a["name"], *a.get("also", [])]]
            if True in results:
                if festival and not a.get("allow_festivals"):
                    continue
                if not local and not a.get("any_location"):
                    outside.append(f"{a['name']}: {e['title'][:60]} ({e['city']}, {e['start'][:10]})")
                    continue
                hits.append(a["name"])
                anywhere = anywhere or (not local and bool(a.get("any_location")))
            elif None in results and local:
                near.append(f"{a['name']}: {e['title'][:80]} @ {e['venue']} ({e['start'][:10]})")
        if hits or at_venue:
            shows.append({"title": e["title"], "venue": e["venue"], "city": e["city"], "start": e["start"],
                          "cover": e["cover"], "link": e["link"], "tracked": sorted(set(hits)), "anywhere": anywhere,
                          "at_venue": at_venue,
                          **({"recurring": e["recurring"]} if e.get("recurring") else {})})
    shows.sort(key=lambda s: s["start"])
    return shows, near, outside, sorted(unsure)


def fetch() -> dict:
    artists = load_config("live-artists.json").get("artists", [])
    venue_cfg = load_config("music-venues.json")
    venues = {venue_key(v["name"]): v["name"] for v in venue_cfg.get("venues", []) if v.get("name")}
    area = area_names()
    now = datetime.now(LA)
    today = now.date().isoformat()
    page = get(URL)
    events = [e for e in parse(page) if e["start"][:10] >= today]
    if len(events) < MIN_EVENTS:
        raise ValueError(f"only {len(events)} events found on the page; its layout may have changed")

    # The Recurring table (issue #51): its rows become nights inside the Live music window, like a hand-entered
    # weekly night. They are counted apart from 'events', which the health check watches for the dated table.
    rows = parse_recurring(page)
    last = now.date() + timedelta(days=int(venue_cfg.get("window_days", 14)))
    nights, unread = recurring_nights(rows, now.date(), last, events)
    nights = [n for n in nights if datetime.fromisoformat(n["start"]) > now]  # not one that started earlier today

    shows, near, outside, unsure = select(events + nights, artists, area, venues)
    print(f"[nineteen_hz] {len(events)} events on the page, {sum(in_area(e['city'], area) for e in events)} in the area, "
          f"{sum(1 for s in shows if s['tracked'])} by tracked artists, "
          f"{sum(1 for s in shows if s['at_venue'])} at the owner's venues", file=sys.stderr)
    kept = [f"{s['title']} @ {s['venue']} ({s['start'][:10]})" for s in shows if s.get("recurring")]
    print(f"[nineteen_hz] {len(rows)} recurring nights on the page, {len(nights)} falling in the next "
          f"{(last - now.date()).days} days, {len(kept)} kept" + (": " + "; ".join(kept) if kept else ""), file=sys.stderr)
    if not rows:
        print("[nineteen_hz] no Recurring table found on the page (it may have moved or been renamed)", file=sys.stderr)
    if unread:
        print("[nineteen_hz] recurring nights whose day couldn't be read (not counted): " + "; ".join(unread), file=sys.stderr)
    if near:
        print("[nineteen_hz] a tracked name appears but not as its own billed act (not counted): " + "; ".join(near), file=sys.stderr)
    if outside:
        print("[nineteen_hz] tracked artists' shows outside greater LA and Long Beach (not shown): " + "; ".join(outside), file=sys.stderr)
    if unsure:
        print("[nineteen_hz] venue names that only contain one of the owner's venue names (not counted): " + "; ".join(unsure), file=sys.stderr)
    return {"url": URL, "events": len(events), "recurring_rows": len(rows), "recurring_unread": unread,
            "shows": shows, "near_misses": near, "outside_area": outside, "unsure_venues": unsure}


if __name__ == "__main__":
    sys.exit(run("nineteen_hz", fetch))
