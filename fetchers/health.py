"""Health check: is every source and page reader still working? (owner, November 29, 2026)

Runs at the end of the daily workflow and looks at what the other jobs wrote; it calls no outside service
except this dashboard's own published Eventbrite file (built at deploy time, never committed).

For each check it records ok, warn or fail:
  - fail: the last attempt errored, or the data is older than its limit (weather 6 hours, daily
    sources 36 hours, Eventbrite 6 hours).
  - warn: a page reader or feed found far fewer items than usual: under a third of its median over the last
    seven runs, when that median is at least 6. That's the sign of a redesign that still loads but no longer
    parses. Page readers are counted by everything they read from the page ('on_page'), not only the coming
    week, so a venue's quiet week doesn't look like a broken page. Also JamBase near this dashboard's monthly stop.
A problem counts toward an alert only after two daily runs in a row ("streak"), so a one-off timeout doesn't
email anyone. The workflow opens one GitHub issue (label "data-health") for problems with a streak of 2 or
more, updates it while they last, and closes it when everything recovers.

Writes data/health.json (the page shows a one-line notice for any problem) and data/health_issue.md (the
issue text; empty when there's nothing to report).
"""

from __future__ import annotations

import json
import statistics
import sys
import urllib.request
from datetime import datetime, timezone

from common import DATA_DIR, USER_AGENT, now_iso, run

SITE = "https://mr-norris.github.io/interests-dashboard/"
HISTORY = 7

# (data file, label, max age in hours)
FRESHNESS = [
    ("weather", "Weather", 6), ("word_of_day", "Word of the day", 36),
    ("restaurants", "Restaurant headlines (Eater LA, L.A. TACO)", 36), ("date_night", "Date night", 36), ("drinks", "Drinks", 36), ("quick_bites", "Quick Bites", 36), ("art", "Art", 36),
    ("comedy", "Comedy venue list", 36), ("comedy_shows", "Comedy calendars", 36), ("venue_pages", "Venue calendars", 36),
    ("jambase", "JamBase", 36), ("live_music", "Live music", 36), ("repertory", "Repertory film", 36),
    ("nineteen_hz", "19hz.info listing", 36), ("adventurers_club", "The Adventurers' Club's calendar", 36),
    ("skylight_books", "Skylight Books' RSVP listing", 36),
]


