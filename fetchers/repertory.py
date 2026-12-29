"""Repertory film (issue #15): the next month of screenings at seven LA cinemas ('ahead_days' in the config
file; the page lists a week until a date is chosen in its date menu).

The owner approved reading each cinema's schedule on November 30, 2026, after a check of each site:
  - New Beverly Cinema     thenewbev.com/schedule/ (plain HTML)       robots allows all; no terms found
  - Vidiots                its ticketing system's public listings feed  robots allows all but /purchase/; terms say
                           (wp-json/nj/v1/showtime/listings)            nothing on automated access
  - American Cinematheque  the feed its own calendar page loads         robots allows all, but its terms forbid using
                           (wp-json/wp/v2/algolia_get_events)           the site to "spider, crawl or scrape"; the
                                                                        owner chose to read it anyway
  - Academy Museum         its calendar page, then each screening's     robots allows all, but its terms call "any robot,
                           page for showtimes (schema.org data)         spider or other automated device or process"
                                                                        unauthorized; the owner chose to read it anyway
  - Brain Dead Studios     the same ticketing system's listings feed,   no robots.txt and no terms of its own; the Brain
                           then its "coming soon" page for each film's   Dead shop's terms bar copying the site in general
                           format and the events the feed leaves out     words and say nothing on automated access.
                                                                        Approved by the owner on December 27, 2026
  - Vista Theater          its ticketing system's show times page       robots allows it (only the purchase pages are
                           (Veezi; schema.org data and sold-out marks)  off limits, and they aren't read); no terms found.
                                                                        Asked for by the owner on December 29, 2026
  - Alex Theatre           its cinema site's sitemap, then each film's  robots allows them (its /checkout and /graphql are
                           page for showtimes (schema.org data)         off limits and aren't read); the theater's terms
                                                                        say nothing on automated access. Asked for by the
                                                                        owner on December 29, 2026
Requests a day: New Beverly 1, Vidiots 1, Cinematheque 2, Academy Museum 1 plus one per screening in the next
week and one, once, for each screening first listed further out (about 10; up to 25 on a first run), Brain Dead
Studios 2, Vista 1, Alex 1 plus one per film on its site (2 when built).

Each screening is marked where it applies: a film print (35mm, 70mm, 16mm, nitrate), a guest (Q&A, introduction,
"with" a filmmaker or actor) and the owner's directors (config/film-directors.json, matched on film titles, with a
year check for titles other films share). Each cinema is read separately: one whose schedule fails or stops parsing
keeps its last good screenings and its error is recorded. Only title, time, theater, notes and the link are kept.

Run daily. Writes data/repertory.json.
"""

from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from common import DATA_DIR, USER_AGENT, ahead_days, eastside_hood, eastside_names, get_json, load_config, now_iso, run

