"""Comedy shows from Eventbrite for venues that sell there (Lyric Hyperion, Peacock at Club Tee Gee).

Source: Eventbrite API v3, "list events by organizer", with a personal token in EVENTBRITE_TOKEN.
Without a token this does nothing, and the page shows the hand-entered shows only.

Eventbrite's API Terms (May 30, 2025) shape how this runs:
  - 3.1: no storing content about past events. So this output is NEVER committed to the repo
    (data/comedy_eventbrite.json is in .gitignore). The deploy workflow runs this script and puts the
    file straight into the published site, which only ever holds the latest deployment.
  - 3.2: every listing shows its title and a direct link to its Eventbrite page.
  - 3.3: no Eventbrite name or logo on the page.
  - 3.5: 1,000 calls an hour per token; this makes a few calls per deploy.

For Peacock, the week's lineup is read from the event description ("LINEUP THURSDAY NOVEMBER 19TH:"
followed by "Name - credit" lines) and attached only to the show on that date.

Writes data/comedy_eventbrite.json.
"""

from __future__ import annotations

import html
import os
import re
import sys
import urllib.parse
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from comedy import load_comedians, load_venues, norm, tracked_in
from common import get_json, run

LA = ZoneInfo("America/Los_Angeles")
API = "https://www.eventbriteapi.com/v3/"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]


def eb_get(path: str, token: str, params: dict | None = None) -> dict:
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    return get_json(url, headers={"Authorization": f"Bearer {token}"})


def organizer_events(org_id: str, token: str, last: date) -> list[dict]:
    out, page = [], 1
    while page <= 5:
        d = eb_get(f"organizers/{org_id}/events/", token, {
            "status": "live", "order_by": "start_asc", "time_filter": "current_future",
            "expand": "venue", "page_size": 50, "page": page,
        })
        events = d.get("events", [])
        out.extend(events)
        pag = d.get("pagination") or {}
        if not events or not pag.get("has_more_items"):
            break
        if events[-1]["start"]["local"][:10] > last.isoformat():
            break
        page += 1
    return out


def has_word(title: str, words: list[str]) -> bool:
    t = f" {norm(title)} "
    return any(f" {norm(w)} " in t for w in words)


def html_to_text(s: str) -> str:
    s = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>|</h\d>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s)


def description_text(event: dict, token: str) -> str:
    """The event's full description: structured content (newer events), else the legacy description."""
    parts = []
    try:
        sc = eb_get(f"events/{event['id']}/structured_content/", token, {"purpose": "listing"})
        for m in sc.get("modules", []):
            body = ((m.get("data") or {}).get("body") or {}).get("text")
            if body:
                parts.append(html_to_text(body))
    except Exception as e:  # noqa: BLE001
        print(f"[eventbrite] description for {event['id']}: {e}", file=sys.stderr)
    if not parts:
        parts.append(html_to_text((event.get("description") or {}).get("html") or ""))
        parts.append(event.get("summary") or "")
    return "\n".join(parts)


def parse_lineup(text: str) -> tuple[date | None, list[str]]:
    """Find 'LINEUP THURSDAY NOVEMBER 19TH:' and the 'Name - credit' lines after it.

    Returns (month/day as a date in a placeholder year, names). Stops at a blank line or 'And hosts'.
    """
    lines = [l.strip() for l in text.splitlines()]
    for i, line in enumerate(lines):
        m = re.match(r"(?i)^lineup\b[^A-Za-z]*(?:[a-z]+day\s+)?([a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\b", line)
        if not m or m.group(1).lower() not in MONTHS:
            continue
        when = date(2000, MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)))
        names = []
        for l in lines[i + 1:]:
            if not l and not names:
                continue  # blank lines right after the heading
            if not l or l.lower().startswith("and host"):
                break
            name = re.split(r"\s+[-–—]\s+", l, maxsplit=1)[0].strip(" •*")
            if name and len(name) <= 60:
                names.append(name)
        return when, names
    return None, []


def fetch() -> dict:
    token = os.environ.get("EVENTBRITE_TOKEN", "").strip()
    venues, window = load_venues()
    comedians = load_comedians()
    today = datetime.now(LA).date()
    last = today + timedelta(days=window)

    shows, errors = [], []
    for v in venues:
        eb = v.get("eventbrite")
        if not eb or not eb.get("organizer_id"):
            continue
        try:
            events = organizer_events(str(eb["organizer_id"]), token, last)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{v['name']}: {e}")
            continue
        for ev in events:
            title = (ev.get("name") or {}).get("text") or ""
            start_local = (ev.get("start") or {}).get("local")  # "2026-12-03T20:00:00"
            if not title or not start_local:
                continue
            day = date.fromisoformat(start_local[:10])
            if not (today <= day <= last):
                continue
            if eb.get("include_title_words") and not has_word(title, eb["include_title_words"]):
                continue
            if eb.get("exclude_title_words") and has_word(title, eb["exclude_title_words"]):
                continue
            url = ev.get("url") or ""
            if not url.startswith("https://"):
                continue
            show = {
                "title": title,
                "venue": v["name"],
                "start": datetime.fromisoformat(start_local).replace(tzinfo=LA).isoformat(),
                "doors": None,
                "performers": [],
                "price": None,
                "link": url,
                "source": "eventbrite",
                "recurring": bool(ev.get("is_series")),
            }
            # Lineups: only where the description names this date.
            if eb.get("include_title_words"):
                when, names = parse_lineup(description_text(ev, token))
                if when and (when.month, when.day) == (day.month, day.day):
                    show["performers"] = names
            hits, how = tracked_in(show, comedians)
            show["tracked"], show["tracked_by"] = hits, how
            shows.append(show)

    if errors and not shows:
        raise RuntimeError("; ".join(errors))
    shows.sort(key=lambda s: s["start"])
    return {"window_days": window, "shows": shows, "errors": errors}


if __name__ == "__main__":
    if not os.environ.get("EVENTBRITE_TOKEN", "").strip():
        print("[eventbrite] no EVENTBRITE_TOKEN set; skipping (the page shows hand-entered shows only)")
        sys.exit(0)
    sys.exit(run("comedy_eventbrite", fetch))
