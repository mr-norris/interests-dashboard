"""Live music (section 5): venue calendar links, plus shows from the hand-entered shows file.

No outside service is called. None of the owner's venues has a calendar feed (checked November 28, 2026),
so shows come from config/music-shows.json: nights the owner hears about, or what the owner's Muse agent
finds on Instagram (Muse runs outside this project; the dashboard never reads Instagram), plus JamBase
(data/jambase.json, written by fetchers/jambase.py just before this runs): tracked artists' LA County dates,
Despacio anywhere, and the next two weeks at the owner's venues. A hand-entered show wins over a JamBase
show on the same date at the same venue. Club nights from 19hz.info (data/nineteen_hz.json, written by
fetchers/nineteen_hz.py) are added: a tracked artist's when no other source already has that artist that day,
and a night at one of the owner's venues when no other source lists the same bill there that night. The
Adventurers' Club's Thursday programs (data/adventurers_club.json, written by fetchers/adventurers_club.py) are
added as talks inside the window, and so are Skylight Books' in-store author events (data/skylight_books.json,
written by fetchers/skylight_books.py).

  - Weekly nights ("jazz every Thursday") are entered once and expanded into the window.
  - Shows by artists in config/live-artists.json (name or 'also' names billed as their own act in the title
    or performers: common.billed_artists) go under My Picks, kept however far ahead (the page shows the next `picks_window_days`); the rest only in the next
    `ahead_days` (30), of which the page lists `window_days` (7) until a date is chosen in its date menu.

Run daily. Writes data/live_music.json.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from common import DATA_DIR, SHOW_KINDS, ahead_days, billed_artists, classify_show, eastside_hood, eastside_names, load_config, run, show_kind_override, show_kind_rules, venue_jambase_ids

LA = ZoneInfo("America/Los_Angeles")
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
HORIZON_DAYS = 400  # how far ahead one-off shows for tracked artists are kept
JAMBASE_FRESH_HOURS = 36  # the concert cross-check runs only on JamBase data this recent


def words(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    return " " + " ".join("".join(ch if ch.isalnum() else " " for ch in s).split()) + " "


def load_venues() -> tuple[list[dict], int, int]:
    cfg = load_config("music-venues.json")
    venues = cfg.get("venues") if isinstance(cfg, dict) else None
    if not isinstance(venues, list) or not venues:
        raise SystemExit("config/music-venues.json needs a non-empty 'venues' list")
    for i, v in enumerate(venues, 1):
        if not v.get("name"):
            raise SystemExit(f"config/music-venues.json: venue {i} needs a 'name'")
        if not str(v.get("calendar_url", "")).startswith("https://"):
            raise SystemExit(f"config/music-venues.json: {v['name']} needs a 'calendar_url' starting with https://")
        venue_jambase_ids(v)  # stops on a malformed 'jambase_id', here and in the pull-request check
        if "default_kind" in v and v["default_kind"] not in SHOW_KINDS:
            raise SystemExit(f"config/music-venues.json: {v['name']}: 'default_kind' must be one of {', '.join(sorted(SHOW_KINDS))}")
    window = int(cfg.get("window_days", 14))
    return venues, window, ahead_days(cfg, window, "music-venues.json")


def check_artists(artists: list) -> None:
    """An artist entered twice is a mistake in the list (it happened on December 8, 2026): say which, and stop."""
    seen = {}
    for a in artists:
        key = words(a["name"])
        if key in seen:
            raise SystemExit(f"config/live-artists.json: {a['name']!r} is on the list twice; keep one entry")
        seen[key] = True


def picks_window(cfg: dict) -> int:
    """How many days ahead My Picks looks: 'picks_window_days' in config/live-artists.json (180, about six months,
    the owner's choice: a show further out appears once it comes inside it). The data keeps every show however far
    ahead; the page applies the window, so a show enters it on the right day."""
    days = cfg.get("picks_window_days", 180)
    if not isinstance(days, int) or isinstance(days, bool) or not 7 <= days <= 400:
        raise SystemExit("config/live-artists.json: 'picks_window_days' should be a whole number of days from 7 to 400 (180 is about six months)")
    return days


def tracked_names() -> dict[str, str]:
    """Every name to look for (each artist's name and its 'also' names) → the artist's name to show."""
    cfg = load_config("live-artists.json")
    check_artists(cfg.get("artists", []))
    names = {}
    for a in cfg.get("artists", []):
        for n in [a["name"], *a.get("also", [])]:
            names[n] = a["name"]
    return names


def artist_kinds() -> dict[str, str]:
    """Artists with a 'kind' (Game Changer Wrestling and Lucha VaVOOM are "wrestling") → that kind, so their shows
    get the same label on the page whichever source found them."""
    return {a["name"]: a["kind"] for a in load_config("live-artists.json").get("artists", []) if a.get("kind")}


def kind_for(hits: list[str], kinds: dict[str, str]) -> str | None:
    return next((kinds[h] for h in hits if h in kinds), None)


def load_shows() -> list[dict]:
    cfg = load_config("music-shows.json")
    shows = cfg.get("shows") if isinstance(cfg, dict) else None
    if not isinstance(shows, list):
        raise SystemExit("config/music-shows.json needs a 'shows' list (it can be empty)")
    for i, s in enumerate(shows, 1):
        label = s.get("title") or f"entry {i}"
        for k in ("title", "venue", "time"):
            if not s.get(k):
                raise SystemExit(f"config/music-shows.json: {label} is missing '{k}'")
        if not HHMM.match(s["time"]) or (s.get("doors") and not HHMM.match(s["doors"])):
            raise SystemExit(f"config/music-shows.json: {label} times must look like 20:00")
        if bool(s.get("weekly")) == bool(s.get("date")):
            raise SystemExit(f"config/music-shows.json: {label} needs either 'weekly' (a day name) or 'date', not both")
        if s.get("weekly") and s["weekly"].lower() not in DAYS:
            raise SystemExit(f"config/music-shows.json: {label} 'weekly' should be a day name like Thursday")
        if s.get("link") and not str(s["link"]).startswith("https://"):
            raise SystemExit(f"config/music-shows.json: {label} link must start with https://")
        if "neighborhood" in s and (not isinstance(s["neighborhood"], str) or not s["neighborhood"].strip()):
            raise SystemExit(f"config/music-shows.json: {label} 'neighborhood' should be a name like Downtown LA (or leave it out)")
        for k in ("date", "starts", "ends", *s.get("skip", [])):
            v = s.get(k) if k in ("date", "starts", "ends") else k
            if v:
                try:
                    date.fromisoformat(v)
                except ValueError:
                    raise SystemExit(f"config/music-shows.json: {label} has a date that isn't YYYY-MM-DD: {v}")
    return shows


def dates_for(show: dict, first: date, last: date) -> list[date]:
    if show.get("date"):
        d = date.fromisoformat(show["date"])
        return [d] if first <= d <= last else []
    target = DAYS.index(show["weekly"].lower())
    starts = date.fromisoformat(show["starts"]) if show.get("starts") else first
    ends = date.fromisoformat(show["ends"]) if show.get("ends") else last
    skip = {date.fromisoformat(x) for x in show.get("skip", [])}
    d = first + timedelta(days=(target - first.weekday()) % 7)
    out = []
    while d <= last:
        if starts <= d <= ends and d not in skip:
            out.append(d)
        d += timedelta(days=7)
    return out


def at(day: date, hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(day, time(h, m), tzinfo=LA).isoformat()


def load_jambase() -> tuple[list[dict], dict]:
    try:
        f = json.loads((DATA_DIR / "jambase.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return [], {}
    return (f.get("data") or {}).get("events", []), f


def load_19hz() -> tuple[list[dict], dict]:
    try:
        f = json.loads((DATA_DIR / "nineteen_hz.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return [], {}
    return (f.get("data") or {}).get("shows", []), f


def load_club(name: str = "adventurers_club") -> list[dict]:
    """The Adventurers' Club's coming nights (adventurers_club.py), or none when that file isn't there yet.
    Skylight Books' talks (skylight_books.py, "skylight_books") are kept in the same shape."""
    try:
        f = json.loads((DATA_DIR / f"{name}.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return (f.get("data") or {}).get("shows", [])


def club_rows(nights: list[dict], first: str, last: str, manual_nights: set, rules, hood_names: dict,
              source: str = "adventurers club", artists: list[dict] = ()) -> list[dict]:
    """The Adventurers' Club's nights from 'first' to 'last' (dates) as rows for the merged list (issue #12).
    Each is a talk unless config/show-kinds.json says otherwise, and carries its own neighborhood, because the
    club isn't a venue in config/music-venues.json. A hand-entered show there that night wins. Skylight Books'
    talks (issue #56) become rows the same way, with their own 'source' and, when the RSVP is free, a cover.
    A talk billing one of the tracked `artists` (an author on the owner's list) goes to My Picks, so it is kept as
    far ahead as its source lists it."""
    rows = []
    for s in nights:
        day = s["start"][:10]
        hits, _ = billed_artists(s["title"], [], list(artists))
        if day < first or (day > last and not hits) or (day, venue_key(s["venue"])) in manual_nights:
            continue
        rows.append({
            "title": s["title"],
            "venue": s["venue"],
            "start": s["start"],
            "doors": None,
            "cover": s.get("cover"),
            "performers": [],
            "link": s.get("link"),
            "recurring": False,
            "tracked": hits,
            "kind": classify_show(rules, s["title"], s["venue"], "talk"),
            "tag": None,
            "source": source,
            **({"hood": eastside_hood(s["neighborhood"], hood_names)} if s.get("neighborhood") else {}),
        })
    return rows


def venue_key(s: str) -> str:
    """A venue's name for comparing across sources: no case, punctuation or leading "The"."""
    w = words(s).strip()
    return w[4:] if w.startswith("the ") else w


def jambase_usage(f: dict) -> dict | None:
    """Calls used this JamBase billing period (as of the last run) against this dashboard's stop, for the page."""
    q = (f.get("data") or {}).get("quota") or {}
    if not isinstance(q.get("used_before_run"), int):
        return None
    return {"used": q["used_before_run"] + int(q.get("calls_this_run") or 0), "stop_at": q.get("stop_at"),
            "period_end": q.get("period_end"), "plan": q.get("plan")}


def jambase_concerts(jb_events: list[dict], jb_file: dict, today: date, soon: date) -> tuple[dict, set[str]]:
    """For the concert cross-check (December 1, 2026): JamBase's concert names at each venue it covers, by night,
    and the venues it covers. JamBase's venue search asks for concerts only, so a show on a venue's own calendar
    that JamBase doesn't list that night, by any name, may not be a concert (Popular Kids Club, a comedy show
    at Permanent Records Roadhouse, was shown as music). Empty when JamBase's data is stale."""
    fetched = (jb_file or {}).get("fetched_at")
    if not fetched or (datetime.now(LA) - datetime.fromisoformat(fetched)).total_seconds() > JAMBASE_FRESH_HOURS * 3600:
        return {}, set()
    try:
        ids = json.loads((DATA_DIR / "jambase_ids.json").read_text()).get("venues") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}, set()
    covered = {name for name, v in ids.items() if (v or {}).get("jambase")}
    names: dict[tuple[str, str], set[str]] = {}
    for e in jb_events:
        if e.get("venue") in covered and today.isoformat() <= e["start"][:10] <= soon.isoformat():
            key = (e["start"][:10], e["venue"])
            names.setdefault(key, set()).update(words(n) for n in [e.get("title", ""), *e.get("performers", [])] if n.strip())
    return names, covered


def page_row_kind(kind: str, by_default: bool, on_jambase: bool, default_kind: str | None, checkable: bool) -> tuple[str, bool]:
    """The kind of a row read from a venue's own calendar, and whether it is `unconfirmed` (shown under Misc.).

    `by_default` is true when the row came out as music only because nothing said otherwise; `on_jambase` when
    JamBase lists a concert there that night under a shared name. A row that is music by default and not on
    JamBase takes the venue's `default_kind` when it has one (Largo at the Coronet: comedy, so its listing's
    shows are comedy unless JamBase has the concert), whether or not JamBase could be checked. At any other
    venue it stays music but is marked unconfirmed, and only when JamBase could be checked (`checkable`)."""
    if not by_default or on_jambase:
        return kind, False
    if default_kind:
        return default_kind, False
    return kind, checkable


def billed_alike(ours: list[str], theirs: set[str]) -> bool:
    """True when a name on one bill appears, as whole words, in a name on the other ("Bed Bug Guru")."""
    for a in (words(n) for n in ours if n.strip()):
        for b in theirs:
            short, long_ = (a, b) if len(a) <= len(b) else (b, a)
            if len(short.strip()) >= 4 and short in long_:
                return True
    return False


def fetch() -> dict:
    venues, window, ahead = load_venues()
    shows = load_shows()
    names = tracked_names()
    artists_cfg = load_config("live-artists.json")
    artists = artists_cfg.get("artists", [])
    picks_days = picks_window(artists_cfg)
    near_misses: set[str] = set()
    kinds = artist_kinds()
    rules = show_kind_rules()
    today = datetime.now(LA).date()
    # The page lists `window` days (a week) until a date is chosen in its date menu, which reaches `ahead` days
    # (the owner, December 29, 2026). Shows at the owner's venues are kept to `soon`; talks only for the week,
    # because Before/After Dinner, the one place they show, is seven nights.
    week = today + timedelta(days=window)
    soon = today + timedelta(days=ahead)
    horizon = today + timedelta(days=HORIZON_DAYS)
    known = {v["name"] for v in venues}
    tags = {v["name"]: v["tag"] for v in venues if v.get("tag")}  # a venue's label on its rows ("Museum")
    default_kinds = {v["name"]: v["default_kind"] for v in venues if v.get("default_kind")}

    out = []
    hood_names = eastside_names()
    for s in shows:
        # A tracked artist counts only as its own billed act, and tribute acts ("Peenus (Ween tribute)") aren't
        # the artist (common.billed_artists).
        hits, near = billed_artists(s["title"], s.get("performers", []), artists)
        near_misses.update(f"{a}: {s['title'][:80]} @ {s['venue']} ({s.get('date') or 'weekly'})" for a in near)
        last = horizon if (hits and s.get("date")) else soon  # weekly nights only ever fill the days the job keeps
        if s["venue"] not in known:
            print(f"[live_music] {s['title']}: venue '{s['venue']}' isn't in config/music-venues.json; shown anyway", file=sys.stderr)
        for d in dates_for(s, today, last):
            out.append({
                "title": s["title"],
                "venue": s["venue"],
                "start": at(d, s["time"]),
                "doors": at(d, s["doors"]) if s.get("doors") else None,
                "cover": s.get("cover"),
                "performers": s.get("performers", []),
                "link": s.get("link"),
                "recurring": bool(s.get("weekly")),
                "tracked": hits,
                "kind": classify_show(rules, s["title"], s["venue"], s.get("kind") or kind_for(hits, kinds)),
                "tag": tags.get(s["venue"]),
                "source": "manual",
                # A show's own neighborhood, for the page's neighborhood filter: only needed at a venue that isn't
                # in config/music-venues.json, since a listed venue's neighborhood is used otherwise.
                **({"hood": eastside_hood(s["neighborhood"], hood_names)} if s.get("neighborhood") else {}),
            })

    # Venue pages (venue_pages.py): shows read from a venue's own calendar, which lists more than JamBase
    # (trivia, comedy, free nights). For those venues the page is used instead of JamBase.
    try:
        vp = json.loads((DATA_DIR / "venue_pages.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        vp = {}
    page_venues = set((vp.get("venues") or {}).keys())
    # A reader that sees only the start of a venue's calendar (Largo's listing: its first page) says how far it
    # read; JamBase still supplies that venue's shows after that day.
    page_through = {name: v["through"] for name, v in (vp.get("venues") or {}).items() if (v or {}).get("through")}
    manual_keys = {(x["start"][:10], words(x["venue"])) for x in out}
    jb_events, jb_file = load_jambase()
    jb_names, jb_covered = jambase_concerts(jb_events, jb_file, today, soon)
    unconfirmed = []
    for s in vp.get("shows", []):
        day = s["start"][:10]
        hits, near = billed_artists(s["title"], s.get("performers", []), artists)
        if day >= today.isoformat():
            near_misses.update(f"{a}: {s['title'][:80]} @ {s['venue']} ({day})" for a in near)
        if day < today.isoformat() or (day > soon.isoformat() and not hits):
            continue
        if (day, words(s["venue"])) in manual_keys:
            continue
        kind = classify_show(rules, s["title"], s["venue"], s.get("kind") or kind_for(hits, kinds))
        row = {"title": s["title"], "venue": s["venue"], "start": s["start"], "doors": None, "cover": s.get("cover"),
               "performers": s.get("performers", []), "link": s.get("link"), "recurring": False, "tracked": hits,
               "kind": kind, "tag": tags.get(s["venue"]), "source": "venue page"}
        # Cross-check: a row that comes out as music only by default (nothing said so: no hand correction, no
        # DICE event type), at a venue JamBase covers, that JamBase doesn't list as a concert that night under
        # any of its names, isn't shown as music (it sits under Misc.). At a venue with a 'default_kind' it
        # takes that kind instead (page_row_kind).
        by_default = (kind == "music" and not show_kind_override(rules, s["title"], s["venue"]) and not hits
                      and s.get("dice_kind") != "music")
        on_jambase = billed_alike([s["title"], *s.get("performers", [])], jb_names.get((day, s["venue"]), set()))
        row["kind"], unsure = page_row_kind(kind, by_default, on_jambase, default_kinds.get(s["venue"]),
                                            # Only inside the week: past it JamBase's venue listings are a week old.
                                            s["venue"] in jb_covered and day <= week.isoformat())
        if unsure:
            row["unconfirmed"] = True
            unconfirmed.append(f"{s['title']} ({s['venue']}, {day})")
        out.append(row)
    if unconfirmed:
        print("[live_music] not confirmed as music (not a JamBase concert; add a kind to config/show-kinds.json): "
              + "; ".join(unconfirmed), file=sys.stderr)
    manual_keys = {(x["start"][:10], words(x["venue"])) for x in out if x.get("source") == "manual"}

    # JamBase: tracked artists however far ahead; other shows at the owner's venues only inside the window.
    current = set(names.values())  # the artists on the list now
    jb_count = 0
    for e in jb_events:
        day = e["start"][:10]
        # jambase.py has already decided whose show this is (by JamBase's artist IDs and by billed names); the
        # names are checked here too, so an artist added to the list since its last run is found at once, and
        # one taken off the list drops out at once (its show stays only as a night at one of the owner's venues).
        tracked = sorted({t for t in e.get("tracked") or [] if t in current}
                         | set(billed_artists(e.get("title", ""), e.get("performers", []), artists)[0]))
        if day < today.isoformat() or not (tracked or (e.get("at_followed_venue") and day <= soon.isoformat())):
            continue
        if (day, words(e.get("venue") or "")) in manual_keys or (
                e.get("venue") in page_venues and day <= page_through.get(e["venue"], "9999")):
            continue  # a hand-entered show wins that night; a venue read from its own page doesn't need JamBase
        venue = e.get("venue") or "Venue TBA"
        if e.get("anywhere"):
            venue = ", ".join(x for x in (venue, e.get("city"), e.get("country")) if x)
        elif venue not in known and e.get("city"):
            venue = f"{venue}, {e['city']}"
        performers = [p for p in e.get("performers", []) if words(p) != words(e["title"])]
        out.append({
            "title": e["title"],
            "venue": venue,
            "start": e["start"],
            "doors": e.get("doors"),
            "cover": None,
            "tz": e.get("tz") if e.get("anywhere") else None,
            "performers": performers[:6] + ([f"+{len(performers) - 6} more"] if len(performers) > 6 else []),
            "link": e.get("ticket_link") or e.get("link"),  # straight to the ticket seller when JamBase has one
            "seller": e.get("seller"),
            "recurring": False,
            "tracked": tracked,
            "kind": classify_show(rules, e["title"], venue, kind_for(tracked, kinds)),
            "tag": tags.get(e.get("venue")),
            "status": e.get("status") if e.get("status") not in (None, "scheduled") else None,
            "source": "jambase",
        })
        jb_count += 1

    # 19hz.info (nineteen_hz.py): club nights, for the DJ sets the sources above miss. That job keeps shows
    # billing a tracked artist and, since December 3, 2026, nights at the owner's venues.
    #   - A tracked artist's show is skipped when one of its artists already has a row that day from another
    #     source (JamBase's rows carry structured ticket links).
    #   - A night at one of the owner's venues (no tracked artist) is shown only inside the window, and skipped
    #     when a row already there that night shares a billed name with it ("Hostile: Space Wizard, Hydraulix"
    #     is JamBase's "Space Wizard"), or when the venue's shows come from its own calendar page. A different
    #     bill the same night is kept: it may be a late club night after a concert.
    #   - Either kind is skipped when a hand-entered show is at that venue that night.
    #   - Nights from the listing's Recurring table (issue #51) arrive already dated, inside the window, and
    #     go through the same checks.
    hz_shows, hz_file = load_19hz()
    config_name = {venue_key(v["name"]): v["name"] for v in venues}
    taken = {(x["start"][:10], t) for x in out for t in x.get("tracked") or []}
    manual_nights = {(x["start"][:10], venue_key(x["venue"])) for x in out if x["source"] == "manual"}
    billed_there: dict[tuple[str, str], set[str]] = {}
    for x in out:
        billed_there.setdefault((x["start"][:10], venue_key(x["venue"])), set()).update(
            words(n) for n in [x["title"], *x.get("performers", [])] if n.strip())
    hz_count = 0
    for s in hz_shows:
        day = s["start"][:10]
        tracked = [t for t in s.get("tracked", []) if t in current]  # an artist since removed from the list drops out
        night = (day, venue_key(s["venue"]))
        known_name = config_name.get(night[1])
        if day < today.isoformat() or night in manual_nights:
            continue
        if tracked:
            if day > horizon.isoformat() or any((day, t) in taken for t in tracked):
                continue
        elif (not known_name or day > soon.isoformat() or known_name in page_venues
              or billed_alike([s["title"]], billed_there.get(night, set()))):
            continue
        city = (s.get("city") or "") if s.get("anywhere") else re.split(r"[/,]", s.get("city") or "")[0].strip()
        venue = known_name or ", ".join(x for x in (s["venue"], city) if x)
        out.append({
            "title": s["title"],
            "venue": venue,
            "start": s["start"],
            "doors": None,
            "cover": s.get("cover"),
            "performers": [],  # 19hz gives the lineup in the title
            "link": s.get("link"),
            # From the listing's Recurring table (issue #51): a weekly night is marked as a hand-entered weekly
            # night is; a monthly one carries no mark, because the page's only label for this says "weekly".
            "recurring": s.get("recurring") == "weekly",
            "tracked": tracked,
            "kind": classify_show(rules, s["title"], venue, kind_for(tracked, kinds)),
            "tag": tags.get(known_name),
            "source": "19hz",
        })
        taken.update((day, t) for t in tracked)
        billed_there.setdefault(night, set()).add(words(s["title"]))
        hz_count += 1

    # The Adventurers' Club's Thursday programs (adventurers_club.py, issue #12): talks, shown inside the window.
    club = club_rows(load_club(), today.isoformat(), week.isoformat(), manual_nights, rules, hood_names,
                     artists=artists)
    out += club
    # Skylight Books' in-store author events (skylight_books.py, issue #56): talks too, and in the same shape.
    out += club_rows(load_club("skylight_books"), today.isoformat(), week.isoformat(), manual_nights, rules, hood_names,
                     source="skylight books", artists=artists)

    if near_misses:
        print("[live_music] a tracked name appears but not as its own billed act (not counted; add an 'also' name to "
              "config/live-artists.json if it is the artist): " + "; ".join(sorted(near_misses)), file=sys.stderr)
    out.sort(key=lambda x: datetime.fromisoformat(x["start"]))
    hoods = eastside_names()
    return {
        "window_days": window,
        "ahead_days": ahead,
        "picks_window_days": picks_days,
        "nineteen_hz": {"shows": hz_count, "fetched_at": hz_file.get("fetched_at"), "error": hz_file.get("error")} if hz_file else None,
        "jambase": {"shows": jb_count, "fetched_at": jb_file.get("fetched_at"), "error": jb_file.get("error"),
                    "usage": jambase_usage(jb_file)} if jb_file else None,
        "shows": out,
        "unconfirmed": unconfirmed,
        # Shows where a tracked name is only part of a longer name ("Pink Fuzz" for Fuzz): not counted as the
        # artist's. Listed so a real show billed in an unusual way can be given an 'also' name.
        "near_misses": sorted(near_misses),
        # 'hood' is the venue's Eastside neighborhood under the name the page's filter buttons use, or None.
        "venues": [{"name": v["name"], "neighborhood": v.get("neighborhood"), "hood": eastside_hood(v.get("neighborhood"), hoods),
                    "calendar_url": v["calendar_url"], "pop_in": bool(v.get("pop_in")), "tag": v.get("tag")} for v in venues],
    }


if __name__ == "__main__":
    sys.exit(run("live_music", fetch))
