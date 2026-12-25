"""Talks: The Adventurers' Club of Los Angeles' Thursday programs, from the club's own calendar file (issue #12).

The owner named the club's events page as the source and, on December 24, 2026, approved reading its calendar
file once a day. Checked the same day: the site (WordPress, with an events plugin) publishes its upcoming
events as an iCalendar file at /events.ics (11 events, through April 15, 2027) and as an RSS feed; its
robots.txt disallows only /wp-admin/ and names no crawler; it has no terms page, and its privacy page bars
re-using its photographs and its logo, neither of which is kept. The file loads without a key.

One request a day reads the file. Each event carries one of the club's own categories:
  - "Open Night": anyone may book a dinner ticket. Kept (the owner: every Open Night, the occasional film
    screening included, since this is the club he asked for).
  - "Club Dark": the club is closed that Thursday. Left out.
  - anything else (a Members Night, a category this job hasn't seen, none at all): left out and listed in the
    job output and under 'left_out', not guessed.
Which categories are kept and which mean closed are 'show' and 'closed' in config/adventurers-club.json.

An event with no time of day, or at an address other than the clubhouse, is left out and listed too: its row
would have no time, or the wrong neighborhood. Only the title, start time and the event's own page (where the
club sells its tickets) are kept; never the description or the picture.

Every kept night goes in the data, however far ahead; live_music.py puts the ones inside the week into the
merged list, where the page shows them under Before/After Dinner's Talks button.

Run daily, before live_music.py. Writes data/adventurers_club.json.
"""

from __future__ import annotations

import html
import re
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from common import empty_page_note, get_page, load_config, run

LA = ZoneInfo("America/Los_Angeles")
CONFIG = "config/adventurers-club.json"


def settings(cfg: dict) -> dict:
    """config/adventurers-club.json, checked. Stops with a message naming the field when something is off."""
    if not isinstance(cfg, dict):
        raise SystemExit(f"{CONFIG}: should be an object with 'calendar', 'venue', 'neighborhood', 'address' and 'show'")
    out = {}
    for key in ("calendar", "venue", "neighborhood", "address"):
        if not isinstance(cfg.get(key), str) or not cfg[key].strip():
            raise SystemExit(f"{CONFIG}: '{key}' is missing or empty")
        out[key] = cfg[key].strip()
    if not out["calendar"].startswith("https://"):
        raise SystemExit(f"{CONFIG}: 'calendar' should be an https link to the club's calendar file")
    for key in ("show", "closed"):
        names = cfg.get(key, [])
        if not isinstance(names, list) or any(not isinstance(n, str) or not n.strip() for n in names):
            raise SystemExit(f"{CONFIG}: '{key}' should be a list of the club's category names, like [\"Open Night\"]")
        out[key] = [n.strip() for n in names]
    if not out["show"]:
        raise SystemExit(f"{CONFIG}: 'show' needs at least one category, like \"Open Night\"")
    return out


# ---------- reading a calendar file ----------

def unfold(text: str) -> list[str]:
    """A calendar file's lines, with each long line that was split over several put back together (a
    continuation starts with a space or a tab)."""
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        elif raw.strip():
            lines.append(raw)
    return lines


def split_line(line: str) -> tuple[str, dict, str]:
    """'DTSTART;TZID=America/Los_Angeles:20270114T180000' as (name, parameters, value). The value starts at the
    first colon outside quotes, so a link's own colons stay in the value."""
    quoted = False
    for i, ch in enumerate(line):
        if ch == '"':
            quoted = not quoted
        elif ch == ":" and not quoted:
            head, value = line[:i], line[i + 1:]
            break
    else:
        return line.upper(), {}, ""
    name, *rest = head.split(";")
    params = {}
    for p in rest:
        k, _, v = p.partition("=")
        params[k.strip().upper()] = v.strip().strip('"')
    return name.strip().upper(), params, value


def text_value(value: str) -> str:
    """A text field as written: the file's backslashes taken out, HTML entities turned back into characters
    ("Q&amp;A"), runs of space squeezed."""
    out = re.sub(r"\\([nN,;\\])", lambda m: " " if m.group(1) in "nN" else m.group(1), value)
    return re.sub(r"\s+", " ", html.unescape(out)).strip()


def categories(value: str) -> list[str]:
    """'Club Dark,Weekly Program' as a list. A comma inside a name is written '\\,' and stays in the name."""
    return [c for c in (text_value(p) for p in re.split(r"(?<!\\),", value)) if c]


