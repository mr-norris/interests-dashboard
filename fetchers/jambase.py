"""JamBase (section 5): tracked artists' LA County shows, Despacio anywhere, and the next two weeks at the owner's venues.

The owner's rule (November 29, 2026): JamBase must never cost money. The Developer plan bills calls past its
1,000 a month instead of blocking them, and has no cap the owner can set, so this job enforces its own and
fails closed:
  - Before anything else it asks GET /v3/quota (free) how many calls the account has used this billing period.
    If that fails or can't be read, it makes no calls and the last good data stays.
  - It stops for the period at `period_limit` (600) calls, and each run may make at most `run_limit` (80).
    Every request is counted before it's sent, retries included, even though JamBase doesn't charge for errors.
  - One retry at most, only for a short rate limit; any other error ends the run.
  - Requests go one at a time, about one a second (the Developer plan's steady rate).

Calls per run, once IDs are known: about ten (artist batches of 25, Despacio worldwide, title searches,
venue batches of 25, each one page of 100 unless there are more), and a few more on the weekly venue sweep.
The first runs also look up each artist's and venue's JamBase ID once (about 70 calls, spread over runs by
`reserve_for_searches`), and so does the first run after an artist or venue is added (one or two calls each);
results are cached in data/jambase_ids.json, and misses are re-checked after `recheck_missing_days`. The job
output and the data file say what each run's calls were for.

Artist IDs: the live-artists list is resolved to MusicBrainz IDs (same no-guessing rules as the album list),
then to JamBase IDs with JamBase's reverse lookup (/v3/artists/id/musicbrainz:<mbid>).

Display terms (https://data.jambase.com/api/docs/attribution): the page credits "Concert data by JamBase"
linked to jambase.com, and every JamBase show links to its JamBase event page, all with rel="nofollow".

Needs the JAMBASE_API_KEY secret. Without it the job does nothing and writes nothing. Run daily, before
live_music.py, which merges these shows into the Live music section. Writes data/jambase.json.
"""

from __future__ import annotations

import json
import os
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import musicbrainz
from common import DATA_DIR, USER_AGENT, ahead_days, billed_artists, load_config, now_iso, run, venue_jambase_ids

API = "https://api.data.jambase.com/v3/"
LA = ZoneInfo("America/Los_Angeles")
IDS_FILE = DATA_DIR / "jambase_ids.json"
BATCH = 25          # IDs per request (pipe-separated)
MAX_PAGES = 3       # per query, at 100 a page


class StopRun(Exception):
    """Out of budget or JamBase said stop. Ends the run; the last good data stays."""


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").casefold()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in s).split())


def venue_key(s: str) -> str:
    n = norm(s)
    return n[4:] if n.startswith("the ") else n


class Client:
    def __init__(self, key: str):
        self.key = key
        self.allowed = 0
        self.used = 0
        self._last = 0.0

    def _request(self, path: str, params: dict | None) -> dict:
        wait = 1.1 - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        url = API + path + ("?" + urllib.parse.urlencode(params, safe=":|") if params else "")
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self.key}", "User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)

    def quota(self) -> dict:
        """GET /v3/quota. JamBase doesn't count it. Any failure stops the run before a single counted call."""
        try:
            q = self._request("quota", None)
        except Exception as e:  # noqa: BLE001
            raise StopRun(f"couldn't read the JamBase quota, so no calls were made ({e})")
        used = q.get("usedCalls")
        if not isinstance(used, int) or used < 0:
            raise StopRun(f"the JamBase quota answer had no usable usedCalls ({json.dumps(q)[:200]}), so no calls were made")
        return q

    def get(self, path: str, params: dict | None = None, *, missing_ok: bool = False) -> dict | None:
        """One counted call. Returns None for a 404/400 when missing_ok (an ID JamBase doesn't have)."""
        for attempt in (1, 2):
            if self.used >= self.allowed:
                raise StopRun(f"stopped at this run's limit of {self.allowed} calls")
            self.used += 1
            try:
                return self._request(path, params)
            except urllib.error.HTTPError as e:
                try:
                    problem = json.load(e)
                except Exception:  # noqa: BLE001
                    problem = {}
                kind = str(problem.get("type") or problem.get("code") or "")
                if missing_ok and e.code in (400, 404):
                    return None
                short_wait = e.code == 429 and ("rate-limit" in kind or "admission" in kind)
                if short_wait and attempt == 1:
                    retry = min(int(e.headers.get("Retry-After") or 5), 60)
                    time.sleep(retry + 1)
                    continue
                raise StopRun(f"JamBase answered {e.code} {kind or e.reason} for {path}; stopping")
            except (urllib.error.URLError, TimeoutError) as e:
                raise StopRun(f"couldn't reach JamBase for {path} ({e}); stopping")
        raise StopRun("unreachable")


