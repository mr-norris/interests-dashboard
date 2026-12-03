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

Run daily, before live_music.py. Writes data/nineteen_hz.json.
"""

from __future__ import annotations

import html
import re
import sys
import unicodedata
import urllib.request
from datetime import date, datetime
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
                          "at_venue": at_venue})
    shows.sort(key=lambda s: s["start"])
    return shows, near, outside, sorted(unsure)


def fetch() -> dict:
    artists = load_config("live-artists.json").get("artists", [])
    venues = {venue_key(v["name"]): v["name"] for v in load_config("music-venues.json").get("venues", []) if v.get("name")}
    area = area_names()
    today = datetime.now(LA).date().isoformat()
    events = [e for e in parse(get(URL)) if e["start"][:10] >= today]
    if len(events) < MIN_EVENTS:
        raise ValueError(f"only {len(events)} events found on the page; its layout may have changed")

    shows, near, outside, unsure = select(events, artists, area, venues)
    print(f"[nineteen_hz] {len(events)} events on the page, {sum(in_area(e['city'], area) for e in events)} in the area, "
          f"{sum(1 for s in shows if s['tracked'])} by tracked artists, "
          f"{sum(1 for s in shows if s['at_venue'])} at the owner's venues", file=sys.stderr)
    if near:
        print("[nineteen_hz] a tracked name appears but not as its own billed act (not counted): " + "; ".join(near), file=sys.stderr)
    if outside:
        print("[nineteen_hz] tracked artists' shows outside greater LA and Long Beach (not shown): " + "; ".join(outside), file=sys.stderr)
    if unsure:
        print("[nineteen_hz] venue names that only contain one of the owner's venue names (not counted): " + "; ".join(unsure), file=sys.stderr)
    return {"url": URL, "events": len(events), "shows": shows, "near_misses": near, "outside_area": outside,
            "unsure_venues": unsure}


if __name__ == "__main__":
    sys.exit(run("nineteen_hz", fetch))