LA = ZoneInfo("America/Los_Angeles")
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
PRINT = re.compile(r"(?i)\b(16mm|35mm|70mm|nitrate)\b")
GUEST = re.compile(r"(?i)\bQ\s*&\s*A\b|\bin person\b|\bin conversation\b|\bintroduc(?:tion|ed)\b|\bconversation w(?:ith\b|/)|\bguests?\b")
MAX_DETAIL_PAGES = 25  # Academy Museum: the most screening pages one run asks for (see academy_to_read)
MAX_FILM_PAGES = 10  # Alex Theatre: one page per film on its site


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def words(s: str) -> str:
    """Lowercase letters and digits only, space-separated and padded, for whole-phrase matching."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower().replace("&", " and ").replace("se7en", "seven")
    return " " + " ".join(re.findall(r"[a-z0-9]+", s)) + " "


def clock(s: str) -> tuple[int, int] | None:
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m", s or "", re.I)
    if not m:
        return None
    h, mi = int(m.group(1)) % 12, int(m.group(2) or 0)
    return (h + 12 if m.group(3).lower() == "p" else h), mi


SMALL = {"a", "an", "and", "the", "of", "in", "on", "at", "to", "for", "by", "or", "y", "la", "de", "del", "el", "vs"}


def title_case(t: str) -> str:
    """The Cinematheque lists titles in capitals ("4 MONTHS, 3 WEEKS AND 2 DAYS"); make them readable. Mixed-case
    titles are left alone, and so are initials and Roman numerals ("R.M.N.", "II")."""
    if t != t.upper() or not re.search(r"[A-Z]{3}", t):
        return t
    out = []
    for i, w in enumerate(t.split(" ")):
        core = re.sub(r"[^A-Za-z]", "", w)
        if "." in w or re.fullmatch(r"[IVX]+", core or "-"):
            out.append(w)
        elif i and core.lower() in SMALL and not out[-1].endswith(":"):
            out.append(w.lower())
        else:
            lw = w.lower()
            j = next((k for k, ch in enumerate(lw) if ch.isalpha()), None)
            out.append(lw if j is None else lw[:j] + lw[j].upper() + lw[j + 1:])
    return " ".join(out)


def marks(text: str) -> dict:
    prints = sorted({p.lower() if p.lower() != "nitrate" else "nitrate" for p in PRINT.findall(text)})
    return {"print": ", ".join(prints) or None, "guest": bool(GUEST.search(text))}


# ---------- Directors ----------

def load_directors() -> list[dict]:
    cfg = load_config("film-directors.json")
    out = []
    for d in cfg.get("directors", []):
        names = [d["name"], *d.get("also", [])]
        films = []
        for f in d.get("films", []):
            for t in [f["title"], *f.get("also", [])]:
                films.append({"key": words(t), "year": f.get("year") if f.get("needs_year") else None})
        out.append({"name": d["name"], "names": [words(n) for n in names], "films": films})
    return out


def directors_for(text: str, year: int | None, decade: str | None, directors: list[dict]) -> list[str]:
    """Tracked directors whose film (or name) this screening names. A title other films share counts only when
    the cinema gives a matching year (Vidiots) or decade (Cinematheque)."""
    hay = words(text)
    hits = []
    for d in directors:
        if any(n in hay for n in d["names"]):
            hits.append(d["name"])
            continue
        for f in d["films"]:
            if f["key"] not in hay:
                continue
            if f["year"] is None or (year and abs(year - f["year"]) <= 1) or (decade and decade == f"{f['year'] // 10 * 10}s"):
                hits.append(d["name"])
                break
    return hits


# ---------- Cinemas ----------

def new_beverly(cfg: dict, start: date, end: date) -> list[dict]:
    s = get("https://thenewbev.com/schedule/")
    out = []
    for art in re.findall(r'<article class="event-card">(.*?)</article>', s, re.S):
        link = re.search(r'<a href="(https://thenewbev\.com/[^"]+)"', art)
        mon = re.search(r'event-card__month">\s*([A-Za-z]+)', art)
        day = re.search(r'event-card__numb">\s*(\d{1,2})', art)
        tm = re.search(r'event-card__time">([^<]+)<', art)
        title = re.search(r'event-card__title">(.*?)</h4>', art, re.S)
        status = clean((re.search(r'event-card__link">(.*?)</span>', art, re.S) or [None, ""])[1])
        if not (mon and day and title) or mon.group(1)[:3].lower() not in MONTHS:
            continue
        m = MONTHS[mon.group(1)[:3].lower()]
        d = date(start.year, m, int(day.group(1)))
        if d < start - timedelta(days=60):
            d = date(start.year + 1, m, int(day.group(1)))
        hm = clock(tm.group(1) if tm else "") or (19, 30)
        name = clean(title.group(1))
        out.append({"title": name, "venue": "New Beverly", "start": datetime(d.year, d.month, d.day, *hm, tzinfo=LA).isoformat(),
                    "link": link.group(1) if link else cfg["link"], "note": None,
                    "sold_out": bool(re.search(r"(?i)sold out", status)), "year": None, "decade": None, "text": name})
    return out


def listings(d: dict, venue: str, fallback: str) -> list[dict]:
    """Screenings from the listings feed that Vidiots' and Brain Dead Studios' ticketing system publishes."""
    movies = {m["movie_id"]: m for m in d.get("movies", [])}
    out = []
    for st in d.get("showtimes", []):
        m = movies.get(st.get("movie_id")) or {}
        try:
            t = datetime.strptime(st["datetime"], "%Y%m%d%H%M%S").replace(tzinfo=LA)
        except (KeyError, ValueError):
            continue
        name = clean(m.get("movie_name") or "")
        if not name:
            continue
        year = int(m["release_year"]) if str(m.get("release_year") or "").isdigit() else None
        out.append({"title": name, "venue": venue, "start": t.isoformat(), "link": html.unescape(st.get("purchase_url") or "") or fallback,
                    "note": clean(st.get("qualifier") or "") or None, "sold_out": False, "year": year, "decade": None,
                    "text": f"{name} {st.get('qualifier') or ''}"})
    return out


def vidiots(cfg: dict, start: date, end: date) -> list[dict]:
    return listings(get_json("https://vidiotsfoundation.org/wp-json/nj/v1/showtime/listings", timeout=30), "Vidiots", cfg["link"])


def coming_soon(page: str) -> list[dict]:
    """Every showtime on Brain Dead Studios' "coming soon" page: title, start, ticket link, the film's format
    ("35mm", "DCP") and whether it is sold out. One block per film or event, each with its showtime buttons."""
    sold = set()
    for blob in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            nodes = json.loads(blob)
        except json.JSONDecodeError:
            continue
        for n in (nodes.get("@graph", [nodes]) if isinstance(nodes, dict) else []):
            offers = n.get("offers") if isinstance(n, dict) else None
            if offers and "SoldOut" in str(offers) and "InStock" not in str(offers):
                sold.add(html.unescape(str(n.get("url") or "")))
    out = []
    for block in re.split(r'<h2 class="show-title">', page)[1:]:
        title = re.search(r'<a class="title"[^>]*>(.*?)</a>', block, re.S)
        fmt = re.search(r'Format:\s*</span>\s*([^<]+)', block)
        if not title:
            continue
        for stamp, link, label in re.findall(r'<li data-date="(\d+)"\s*>\s*<a href="([^"]+)"[^>]*class="showtime"[^>]*>([^<]+)</a>', block):
            hm = clock(label)
            if not hm:
                continue
            day = datetime.fromtimestamp(int(stamp), LA).date()
            link = html.unescape(link)
            out.append({"title": clean(title.group(1)), "start": datetime(day.year, day.month, day.day, *hm, tzinfo=LA).isoformat(),
                        "link": link, "format": clean(fmt.group(1)) if fmt else None,
                        "sold_out": link in sold or bool(re.search(r"(?i)sold out", label))})
    return out


def with_page(rows: list[dict], shown: list[dict], venue: str, earlier: dict | None = None) -> list[dict]:
    """The feed's screenings, each with its format and sold-out mark from the page, plus the page's showtimes the
    feed leaves out (events the cinema sells elsewhere). A showtime is matched by its ticket link, or by its title
    and start when the two give the link differently. The page starts tomorrow, so today's screenings take the
    marks an earlier run kept for them ('earlier': ticket link to that screening's row)."""
    def key(x: dict) -> tuple:
        return words(x["title"]), x["start"]
    by_link, by_key = {p["link"]: p for p in shown}, {key(p): p for p in shown}
    out = []
    for r in rows:
        p = by_link.get(r["link"]) or by_key.get(key(r))
        if p is None:
            was = (earlier or {}).get(r["link"]) or {}
            p = {"format": was.get("print"), "sold_out": was.get("sold_out")}
        out.append({**r, "sold_out": bool(p.get("sold_out")), "text": f"{r['text']} {p.get('format') or ''}"})
    have, have_keys = {r["link"] for r in rows}, {key(r) for r in rows}
    for p in shown:
        if p["link"] not in have and key(p) not in have_keys:
            out.append({"title": p["title"], "venue": venue, "start": p["start"], "link": p["link"], "note": None,
                        "sold_out": p["sold_out"], "year": None, "decade": None, "text": f"{p['title']} {p['format'] or ''}"})
    return out


def brain_dead(cfg: dict, start: date, end: date) -> list[dict]:
    rows = listings(get_json("https://studios.wearebraindead.com/wp-json/nj/v1/showtime/listings", timeout=30),
                    "Brain Dead Studios", cfg["link"])
    try:
        shown = coming_soon(get("https://studios.wearebraindead.com/coming-soon/"))
        if not shown:
            raise ValueError("no showtimes found on the page; its layout may have changed")
    except Exception as e:  # noqa: BLE001
        # The feed alone still lists the films; only the format marks, sold-out marks and extra events are lost.
        print(f"[repertory] Brain Dead Studios: its coming-soon page couldn't be read ({type(e).__name__}: {e}); "
              "listing the feed's screenings without film formats", file=sys.stderr)
        shown = []
    try:
        kept = (json.loads((DATA_DIR / "repertory.json").read_text()).get("data") or {}).get("screenings") or []
    except (FileNotFoundError, json.JSONDecodeError):
        kept = []
    earlier = {s["link"]: s for s in kept if s.get("cinema") == "Brain Dead Studios" and s.get("link")}
    return with_page(rows, shown, "Brain Dead Studios", earlier)


def cinematheque(cfg: dict, start: date, end: date) -> list[dict]:
    tax = get_json("https://www.americancinematheque.com/wp-json/wp/v2/event/taxonomies", timeout=30)["taxonomies"]
    names = {k: {t["term_id"]: t["name"] for t in tax[k]["list"]} for k in ("event_location", "event_format", "event_type", "event_access_type", "event_decade")}
    t0 = int(datetime(start.year, start.month, start.day, tzinfo=LA).timestamp())
    t1 = int(datetime(end.year, end.month, end.day, 23, 59, tzinfo=LA).timestamp())
    d = get_json("https://www.americancinematheque.com/wp-json/wp/v2/algolia_get_events"
                 f"?environment=production_{start.year}&startDate={t0}&endDate={t1}", timeout=40)
    wanted = set(cfg.get("locations") or [])
    out = []
    for h in d.get("hits", []):
        locs = [names["event_location"].get(i) for i in h.get("event_location") or []]
        access = [names["event_access_type"].get(i) for i in h.get("event_access_type") or []]
        if wanted and not wanted.intersection(locs):
            continue
        if "Member Only" in access:
            continue
        try:
            day = datetime.strptime(h["event_start_date"], "%Y%m%d").date()
        except (KeyError, ValueError):
            continue
        hm = clock(h.get("event_start_time") or "") or (19, 30)
        formats = [names["event_format"].get(i) or "" for i in h.get("event_format") or []]
        types = [names["event_type"].get(i) or "" for i in h.get("event_type") or []]
        decades = [names["event_decade"].get(i) for i in h.get("event_decade") or []]
        excerpt = h.get("event_card_excerpt") or ""
        # The excerpt reads "Los Feliz 3 | Q&A with filmmaker ..." then the series; keep the part after the theater.
        first = clean(re.split(r"</p>", excerpt)[0])
        note = first.split("|", 1)[1].strip() if "|" in first else None
        venue = [x for x in locs if x in wanted][0] if wanted else (locs[0] if locs else "Cinematheque")
        venue = {"Los Feliz Theatre": "Los Feliz 3"}.get(venue, venue)
        title = title_case(clean(h.get("title") or ""))
        if note and re.search(r"(?i)pre-recorded", note):
            note = None  # a recorded introduction isn't a guest
        elif note and not GUEST.search(note):
            note = None  # keep only guest notes (Q&A, introduction); promos and series names are left out
        guest_type = [t for t in types if t in ("Q&A", "Introduction", "Panel")]
        out.append({"title": title, "venue": f"{venue} (Cinematheque)",
                    "start": datetime(day.year, day.month, day.day, *hm, tzinfo=LA).isoformat(),
                    "link": h.get("url") or cfg["link"], "note": (note or None) and note[:120],
                    "sold_out": False, "year": None, "decade": decades[0] if len(decades) == 1 else None,
                    "text": " ".join([title, " ".join(f for f in formats if PRINT.search(f)), " ".join(guest_type) if note else "", note or ""])})
    return out


ACADEMY_NIGHTLY_DAYS = 7  # a program this close is read every night, for its sold-out mark; one further out, once
academy_read: dict[str, str] = {}  # program → the day its page was read; set by academy_museum(), kept in the data


def academy_programs(calendar: str, start: date, end: date) -> dict[str, tuple[date, str]]:
    """The screening programs on the museum's calendar page from `start` to `end`: each one's first day and its
    title as the page sets it (film titles in italics)."""
    blob = "".join(json.loads('"' + c + '"') for c in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', calendar, re.S))
    programs = {}
    for seg in blob.split('"__typename":"ProgramEvent"')[1:]:
        slug = re.search(r'"slug":"([^"]+)"', seg)
        a = re.search(r'"activeStartDate":"(\d{4}-\d\d-\d\d)', seg)
        e = re.search(r'"activeEndDate":"(\d{4}-\d\d-\d\d)', seg)
        types = re.search(r'"programTypesCollection":\{"items":\[(.*?)\]\}', seg)
        title_html = re.search(r'"html":"(.*?)"\}', seg)
        if not (slug and a and types and '"Screenings"' in types.group(1)):
            continue
        first, last = date.fromisoformat(a.group(1)), date.fromisoformat(e.group(1)) if e else date.fromisoformat(a.group(1))
        if last < start or first > end:
            continue
        programs[slug.group(1)] = (max(first, start), title_html.group(1) if title_html else "")
    if not programs and '"__typename":"ProgramEvent"' not in blob:
        raise ValueError("no programs found on the calendar page; its layout may have changed")
    return programs


def academy_to_read(programs: dict[str, tuple[date, str]], read: dict[str, str], today: date, limit: int) -> list[str]:
    """Which programs' own pages to ask for tonight (the page reads were kept low when the job began keeping a
    month, the owner's choice, December 29, 2026): every program in the next ACADEMY_NIGHTLY_DAYS, as before, so
    its sold-out mark is current; a program further out only the first time it is seen, soonest first. At most
    `limit` pages; what doesn't fit waits for the next run."""
    near = today + timedelta(days=ACADEMY_NIGHTLY_DAYS)
    by_day = sorted(programs, key=lambda slug: (programs[slug][0], slug))
    nightly = [slug for slug in by_day if programs[slug][0] <= near]
    first_time = [slug for slug in by_day if programs[slug][0] > near and slug not in read]
    return (nightly + first_time)[:limit]


def academy_page_rows(page: str, url: str, title_html: str) -> list[dict]:
    """One program page's screenings, from its schema.org data: title, room, time, sold-out mark."""
    pblob = "".join(json.loads('"' + c + '"') for c in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', page, re.S)) + page
    i = pblob.find('{"@context":"https://schema.org"')
    if i < 0:
        return []
    try:
        ld, _ = json.JSONDecoder().raw_decode(pblob[i:])
    except json.JSONDecodeError:
        return []
    # A guest is named after "with" outside the film titles, which the calendar sets in italics.
    guest = bool(re.search(r"\bwith\s+(?!<i>|<em>)[A-Z]", title_html)) or "Live Orchestra" in title_html
    out = []
    for n in ld.get("@graph", [ld]):
        if n.get("@type") not in ("ScreeningEvent", "Event") or not n.get("startDate"):
            continue
        t = datetime.fromisoformat(n["startDate"]).astimezone(LA)
        name = clean(n.get("name") or title_html)
        room = ((n.get("location") or {}).get("name") or "").strip()
        out.append({"title": name, "venue": "Academy Museum" + (f" · {room.replace(' Theater', '')}" if room else ""),
                    "start": t.isoformat(), "link": url, "note": None,
                    "sold_out": "SoldOut" in str(n.get("offers") or ""), "year": None, "decade": None,
                    "text": name + (" in person" if guest and "with" in name else "")})
    return out


def academy_museum(cfg: dict, start: date, end: date) -> list[dict]:
    global academy_read
    programs = academy_programs(get("https://www.academymuseum.org/calendar"), start, end)
    try:
        prev = json.loads((DATA_DIR / "repertory.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    read = {slug: day for slug, day in (prev.get("academy_pages") or {}).items() if slug in programs}
    page_of = lambda slug: f"https://www.academymuseum.org/programs/detail/{slug}"  # noqa: E731
    asking = academy_to_read(programs, read, start, MAX_DETAIL_PAGES)
    out = []
    for slug in asking:
        out += academy_page_rows(get(page_of(slug)), page_of(slug), programs[slug][1])
        read[slug] = start.isoformat()
    # A program read on an earlier night and not asked for tonight keeps the screenings that read found.
    reused = {page_of(slug) for slug in programs if slug in read and slug not in asking}
    kept = [{**s, "_kept": True} for s in prev.get("screenings") or []
            if s.get("cinema") == "Academy Museum" and s.get("link") in reused]
    waiting = [slug for slug in programs if slug not in read]
    print(f"[repertory] Academy Museum: {len(programs)} programs on the calendar, {len(asking)} pages read, "
          f"{len(reused)} kept from an earlier read" + (f", {len(waiting)} waiting for the next run" if waiting else ""), file=sys.stderr)
    academy_read = read
    return out + kept


def ld_blocks(page: str) -> list:
    """Every readable schema.org block on a page, as written (an object or a list)."""
    out = []
    for blob in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            out.append(json.loads(blob))
        except json.JSONDecodeError:
            continue
    return out


def show_times(page: str, venue: str, fallback: str) -> list[dict]:
    """Screenings from the Vista's show times page on its ticketing system (Veezi). The page's schema.org list gives
    each one's title, start and ticket link; its visible list adds the sold-out marks and a line naming the small
    Video Archives room and its format ("Video Archives 16mm Screening"), which goes in the venue as a room."""
    seen = {}
    for block in re.split(r'<div\s+class="film\b', page)[1:]:
        title = re.search(r'<h3 class="title">(.*?)</h3>', block, re.S)
        line = re.search(r'<span class="censor">[^<]*</span>([^<]*)</p>', block)
        if not title:
            continue
        for part in re.split(r'<h4 class="date">', block)[1:]:
            day = re.match(r"\s*[A-Za-z]+ (\d{1,2}), ([A-Za-z]{3})", part)
            for li in re.findall(r"<li>(.*?)</li>", part, re.S):
                hm = clock((re.search(r"<time>([^<]+)</time>", li) or [None, ""])[1])
                if day and hm and day.group(2).lower() in MONTHS:
                    seen[(words(clean(title.group(1))), MONTHS[day.group(2).lower()], int(day.group(1)), *hm)] = (
                        clean(line.group(1)) if line else "", bool(re.search(r"(?i)sold[ -]out", li)))
    out = []
    for e in (x for b in ld_blocks(page) if isinstance(b, list) for x in b):
        name = clean(e.get("name") or "")
        try:
            t = datetime.fromisoformat(e["startDate"]).astimezone(LA)
        except (KeyError, ValueError):
            continue
        if not name:
            continue
        line, sold = seen.get((words(name), t.month, t.day, t.hour, t.minute), ("", False))
        room = re.match(r"(?i)video archives\b(.*?)(?:screening)?$", line)
        # A film print has its own mark on the row; "VHS" and "DVD" are said as a note.
        tapes = [f for f in re.split(r"\s+and\s+|\s*,\s*", room.group(1).strip()) if f and not PRINT.search(f)] if room else []
        title = re.sub(r"(?i)\s*(?:\((?:16|35|70)mm\)|\b(?:16|35|70)mm)$", "", name) or name
        out.append({"title": title, "venue": venue + (" · Video Archives" if room else ""), "start": t.isoformat(),
                    "link": fallback if sold else (e.get("url") or fallback), "note": " and ".join(tapes) or None,
                    "sold_out": sold, "year": None, "decade": None, "text": f"{name} {line}"})
    return out


def vista(cfg: dict, start: date, end: date) -> list[dict]:
    return show_times(get(cfg["link"]), "Vista Theater", cfg["link"])


def film_page(page: str, venue: str, fallback: str) -> list[dict]:
    """Screenings from one film's page on the Alex Theatre's cinema site. A film announced with no showtimes yet
    gives none; a page without the site's own schema.org data isn't a film page, and is an error."""
    nodes = [n for b in ld_blocks(page) if isinstance(b, dict) for n in b.get("@graph", [b])]
    if not any(n.get("@type") == "MovieTheater" for n in nodes):
        raise ValueError("a film's page has no theater data; its layout may have changed")
    out = []
    for n in nodes:
        if n.get("@type") != "ScreeningEvent" or not n.get("startDate") or not n.get("name"):
            continue
        name = clean(n["name"])
        out.append({"title": name, "venue": venue, "start": datetime.fromisoformat(n["startDate"]).astimezone(LA).isoformat(),
                    "link": n.get("url") or fallback, "note": None, "sold_out": "SoldOut" in str(n.get("offers") or ""),
                    "year": None, "decade": None, "text": name})
    return out


def alex(cfg: dict, start: date, end: date) -> list[dict]:
    site = get("https://cinema.thealex.com/sitemap.xml")
    if "<urlset" not in site:
        raise ValueError("its sitemap couldn't be read as one; the site may have changed")
    films = re.findall(r"<loc>\s*(https://cinema\.thealex\.com/movie/[^<\s]+)", site)
    if len(films) > MAX_FILM_PAGES:
        print(f"[repertory] Alex Theatre: {len(films)} films on its site; reading the first {MAX_FILM_PAGES}", file=sys.stderr)
    return [row for url in films[:MAX_FILM_PAGES] for row in film_page(get(url), "Alex Theatre", html.unescape(url))]


# Mostly a stage: weeks with no film are normal there, so an empty schedule isn't an error and the health check
# doesn't watch its count. Its reader raises by itself when the site stops looking as expected.
MAY_BE_EMPTY = {"Alex Theatre"}

READERS = {"New Beverly Cinema": new_beverly, "American Cinematheque": cinematheque, "Vidiots": vidiots, "Academy Museum": academy_museum,
           "Brain Dead Studios": brain_dead, "Vista Theater": vista, "Alex Theatre": alex}


def fetch() -> dict:
    cfg = load_config("repertory.json")
    window = int(cfg.get("window_days") or 7)
    ahead = ahead_days(cfg, window, "repertory.json")  # the page lists `window` days; its date menu reaches `ahead`
    today = datetime.now(LA).date()
    end = today + timedelta(days=ahead)
    directors = load_directors()
    try:
        prev = json.loads((DATA_DIR / "repertory.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    screenings, cinemas = [], {}
    for c in cfg.get("cinemas", []):
        name = c["name"]
        reader = READERS.get(name)
        if not reader:
            raise SystemExit(f"config/repertory.json: no reader for {name}")
        try:
            found = reader(c, today, end)
            if not found and name not in MAY_BE_EMPTY:
                raise ValueError("no screenings found; the schedule's layout may have changed")
            kept = []
            for s in found:
                if not today.isoformat() <= s["start"][:10] <= end.isoformat():
                    continue
                if s.pop("_kept", False):
                    kept.append(s)  # read and marked on an earlier night (the Academy Museum's further-off programs)
                    continue
                m = marks(s.pop("text") if "text" in s else s["title"])
                text_for_directors = " ".join(x for x in (s["title"], s.get("note") or "") if x)
                kept.append({**{k: v for k, v in s.items() if k not in ("year", "decade")}, "cinema": name,
                             "print": m["print"], "guest": m["guest"],
                             "directors": directors_for(text_for_directors, s.get("year"), s.get("decade"), directors)})
            # 'on_page': every screening read (what the health check watches; see comedy_shows.py).
            cinemas[name] = {"ok": True, "last_ok": now_iso(), "screenings": len(kept), "on_page": len(found),
                             "error": None, "link": c["link"], **({"may_be_empty": True} if name in MAY_BE_EMPTY else {})}
            screenings += kept
            print(f"[repertory] {name}: {len(kept)} screenings in the next {ahead} days", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            kept = [s for s in prev.get("screenings", []) if s.get("cinema") == name and s["start"][:10] >= today.isoformat()]
            cinemas[name] = {"ok": False, "last_ok": (prev.get("cinemas", {}).get(name) or {}).get("last_ok"),
                             "screenings": len(kept), "error": f"{type(e).__name__}: {e}"[:200], "link": c["link"]}
            screenings += kept
            print(f"[repertory] {name}: {cinemas[name]['error']}; keeping {len(kept)} from the last good read", file=sys.stderr)
    if not any(v["ok"] for v in cinemas.values()) and not screenings:
        raise RuntimeError("no cinema's schedule could be read")
    screenings.sort(key=lambda s: s["start"])
    return add_hoods({"window_days": window, "ahead_days": ahead, "screenings": screenings, "cinemas": cinemas,
                      "academy_pages": academy_read or prev.get("academy_pages") or {}}, cfg, eastside_names())


def add_hoods(data: dict, cfg: dict, hoods: dict) -> dict:
    """Write each cinema's and each screening's Eastside neighborhood as 'hood' (or None), for the page's
    neighborhood filter (issue #27). A cinema has its 'neighborhood'; one with several theaters (the American
    Cinematheque: Santa Monica, Hollywood, Los Feliz) has none of its own and gives each screening the
    neighborhood of its theater, from 'theater_neighborhoods'."""
    by_name = {c["name"]: c for c in cfg.get("cinemas", [])}
    for name, cinema in data["cinemas"].items():
        cinema["hood"] = eastside_hood(by_name.get(name, {}).get("neighborhood"), hoods)
    for s in data["screenings"]:
        c = by_name.get(s.get("cinema"), {})
        theaters = c.get("theater_neighborhoods") or {}
        theater = next((t for t in theaters if str(s.get("venue", "")).startswith(t)), None)
        s["hood"] = eastside_hood(theaters[theater] if theater else c.get("neighborhood"), hoods)
    return data


if __name__ == "__main__":
    sys.exit(run("repertory", fetch))