def start_time(params: dict, value: str) -> datetime | None:
    """An event's start in Los Angeles time, or None when it has no time of day (an all-day event) or can't be
    read. A time with no zone is the calendar's own, which is the club's."""
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?(Z?)", value.strip())
    if not m or params.get("VALUE", "").upper() == "DATE":
        return None
    y, mo, d, h, mi = (int(x) for x in m.groups()[:5])
    try:
        if m.group(7):
            return datetime(y, mo, d, h, mi, tzinfo=timezone.utc).astimezone(LA)
        try:
            zone = ZoneInfo(params["TZID"]) if params.get("TZID") else LA
        except Exception:  # noqa: BLE001 - a zone name this machine doesn't know
            zone = LA
        return datetime(y, mo, d, h, mi, tzinfo=zone).astimezone(LA)
    except ValueError:
        return None


def events(text: str) -> list[dict]:
    """Every event in a calendar file: its title, start, categories, place, link and, when it has no time of day,
    its date."""
    found: list[dict] = []
    ev: dict | None = None
    for line in unfold(text):
        name, params, value = split_line(line)
        if name == "BEGIN" and value.strip().upper() == "VEVENT":
            ev = {"title": "", "start": None, "day": None, "categories": [], "location": "", "link": None}
        elif name == "END" and value.strip().upper() == "VEVENT":
            if ev is not None:
                found.append(ev)
            ev = None
        elif ev is None:
            continue
        elif name == "SUMMARY":
            ev["title"] = text_value(value)
        elif name == "DTSTART":
            ev["start"] = start_time(params, value)
            day = re.match(r"(\d{4})(\d{2})(\d{2})", value.strip())
            ev["day"] = "-".join(day.groups()) if day else None
        elif name == "CATEGORIES":
            ev["categories"] += categories(value)
        elif name == "LOCATION":
            ev["location"] = text_value(value)
        elif name == "URL":
            ev["link"] = value.strip() or None
    return found


# ---------- which events are nights to show ----------

def squash(s: str) -> str:
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def sort_events(found: list[dict], cfg: dict, today: str) -> tuple[list[dict], list[dict]]:
    """(the nights to show, the events left out with why), from today on. Closed nights are dropped without a
    word: they are the club saying nothing is on."""
    show = {squash(c) for c in cfg["show"]}
    closed = {squash(c) for c in cfg["closed"]}
    home = squash(cfg["address"])
    shows, left_out = [], []
    for ev in found:
        day = ev["start"].date().isoformat() if ev["start"] else ev["day"]
        if not day or day < today:
            continue
        cats = {squash(c) for c in ev["categories"]}
        if cats & closed:
            continue
        why = None
        if not cats & show:
            why = "category: " + (", ".join(ev["categories"]) or "none")
        elif not ev["start"]:
            why = "no time of day"
        elif home not in squash(ev["location"]):
            why = "not at the clubhouse: " + (ev["location"][:80] or "no place given")
        elif not ev["title"]:
            why = "no title"
        if why:
            left_out.append({"title": ev["title"], "date": day, "why": why})
            continue
        shows.append({"title": ev["title"], "venue": cfg["venue"], "start": ev["start"].isoformat(), "link": ev["link"],
                      "neighborhood": cfg["neighborhood"]})
    shows.sort(key=lambda s: s["start"])
    return shows, left_out


def fetch() -> dict:
    cfg = settings(load_config("adventurers-club.json"))
    found = events(get_page(cfg["calendar"], accept="text/calendar, text/plain;q=0.8"))
    if not found:
        raise ValueError("no events in the club's calendar file" + empty_page_note())
    shows, left_out = sort_events(found, cfg, datetime.now(LA).date().isoformat())
    print(f"[adventurers_club] {len(found)} events in the file, {len(shows)} nights kept", file=sys.stderr)
    if left_out:
        print("[adventurers_club] left out (see 'show' in config/adventurers-club.json): "
              + "; ".join(f"{x['date']} {x['title']} ({x['why']})" for x in left_out), file=sys.stderr)
    # 'on_page': every event read, closed nights included (what the health check watches, as for the venue pages).
    return {"venue": cfg["venue"], "neighborhood": cfg["neighborhood"], "on_page": len(found), "shows": shows, "left_out": left_out}


if __name__ == "__main__":
    sys.exit(run("adventurers_club", fetch))