# ---------- IDs ----------

def load_ids() -> dict:
    try:
        d = json.loads(IDS_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        d = {}
    return {"_help": "Generated by fetchers/jambase.py. Do not edit; set 'hint', 'mbid' or 'jambase_id' in config/live-artists.json or 'jambase_id' in config/music-venues.json instead.",
            "artists": d.get("artists", {}), "venues": d.get("venues", {})}


def save_ids(ids: dict) -> None:
    IDS_FILE.write_text(json.dumps(ids, indent=1, ensure_ascii=False) + "\n")


def due(entry: dict | None, today: date, recheck: int) -> bool:
    if not entry:
        return True
    if entry.get("jambase"):
        return False
    try:
        return (today - date.fromisoformat(entry.get("checked", "2000-01-01"))).days >= recheck
    except ValueError:
        return True


def find_jambase_id(resp: dict | None) -> str | None:
    if not resp:
        return None
    for obj in (resp.get("artist"), resp.get("venue"), resp):
        if isinstance(obj, dict) and str(obj.get("identifier", "")).startswith("jambase:"):
            return obj["identifier"]
    return None


def artist_key(a: dict) -> str:
    return f"{a['name']}|{a.get('hint', '')}|{a.get('mbid', '')}"


def describe_artist(x: dict) -> str:
    genres = ", ".join(str(g) for g in (x.get("genre") or [])[:3]) if isinstance(x.get("genre"), list) else ""
    upcoming = x.get("x-numUpcomingEvents")
    bits = [b for b in (genres, f"{upcoming} upcoming" if upcoming is not None else "") if b]
    return f"{x.get('name')} ({'; '.join(bits) or 'no details'}) {x.get('identifier')}"


def resolve_artists(client: Client, artists: list[dict], ids: dict, today: date, cfg: dict, stop_at: int, notes: list[str]) -> None:
    for a in artists:
        if a.get("title_only"):
            continue  # a recurring night, not an artist: found by title search only
        key = artist_key(a)
        if a.get("jambase_id"):
            ids["artists"][key] = {"name": a["name"], "jambase": a["jambase_id"], "status": "set in config", "checked": today.isoformat()}
            continue
        entry = ids["artists"].get(key)
        if not due(entry, today, cfg["recheck_missing_days"]) or client.used >= stop_at:
            continue
        entry = {"name": a["name"], **{k: v for k, v in (entry or {}).items() if k in ("mbid", "mb_name")}}
        if not entry.get("mbid"):
            r = musicbrainz.artist_by_id(a["mbid"]) if a.get("mbid") else musicbrainz.resolve_artist(a["name"], a.get("hint"))
            if r["status"] == "resolved":
                entry.update({"mbid": r["mbid"], "mb_name": r["mb_name"]})
            else:
                entry["musicbrainz"] = r["status"]
        resp = client.get(f"artists/id/musicbrainz:{entry['mbid']}", missing_ok=True) if entry.get("mbid") else None
        jb = find_jambase_id(resp)
        if jb:
            entry.update({"jambase": jb, "jambase_name": (resp.get("artist") or resp).get("name"), "status": "resolved by MusicBrainz ID"})
        elif client.used < stop_at:
            # JamBase doesn't link every artist to MusicBrainz: fall back to its own name search, exact names only.
            found = [x for x in (client.get("artists", {"artistName": a["name"], "perPage": 25}) or {}).get("artists", [])
                     if norm(x.get("name", "")) == norm(a["name"]) and str(x.get("identifier", "")).startswith("jambase:")]
            if len(found) == 1:
                entry.update({"jambase": found[0]["identifier"], "jambase_name": found[0].get("name"), "status": "resolved by exact name"})
            else:
                entry.update({"jambase": None, "status": "ambiguous on JamBase" if found else "not on JamBase",
                              "candidates": [describe_artist(x) for x in found[:8]]})
                notes.append(f"{a['name']}: {entry['status']}" + ("; add 'jambase_id' in config/live-artists.json" if found else ""))
        else:
            entry["checked"] = "2000-01-01"  # out of lookup budget: try again next run
            ids["artists"][key] = entry
            continue
        entry["checked"] = today.isoformat()
        ids["artists"][key] = entry
        save_ids(ids)


def resolve_venues(client: Client, venues: list[dict], ids: dict, today: date, cfg: dict, stop_at: int, notes: list[str], la_names: set[str]) -> None:
    for v in venues:
        pinned = venue_jambase_ids(v)
        if pinned:
            # More than one ID: JamBase lists the room twice. All of them are searched; shows take the config name.
            ids["venues"][v["name"]] = {"jambase": pinned[0], **({"jambase_also": pinned[1:]} if pinned[1:] else {}),
                                        "status": "set in config", "checked": today.isoformat()}
            continue
        entry = ids["venues"].get(v["name"])
        if not due(entry, today, cfg["recheck_missing_days"]) or client.used >= stop_at:
            continue
        search_name = v.get("jambase_search") or v["name"]
        resp = client.get("venues", {"venueName": search_name, "geoStateIso": cfg["state"], "perPage": 25}) or {}
        wanted = {venue_key(v["name"]), venue_key(search_name)}
        results = resp.get("venues", [])
        found = [x for x in results if venue_key(x.get("name", "")) in wanted]
        close = False
        if not found:
            # Spelling differs ("Theatre"/"Theater", an added word): accept one LA County venue whose name starts
            # with the search name, and say so in the output.
            key = venue_key(search_name)
            found = [x for x in results if venue_key(x.get("name", "")).startswith(key)
                     and norm((x.get("address") or {}).get("addressLocality", "")) in la_names]
            close = len(found) == 1
            if close:
                notes.append(f"{v['name']}: matched JamBase's \"{found[0].get('name')}\" ({(found[0].get('address') or {}).get('streetAddress')}); set 'jambase_id' if that's wrong")
        if len(found) > 1:
            found = [x for x in found if norm((x.get("address") or {}).get("addressLocality", "")) in la_names] or found
        if len(found) > 1 and v.get("address"):
            number = v["address"].split()[0]
            found = [x for x in found if str((x.get("address") or {}).get("streetAddress", "")).startswith(number)] or found
        if len(found) == 1:
            ids["venues"][v["name"]] = {"jambase": found[0]["identifier"], "jambase_name": found[0].get("name"),
                                        "city": (found[0].get("address") or {}).get("addressLocality"),
                                        "status": "resolved by close name" if close else "resolved", "checked": today.isoformat()}
        else:
            status = "ambiguous" if found else "not on JamBase"
            ids["venues"][v["name"]] = {"jambase": None, "status": status, "checked": today.isoformat(),
                                        "candidates": [f"{x.get('name')} ({(x.get('address') or {}).get('streetAddress')}, {(x.get('address') or {}).get('addressLocality')}) {x.get('identifier')}" for x in found[:5]]}
            seen = "; JamBase's closest names: " + ", ".join(f"{x.get('name')} ({(x.get('address') or {}).get('addressLocality')}) {x.get('identifier')}" for x in results[:5]) if results and not found else ""
            notes.append(f"{v['name']}: {status}" + (" on JamBase; add 'jambase_id' to config/music-venues.json" if found else "") + seen)
        save_ids(ids)


# ---------- Events ----------

def search(client: Client, params: dict, max_pages: int = MAX_PAGES) -> list[dict]:
    out = []
    for page in range(1, max_pages + 1):
        resp = client.get("events", {**params, "perPage": 100, "page": page}) or {}
        out.extend(resp.get("events", []))
        pg = resp.get("pagination") or {}
        if not (pg.get("nextPage") or (isinstance(pg.get("totalPages"), int) and page < pg["totalPages"])):
            break
    else:
        if out:
            print(f"[jambase] a search had more than {max_pages} pages; the rest were left out", file=sys.stderr)
    return out


def sweep_keeps(start: str | None, tracked: list, ahead_last: str) -> bool:
    """Does the weekly venue sweep keep this show at one of the owner's venues? A tracked artist's show always;
    any other concert only through `ahead_last`, the last day the page's date menu reaches."""
    return bool(tracked) or bool(start and start[:10] <= ahead_last)


def local_iso(s: str | None, tz: str | None) -> str | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", ""))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(tz or "America/Los_Angeles"))
    return dt.isoformat()


def strip_venue(title: str, venue: str | None) -> str:
    """JamBase titles are often "Artist at Venue"; the venue is shown on its own line, so drop it here."""
    if venue and " at " in title:
        head, tail = title.rsplit(" at ", 1)
        if venue_key(tail) == venue_key(venue) and head.strip():
            return head.strip()
    return title


# Resale marketplaces aren't used (CLAUDE.md, rule 7): their offers are skipped.
RESALE = ("stubhub", "vivid", "seatgeek", "tickpick", "ticketnetwork", "viagogo", "gametime", "ticketsnow",
          "ticketcity", "razorgator", "tickets.com", "ticketsmarter", "vividseats", "rukkus")


def ticket_offer(ev: dict) -> dict:
    """The show's ticket link, exactly as JamBase returns it (its display rules allow linking a ticket link
    directly, or the JamBase page as a fallback): the primary offer, else any offer, never a resale site."""
    offers = []
    for o in ev.get("offers") or []:
        if not isinstance(o, dict) or not str(o.get("url", "")).startswith("http"):
            continue
        seller = o.get("seller") or {}
        who = f"{seller.get('identifier', '')} {seller.get('name', '')} {o['url']}".lower()
        if any(r in who for r in RESALE):
            continue
        offers.append(o)
    if not offers:
        return {"ticket_link": None, "seller": None}
    primary = next((o for o in offers if "primary" in str(o.get("category", "")).lower()), offers[0])
    return {"ticket_link": primary["url"], "seller": (primary.get("seller") or {}).get("name")}


def normalize(ev: dict, why: str) -> dict | None:
    if ev.get("deletionStatus") or ev.get("eventStatus") == "cancelled":
        return None
    loc = ev.get("location") or {}
    addr = loc.get("address") or {}
    tz = addr.get("x-timezone")
    start = local_iso(ev.get("startDate"), tz)
    if not start:
        return None
    performers = [p for p in ev.get("performer") or [] if isinstance(p, dict)]
    return {
        "id": ev.get("identifier"),
        "type": ev.get("@type"),
        "title": strip_venue(ev.get("x-customTitle") or ev.get("name") or "", loc.get("name")),
        "start": start,
        "doors": local_iso(ev.get("doorTime"), tz),
        "tz": tz,
        "status": ev.get("eventStatus"),
        "venue": loc.get("name"),
        "venue_id": loc.get("identifier"),
        "city": addr.get("addressLocality"),
        "region": (addr.get("addressRegion") or {}).get("alternateName"),
        "country": (addr.get("addressCountry") or {}).get("identifier"),
        "performers": [p.get("name") for p in performers if p.get("name")],
        "performer_ids": [p.get("identifier") for p in performers if p.get("identifier")],
        "headliner_ids": [p.get("identifier") for p in performers if p.get("x-isHeadliner")],
        "link": ev.get("url"),  # the show's JamBase page (fallback)
        **ticket_offer(ev),
        "why": why,
    }


def tracked_in(event: dict, by_jb: dict, artists: list[dict]) -> tuple[list[str], list[str]]:
    """The tracked artists on a show, then the ones whose name is only part of a longer name (not counted).
    An artist counts by its JamBase ID among the performers, or by being billed as its own act in the title or
    lineup (common.billed_artists), which finds shows JamBase hasn't linked to the artist's page (Gibby Haynes
    billed as "Love, Gibby") and leaves out other acts that share a word ("Pink Fuzz" is not Fuzz)."""
    by_id = [by_jb[j]["name"] for j in event.get("performer_ids") or [] if j in by_jb]
    hits, near = billed_artists(event.get("title") or "", event.get("performers") or [], artists)
    return sorted(set(by_id) | set(hits)), [n for n in near if n not in by_id]


def fetch() -> dict:
    key = os.environ.get("JAMBASE_API_KEY", "").strip()
    cfg = {"period_limit": 600, "run_limit": 80, "reserve_for_searches": 15, "lookahead_days": 180,
           "recheck_missing_days": 30, "state": "US-CA", "sweep_every_days": 7, "sweep_pages": 30,
           **load_config("jambase.json")}
    if cfg["period_limit"] > 900:
        raise SystemExit("config/jambase.json: period_limit must stay well under JamBase's free 1,000 calls")
    artists = load_config("live-artists.json").get("artists", [])
    venues = load_config("music-venues.json").get("venues", [])
    for v in venues:
        venue_jambase_ids(v)  # a malformed 'jambase_id' stops the job here, before any call
    la = load_config("la-county.json")
    la_names = {norm(n) for n in la.get("cities", []) + la.get("communities", [])}
    today = datetime.now(LA).date()

    client = Client(key)
    q = client.quota()
    period_left = cfg["period_limit"] - q["usedCalls"]
    client.allowed = max(0, min(cfg["run_limit"], period_left))
    print(f"[jambase] quota: {q['usedCalls']} used of {q.get('quota')} this period "
          f"({q.get('periodStart')} to {q.get('periodEnd')}, plan {q.get('plan')}, limit {q.get('limitType')}); "
          f"this run may make {client.allowed}", file=sys.stderr)
    if client.allowed <= 0:
        raise StopRun(f"{q['usedCalls']} calls used this period, at or past this dashboard's stop of {cfg['period_limit']}; no calls made until {q.get('periodEnd')}")

    spent: dict[str, int] = {}  # this run's calls by purpose, for the job output and the data file

    def tally(purpose: str, since: int) -> int:
        if client.used > since:
            spent[purpose] = spent.get(purpose, 0) + client.used - since
        return client.used

    notes: list[str] = []
    ids = load_ids()
    stop_lookups = client.allowed - cfg["reserve_for_searches"]
    resolve_artists(client, artists, ids, today, cfg, stop_lookups, notes)
    resolve_venues(client, venues, ids, today, cfg, stop_lookups, notes, la_names)
    save_ids(ids)
    mark = tally("one-time ID lookups", 0)

    by_jb = {}  # JamBase artist ID -> our live-artists entry
    for a in artists:
        e = ids["artists"].get(artist_key(a)) or {}
        if e.get("jambase"):
            by_jb[e["jambase"]] = a
    local_ids = [j for j, a in by_jb.items() if not a.get("any_location")]
    world_ids = [j for j, a in by_jb.items() if a.get("any_location")]
    venue_names = {v["name"] for v in venues}
    venue_ids = {j: name for name, e in ids["venues"].items() if e.get("jambase") and name in venue_names
                 for j in [e["jambase"], *e.get("jambase_also", [])]}

    horizon = (today + timedelta(days=cfg["lookahead_days"])).isoformat()
    venues_cfg = load_config("music-venues.json")
    window = int(venues_cfg.get("window_days", 14))
    # The page's date menu reaches 'ahead_days' (30). The nightly venue search still asks for `window` days only:
    # the days after that, to `ahead`, come from the weekly sweep below at no extra calls (the owner's choice,
    # December 29, 2026), so a show announced between sweeps can take up to a week to appear there.
    ahead = ahead_days(venues_cfg, window, "music-venues.json")
    ahead_last = (today + timedelta(days=ahead)).isoformat()
    raw: list[tuple[dict, str]] = []
    for i in range(0, len(local_ids), BATCH):
        for ev in search(client, {"artistId": "|".join(local_ids[i:i + BATCH]), "geoStateIso": cfg["state"],
                                  "eventType": "concert", "eventDateFrom": today.isoformat(), "eventDateTo": horizon}):
            raw.append((ev, "artist"))
    mark = tally("tracked artists", mark)
    for i in range(0, len(world_ids), BATCH):
        for ev in search(client, {"artistId": "|".join(world_ids[i:i + BATCH]), "eventDateFrom": today.isoformat(), "eventDateTo": horizon}):
            raw.append((ev, "artist-anywhere"))
    mark = tally("artists anywhere", mark)
    for a in artists:
        if a.get("match_title"):
            params = {"name": a["name"], "eventDateFrom": today.isoformat(), "eventDateTo": horizon}
            if not a.get("any_location"):
                params["geoStateIso"] = cfg["state"]
            for ev in search(client, params):
                raw.append((ev, f"title:{a['name']}"))
    mark = tally("title searches", mark)
    vids = list(venue_ids)
    for i in range(0, len(vids), BATCH):
        for ev in search(client, {"venueId": "|".join(vids[i:i + BATCH]), "eventType": "concert",
                                  "eventDateFrom": today.isoformat(), "eventDateTo": (today + timedelta(days=window)).isoformat()}):
            raw.append((ev, "venue"))
    mark = tally("venues this week", mark)

    # Weekly sweep of the owner's venues past the window, out to `lookahead_days`, keeping shows that name a
    # tracked artist (owner, November 29, 2026): it catches shows JamBase lists at the venue but hasn't linked to
    # the artist's page. Since December 29, 2026 it also keeps every concert there in the next `ahead` days, for
    # the page's date menu; the sweep read those all along and threw them away. At most `sweep_pages` calls; skipped (and retried the next day) if
    # this run's budget can't cover it. Between sweeps, the last sweep's finds are carried forward.
    try:
        prev = (json.loads((DATA_DIR / "jambase.json").read_text()).get("data") or {})
    except (FileNotFoundError, json.JSONDecodeError):
        prev = {}
    last_sweep = prev.get("last_venue_sweep")
    # Due once a week, and at once when 'ahead_days' has grown past what the last sweep kept.
    sweep_due = (not last_sweep or (today - date.fromisoformat(last_sweep)).days >= cfg["sweep_every_days"]
                 or int(prev.get("venue_ahead_days") or window) < ahead)
    kept_ahead = ahead if (not sweep_due) else int(prev.get("venue_ahead_days") or window)
    swept = False
    if vids and sweep_due and client.allowed - client.used >= cfg["sweep_pages"] + 1:
        sweep_from = (today + timedelta(days=window + 1)).isoformat()
        per_batch = max(1, cfg["sweep_pages"] // max(1, -(-len(vids) // BATCH)))
        for i in range(0, len(vids), BATCH):
            for ev in search(client, {"venueId": "|".join(vids[i:i + BATCH]), "eventType": "concert",
                                      "eventDateFrom": sweep_from, "eventDateTo": horizon}, max_pages=per_batch):
                raw.append((ev, "venue-sweep"))
        swept = True
        kept_ahead = ahead
        last_sweep = today.isoformat()
        mark = tally("weekly venue sweep", mark)
    elif vids and sweep_due:
        notes.append(f"venue sweep skipped: not enough calls left this run for {cfg['sweep_pages']}; it will try again next run")

    events: dict[str, dict] = {}
    near_misses: set[str] = set()
    dropped: dict[str, int] = {}
    listed_at: dict[tuple, str] = {}  # (venue, start, title) -> event ID, for venues with two JamBase entries
    for ev, why in raw:
        n = normalize(ev, why)
        if not n or not n["id"]:
            continue
        tracked, near = tracked_in(n, by_jb, artists)
        if near and (norm(n["city"]) in la_names or venue_ids.get(n["venue_id"])):
            near_misses.update(f"{a}: {n['title'][:80]} @ {n['venue']} ({(n['start'] or '')[:10]})" for a in near if a not in tracked)
        if why == "venue-sweep" and not sweep_keeps(n["start"], tracked, ahead_last):
            continue  # past the next `ahead` days the sweep keeps only shows by tracked artists
        if why.startswith("title:"):
            name = why[6:]
            if norm(name) in norm(n["title"]):
                tracked.append(name)
            else:
                continue
        anywhere = any((a.get("any_location") for a in artists if a["name"] in tracked))
        festival = n["type"] == "Festival"
        if festival:
            allowed = [t for t in tracked if any(a["name"] == t and a.get("allow_festivals") for a in artists)]
            if not allowed:
                continue
            tracked = allowed
            n["title"] = f"{allowed[0]} at {n['title']}"
        in_la = norm(n["city"]) in la_names and n["country"] in (None, "US")
        at_venue = venue_ids.get(n["venue_id"])
        if not (in_la or anywhere or at_venue):
            if n["country"] == "US" and n["region"] == "CA":
                dropped[n["city"] or "?"] = dropped.get(n["city"] or "?", 0) + 1
            continue
        if at_venue:
            n["venue"] = at_venue  # the owner's name for it
            if listed_at.setdefault((at_venue, n["start"], norm(n["title"])), n["id"]) != n["id"]:
                continue  # the same show under the venue's second JamBase entry
        n["tracked"] = sorted(set(tracked) | set(events.get(n["id"], {}).get("tracked", [])))
        n["at_followed_venue"] = bool(at_venue) or events.get(n["id"], {}).get("at_followed_venue", False)
        n["anywhere"] = anywhere and not in_la
        events[n["id"]] = n

    if not swept:
        for e in prev.get("events", []):
            if e.get("why") == "venue-sweep" and e.get("id") not in events and e.get("start", "")[:10] > (today + timedelta(days=window)).isoformat():
                # Checked again on every run, so a show kept from an earlier sweep leaves when the artist it
                # was kept for comes off the list or the matching rule changes.
                e["tracked"], near = tracked_in(e, by_jb, artists)
                near_misses.update(f"{a}: {e.get('title', '')[:80]} @ {e.get('venue')} ({e.get('start', '')[:10]})" for a in near)
                # A concert kept for the date menu stays while it is inside `ahead` days and its venue is on the list.
                if e["tracked"] or (sweep_keeps(e.get("start"), [], ahead_last) and e.get("venue") in venue_names):
                    events[e["id"]] = e

    if dropped:
        print("[jambase] California shows dropped as outside greater LA and Long Beach (add a city to config/la-county.json if it's wrong): "
              + ", ".join(f"{c} ({k})" for c, k in sorted(dropped.items())), file=sys.stderr)
    if near_misses:
        print("[jambase] a tracked name appears but not as its own billed act (not counted; add an 'also' name to "
              "config/live-artists.json if it is the artist): " + "; ".join(sorted(near_misses)), file=sys.stderr)
    for line in notes:
        print(f"[jambase] {line}", file=sys.stderr)
    print(f"[jambase] {client.used} calls this run ({', '.join(f'{n} {p}' for p, n in spent.items()) or 'none'}); "
          f"{len(events)} shows kept", file=sys.stderr)

    return {
        "events": sorted(events.values(), key=lambda e: e["start"]),
        "quota": {"used_before_run": q["usedCalls"], "calls_this_run": client.used, "calls_by_purpose": spent,
                  "stop_at": cfg["period_limit"],
                  "free_quota": q.get("quota"), "period_start": q.get("periodStart"), "period_end": q.get("periodEnd"),
                  "plan": q.get("plan"), "checked_at": now_iso()},
        "unresolved_artists": sorted({e.get("name") for e in ids["artists"].values() if not e.get("jambase")} - {None}),
        "unresolved_venues": sorted(n for n, e in ids["venues"].items() if not e.get("jambase")),
        "dropped_cities": dropped,
        "near_misses": sorted(near_misses),
        "last_venue_sweep": last_sweep,
        "venue_ahead_days": kept_ahead,  # how far ahead the last sweep kept every concert at the owner's venues
    }


def main() -> int:
    if not os.environ.get("JAMBASE_API_KEY", "").strip():
        print("[jambase] JAMBASE_API_KEY isn't set; skipped (nothing written)")
        return 0

    def guarded() -> dict:
        try:
            return fetch()
        except StopRun as e:
            raise RuntimeError(str(e)) from None

    return run("jambase", guarded)


if __name__ == "__main__":
    sys.exit(main())