def load(name: str) -> dict:
    try:
        return json.loads((DATA_DIR / f"{name}.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def age_hours(iso: str | None) -> float | None:
    if not iso:
        return None
    return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() / 3600


def published_eventbrite() -> dict:
    try:
        req = urllib.request.Request(SITE + "data/eventbrite_shows.json", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except Exception:  # noqa: BLE001
        return {}


def counts() -> dict[str, tuple[str, int]]:
    """Item counts worth watching for sudden drops: key -> (label, count)."""
    out: dict[str, tuple[str, int]] = {}
    cs = (load("comedy_shows").get("data") or {})
    # A reader's 'on_page' (every item it read from the page, however far ahead) when it has one, so a quiet week
    # at a venue isn't taken for a broken page; otherwise (a failed read, or older data) what's inside the window.
    seen = lambda c, inside: int(c.get("on_page", c.get(inside)) or 0)  # noqa: E731
    for club, c in (cs.get("clubs") or {}).items():
        out[f"comedy:{club}"] = (f"{club}'s calendar", seen(c, "shows"))
    vp = (load("venue_pages").get("data") or {})
    for venue, v in (vp.get("venues") or {}).items():
        out[f"venue:{venue}"] = (f"{venue}'s calendar", seen(v, "shows"))
    rp = (load("repertory").get("data") or {})
    for cinema, c in (rp.get("cinemas") or {}).items():
        if c.get("may_be_empty"):
            continue  # mostly a stage (the Alex): weeks with no film are normal; a failed read is still reported
        out[f"cinema:{cinema}"] = (f"{cinema}'s schedule", seen(c, "screenings"))
    jb = (load("jambase").get("data") or {})
    if jb:
        out["jambase:events"] = ("JamBase shows", len(jb.get("events") or []))
    hz = (load("nineteen_hz").get("data") or {})
    if hz:
        out["19hz:events"] = ("19hz.info's listing", int(hz.get("events") or 0))  # every event on the page, not only the kept ones
    ac = (load("adventurers_club").get("data") or {})
    if ac:
        out["calendar:adventurers_club"] = ("The Adventurers' Club's calendar", int(ac.get("on_page") or 0))  # every event in the file, closed nights too
    sb = (load("skylight_books").get("data") or {})
    if sb:
        out["calendar:skylight_books"] = ("Skylight Books' RSVP listing", int(sb.get("on_page") or 0))  # every event on the listing
    eb = (published_eventbrite().get("data") or {})
    by_venue: dict[str, int] = {}
    for s in eb.get("shows") or []:
        # A talk series moves from bar to bar, so it's counted by its own name, not by each night's venue.
        name = s.get("series") or s.get("venue") or "?"
        by_venue[name] = by_venue.get(name, 0) + 1
    for venue, n in by_venue.items():
        out[f"eventbrite:{venue}"] = (f"Eventbrite: {venue}", n)
    for key in [k for k in load("health").get("data", {}).get("history", {}) if k.startswith("eventbrite:")]:
        out.setdefault(key, (f"Eventbrite: {key.split(':', 1)[1]}", 0))  # a venue that vanished entirely
    return out


def fetch() -> dict:
    prev = load("health").get("data") or {}
    prev_streak = {c["key"]: c for c in prev.get("checks", [])}
    history: dict[str, list[int]] = prev.get("history", {})
    checks = []

    def add(key: str, label: str, status: str, detail: str) -> None:
        streak = (prev_streak.get(key, {}).get("streak", 0) + 1) if status != "ok" else 0
        since = prev_streak.get(key, {}).get("since") if streak > 1 else (now_iso() if streak else None)
        checks.append({"key": key, "label": label, "status": status, "detail": detail, "streak": streak, "since": since})

    # Freshness and errors, per data file.
    for name, label, limit in FRESHNESS:
        f = load(name)
        if not f:
            add(f"file:{name}", label, "fail", "no data file")
            continue
        age = age_hours(f.get("fetched_at"))
        if f.get("error"):
            add(f"file:{name}", label, "fail", f"last update failed: {str(f['error'])[:140]}")
        elif age is None or age > limit:
            add(f"file:{name}", label, "fail", f"data is {round(age or 0)} hours old (limit {limit})")
        else:
            add(f"file:{name}", label, "ok", f"updated {round(age, 1)} hours ago")

    # Each page reader's own status (a club whose page failed to load or parse).
    for name, key in (("comedy_shows", "clubs"), ("venue_pages", "venues"), ("repertory", "cinemas")):
        for club, c in ((load(name).get("data") or {}).get(key) or {}).items():
            if not c.get("ok"):
                add(f"reader:{club}", f"{club}'s calendar", "fail", f"couldn't be read: {str(c.get('error'))[:140]}; showing the last good shows")

    # The restaurant feeds read beside Eater LA's (restaurants.py keeps each one's error to itself).
    for feed, c in ((load("restaurants").get("data") or {}).get("feeds") or {}).items():
        if not c.get("ok"):
            add(f"reader:{feed}", f"{feed}'s feed", "fail", f"couldn't be read: {str(c.get('error'))[:140]}; its earlier stories stay")

    # Eventbrite is built at deploy time; check the published copy.
    eb = published_eventbrite()
    eb_age = age_hours(eb.get("fetched_at"))
    if not eb:
        add("file:eventbrite_shows", "Eventbrite", "fail", "the published Eventbrite file couldn't be loaded")
    elif eb.get("error"):
        add("file:eventbrite_shows", "Eventbrite", "fail", f"last update failed: {str(eb['error'])[:140]}")
    elif eb_age is None or eb_age > 6:
        add("file:eventbrite_shows", "Eventbrite", "fail", f"data is {round(eb_age or 0)} hours old (limit 6)")
    else:
        add("file:eventbrite_shows", "Eventbrite", "ok", f"updated {round(eb_age, 1)} hours ago")

    # Sudden drops: a page that still loads but no longer parses, or a source that dried up.
    for key, (label, n) in counts().items():
        past = history.get(key, [])
        median = statistics.median(past) if past else 0
        if past and median >= 6 and n < median / 3:
            add(f"drop:{key}", label, "warn", f"found {n} (usually about {round(median)}); its page or feed may have changed")
        history[key] = (past + [n])[-HISTORY:]

    # JamBase close to this dashboard's monthly stop.
    q = ((load("jambase").get("data") or {}).get("quota") or {})
    used = (q.get("used_before_run") or 0) + (q.get("calls_this_run") or 0)
    if q.get("stop_at") and used >= 0.9 * q["stop_at"]:
        add("jambase:quota", "JamBase calls", "warn", f"{used} of {q['stop_at']} calls used this period")

    problems = [c for c in checks if c["status"] != "ok"]
    alert = [c for c in problems if c["streak"] >= 2]
    lines = []
    if alert:
        lines.append("The dashboard's daily health check found problems that have lasted two or more daily runs:\n")
        for c in alert:
            lines.append(f"- **{c['label']}**: {c['detail']} (since {(c['since'] or '')[:10]}, {c['streak']} runs)")
        lines.append("\nEach source keeps showing its last good data meanwhile. This issue updates itself daily and "
                     "closes on its own when everything recovers. See `data/health.json` for every check.\n\ncc @mr-norris")
    (DATA_DIR / "health_issue.md").write_text("\n".join(lines) + ("\n" if lines else ""))
    for c in problems:
        print(f"[health] {c['status'].upper()} {c['label']}: {c['detail']} (streak {c['streak']})", file=sys.stderr)
    print(f"[health] {len(checks) - len(problems)} ok, {len(problems)} problems, {len(alert)} alerting", file=sys.stderr)
    return {"checks": checks, "problems": len(problems), "alerting": len(alert), "history": history}


if __name__ == "__main__":
    sys.exit(run("health", fetch))
