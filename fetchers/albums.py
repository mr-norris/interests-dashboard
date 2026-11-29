"""Album release dates for the artists in config/album-artists.json.

Source: MusicBrainz (no key, 1 request per second, community-edited; announcements can lag a few days).
Manual entries in config/manual-releases.json fill the gap and take priority.

Rules (see CLAUDE.md, section 1):
  - Release groups, dated by first-release-date (the original release, not a reissue).
  - Albums and EPs with at least one Official release. No singles, bootlegs, promos or broadcasts.
  - Live albums, compilations and mixtapes are included and labeled; studio albums are flagged.
  - Upcoming releases plus the last `lookback_days` (60). Dates stay at the precision given (YYYY, YYYY-MM).
  - Joint albums match on any credited artist and appear once.
  - Names resolve to MusicBrainz IDs without guessing. Results are cached in data/album_artist_ids.json;
    ambiguous names are listed in the job output and in the data file.

Run daily. Writes data/albums.json.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from common import DATA_DIR, load_config, run
from musicbrainz import artist_by_id, norm, release_groups_since, resolve_artist

LA = ZoneInfo("America/Los_Angeles")
IDS_FILE = DATA_DIR / "album_artist_ids.json"
EXCLUDED_SECONDARY = {"Interview", "Audiobook", "Audio drama", "Spokenword", "Field recording"}
TYPE_WORDS = {
    "Live": "live", "Compilation": "compilation", "Mixtape/Street": "mixtape", "Soundtrack": "soundtrack",
    "Remix": "remix", "DJ-mix": "DJ mix", "Demo": "demos",
}
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


# ---------- config ----------

def load_artists() -> tuple[list[dict], int]:
    cfg = load_config("album-artists.json")
    artists = cfg.get("artists") if isinstance(cfg, dict) else None
    if not isinstance(artists, list) or not artists:
        raise SystemExit("config/album-artists.json needs a non-empty 'artists' list")
    problems, seen = [], set()
    for i, a in enumerate(artists, 1):
        if not isinstance(a, dict) or not isinstance(a.get("name"), str) or not a["name"].strip():
            problems.append(f"entry {i} needs a 'name'")
            continue
        if "also" in a and not (isinstance(a["also"], list) and all(isinstance(x, str) for x in a["also"])):
            problems.append(f"{a['name']}: 'also' must be a list of names")
        if a.get("mbid") and not re.fullmatch(r"[0-9a-f-]{36}", a["mbid"]):
            problems.append(f"{a['name']}: 'mbid' doesn't look like a MusicBrainz ID")
        if norm(a["name"]) in seen:
            problems.append(f"{a['name']} is listed twice")
        seen.add(norm(a["name"]))
    if problems:
        raise SystemExit("config/album-artists.json: " + "; ".join(problems[:6]))
    return artists, int(cfg.get("lookback_days", 60))


def load_manual() -> list[dict]:
    cfg = load_config("manual-releases.json")
    rel = cfg.get("releases") if isinstance(cfg, dict) else None
    if not isinstance(rel, list):
        raise SystemExit("config/manual-releases.json needs a 'releases' list (it can be empty)")
    problems = []
    for i, r in enumerate(rel, 1):
        for k in ("artist", "title", "date"):
            if not isinstance(r.get(k), str) or not r[k].strip():
                problems.append(f"entry {i} is missing '{k}'")
        if isinstance(r.get("date"), str) and not DATE_RE.match(r["date"]):
            problems.append(f"entry {i} date '{r['date']}' should be YYYY, YYYY-MM or YYYY-MM-DD")
        if r.get("link") and not str(r["link"]).startswith("https://"):
            problems.append(f"entry {i} link must start with https://")
    if problems:
        raise SystemExit("config/manual-releases.json: " + "; ".join(problems[:6]))
    return rel


# ---------- artist IDs (cached, never guessed) ----------

def resolve_all(artists: list[dict]) -> tuple[list[dict], list[dict]]:
    """Returns (tracked names with IDs, problems). Each config entry and each 'also' name is tracked."""
    try:
        cache = json.loads(IDS_FILE.read_text()).get("artists", {})
    except (FileNotFoundError, json.JSONDecodeError):
        cache = {}
    new_cache, tracked, problems = {}, [], []
    for a in artists:
        for name in [a["name"], *a.get("also", [])]:
            is_main = name == a["name"]
            mbid = a.get("mbid") if is_main else None
            hint = a.get("hint") if is_main else None
            key = f"{name}|{hint or ''}|{mbid or ''}"
            res = cache.get(key)
            if not res or res.get("status") != "resolved":
                try:
                    res = artist_by_id(mbid) if mbid else resolve_artist(name, hint)
                except Exception as e:  # noqa: BLE001
                    res = {"status": "error", "error": str(e)}
                res["checked"] = datetime.now(LA).date().isoformat()
            new_cache[key] = res
            if res.get("status") == "resolved":
                tracked.append({"name": name, "entry": a["name"], "mbid": res["mbid"], "studio_only": bool(a.get("studio_only"))})
            else:
                problems.append({"name": name, **{k: v for k, v in res.items() if k != "checked"}})
    IDS_FILE.write_text(json.dumps({"_help": "Generated by fetchers/albums.py. Do not edit; add 'mbid' or 'hint' in config/album-artists.json instead.", "artists": new_cache}, indent=1, ensure_ascii=False) + "\n")
    return tracked, problems


# ---------- release groups ----------

def type_label(primary: str, secondary: list[str]) -> str:
    # "Live" reads first: "Live compilation", "Live EP".
    words = [TYPE_WORDS.get(s, s.lower()) for s in sorted(secondary, key=lambda s: s != "Live")]
    if not words:
        return "Studio album" if primary == "Album" else "EP"
    label = " ".join(words)
    if primary == "EP":
        label += " EP"
    elif not any(w in ("compilation", "mixtape", "soundtrack", "demos", "DJ mix") for w in words):
        label += " album"
    return label[0].upper() + label[1:]


def credit_string(credits: list[dict]) -> str:
    return "".join(c.get("name", c.get("artist", {}).get("name", "")) + c.get("joinphrase", "") for c in credits).strip()


def latest_possible(d: str) -> str:
    """The last day a partial date could mean: "2026" -> "2026-12-31", "2026-11" -> "2026-11-31" (string compare only)."""
    return d + "-12-31" if len(d) == 4 else d + "-31" if len(d) == 7 else d


def fetch() -> dict:
    artists, lookback = load_artists()
    manual = load_manual()
    today = datetime.now(LA).date()
    since = (today - timedelta(days=lookback)).isoformat()

    tracked, problems = resolve_all(artists)
    for p in problems:
        print(f"[albums] {p['status'].upper()}: {p['name']} -> " + "; ".join(p.get("candidates", [])[:4] or [p.get("error", "")]), file=sys.stderr)

    # Last good releases, so an artist whose lookup fails this run keeps what it had.
    try:
        previous = (json.loads((DATA_DIR / "albums.json").read_text()).get("data") or {}).get("releases", [])
    except (FileNotFoundError, json.JSONDecodeError):
        previous = []

    found: dict[str, dict] = {}
    errors = []
    for t in tracked:
        try:
            groups = release_groups_since(t["mbid"], since)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{t['name']}: {e}")
            kept = [r for r in previous if t["entry"] in r.get("matched", []) and r.get("source") == "musicbrainz"
                    and latest_possible(r["date"]) >= since]
            for r in kept:
                found.setdefault(r["id"], r)
            print(f"[albums] {t['name']}: lookup failed, kept {len(kept)} release(s) from the last run", file=sys.stderr)
            continue
        for g in groups:
            primary = g.get("primary-type")
            secondary = g.get("secondary-types") or []
            date = g.get("first-release-date") or ""
            if primary not in ("Album", "EP") or EXCLUDED_SECONDARY & set(secondary):
                continue
            if not date or latest_possible(date) < since:
                continue
            if not any(r.get("status") == "Official" for r in g.get("releases") or []):
                continue  # bootlegs, promos, withdrawn or cancelled only
            if t["studio_only"] and secondary:
                continue
            rg = found.setdefault(g["id"], {
                "id": g["id"],
                "title": g["title"],
                "date": date,
                "type": type_label(primary, secondary),
                "studio": not secondary,
                "artists": credit_string(g.get("artist-credit") or []),
                "matched": [],
                "link": f"https://musicbrainz.org/release-group/{g['id']}",
                "source": "musicbrainz",
            })
            if t["entry"] not in rg["matched"]:
                rg["matched"].append(t["entry"])

    # Manual entries win; note when MusicBrainz has caught up so the entry can be removed.
    caught_up = []
    for m in manual:
        if latest_possible(m["date"]) < since:
            continue
        key = (norm(m["title"]), norm(m["artist"]))
        match = next((r for r in found.values() if norm(r["title"]) == key[0] and key[1] in norm(r["artists"])), None)
        entry = {
            "id": match["id"] if match else None,
            "title": m["title"],
            "date": m["date"],
            "type": m.get("type") or "Album",
            "studio": (m.get("type") or "Studio album").lower() in ("studio album", "album"),
            "artists": m["artist"],
            "matched": [m["artist"]],
            "link": m.get("link") or (match["link"] if match else None),
            "source": "manual",
            "note": m.get("note"),
        }
        if match:
            caught_up.append(f"{m['artist']} - {m['title']}")
            found[match["id"]] = entry
        else:
            found[f"manual:{key[1]}:{key[0]}"] = entry
    for c in caught_up:
        print(f"[albums] MusicBrainz now has '{c}'; you can remove it from config/manual-releases.json", file=sys.stderr)

    if errors and not found:
        raise RuntimeError("; ".join(errors[:3]))

    releases = sorted(found.values(), key=lambda r: (r["date"], r["artists"], r["title"]))
    return {
        "lookback_days": lookback,
        "since": since,
        "releases": releases,
        "tracked_count": len(tracked),
        "needs_attention": [{"name": p["name"], "status": p["status"], "candidates": p.get("candidates", [])[:5]} for p in problems],
        "manual_in_musicbrainz": caught_up,
        "errors": errors,
    }


if __name__ == "__main__":
    sys.exit(run("albums", fetch))
