"""MusicBrainz helpers shared by the album releases fetcher (and later the live-shows fetcher).

- API root https://musicbrainz.org/ws/2/, JSON via fmt=json, no key.
- Hard limit of one request per second per IP: every call goes through throttle().
- 503 means "slow down": common.get_json retries with a growing pause.
- Artist names are resolved to MusicBrainz IDs without guessing: a name resolves only when
  exactly one artist matches it exactly, or exactly one is left after applying the entry's hint.
"""

from __future__ import annotations

import re
import time
import unicodedata
import urllib.parse

from common import get_json

API = "https://musicbrainz.org/ws/2/"
_last_call = 0.0


def throttle() -> None:
    global _last_call
    wait = 1.1 - (time.monotonic() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.monotonic()


def mb_get(path: str, params: dict) -> dict:
    """GET with MusicBrainz's rate limit. A 503 means "slow down", so failed calls wait longer each time."""
    url = API + path + "?" + urllib.parse.urlencode({**params, "fmt": "json"})
    last: Exception | None = None
    for pause in (0, 10, 30):
        if pause:
            time.sleep(pause)
        throttle()
        try:
            return get_json(url, retries=2)
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError(str(last))


def norm(s: str) -> str:
    """Compare names loosely on letters and digits only: "El‐P" == "El-P" == "el p"; "Tyler, The Creator" == "tyler the creator"."""
    s = unicodedata.normalize("NFKD", s).casefold()
    return "".join(ch for ch in s if ch.isalnum())


def _words(s: str) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9]+", unicodedata.normalize("NFKD", s).casefold()) if w]


def _hint_matches(hint: str, artist: dict) -> bool:
    """Every hint word must appear in the artist's description, type, country, area or life-span years."""
    span = artist.get("life-span") or {}
    hay_text = " ".join(filter(None, [
        artist.get("disambiguation"), artist.get("type"),
        "band group" if artist.get("type") == "Group" else None,
        artist.get("country"), (artist.get("area") or {}).get("name"),
        (artist.get("begin-area") or {}).get("name"),
        span.get("begin"), span.get("end"),
    ]))
    hay = _words(hay_text)
    for w in _words(hint):
        # "japanese" matches "japan", "australian" matches "australia", "hip" matches "hip".
        if not any(w == h or (len(h) >= 4 and (w.startswith(h) or h.startswith(w))) for h in hay):
            return False
    return True


def describe(a: dict) -> str:
    bits = [a.get("disambiguation"), a.get("type"), a.get("country") or (a.get("area") or {}).get("name")]
    return f"{a['name']} ({', '.join(b for b in bits if b) or 'no description'}) {a['id']}"


def resolve_artist(name: str, hint: str | None = None) -> dict:
    """Returns {"status": "resolved", "mbid", "mb_name", "description"} or {"status": "ambiguous"|"not_found", "candidates": [...]}."""
    d = mb_get("artist/", {"query": f'"{name}"', "limit": 25})
    target = norm(name)
    exact = [
        a for a in d.get("artists", [])
        if norm(a["name"]) == target or any(norm(al.get("name", "")) == target for al in a.get("aliases") or [])
    ]
    # Prefer exact name matches over alias-only matches.
    by_name = [a for a in exact if norm(a["name"]) == target] or exact
    pool = by_name
    if hint and len(pool) > 1:
        pool = [a for a in pool if _hint_matches(hint, a)]
    if len(pool) == 1:
        a = pool[0]
        return {"status": "resolved", "mbid": a["id"], "mb_name": a["name"], "description": describe(a)}
    if not by_name:
        return {"status": "not_found", "candidates": [describe(a) for a in d.get("artists", [])[:5]]}
    return {"status": "ambiguous", "candidates": [describe(a) for a in (pool or by_name)[:8]]}


def artist_by_id(mbid: str) -> dict:
    a = mb_get(f"artist/{mbid}", {})
    return {"status": "resolved", "mbid": a["id"], "mb_name": a["name"], "description": describe(a)}


def release_groups_since(mbid: str, since: str) -> list[dict]:
    """Release groups credited to the artist (alone or with others) whose first release date is on or after `since`."""
    out, offset = [], 0
    while True:
        d = mb_get("release-group/", {
            "query": f"arid:{mbid} AND firstreleasedate:[{since} TO 2100-12-31]",
            "limit": 100, "offset": offset,
        })
        groups = d.get("release-groups", [])
        out.extend(groups)
        offset += len(groups)
        if not groups or offset >= d.get("count", 0) or offset >= 500:
            return out
