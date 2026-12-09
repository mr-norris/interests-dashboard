"""Sports section: record, standing and full schedule for each team in config/teams.json.

Source: ESPN's public site API (site.api.espn.com). It is undocumented and has no
published terms, so it may change without notice. No key needed.

Not scheduled: Sports came off the page on December 9, 2026 (issue #53), and this job was taken out of
hourly.yml with it. It still works when run by hand; assets/sports.js says how to put the section back.

It ran hourly. Writes data/sports.json. One team failing doesn't drop the others:
that team keeps its previous data and is marked with an error.
"""

from __future__ import annotations

import json
import sys

from common import DATA_DIR, get_json, load_config, run

BASE = "https://site.api.espn.com/apis/site/v2/sports/{path}/teams/{id}/schedule"


def validate(cfg: dict) -> list[dict]:
    teams = cfg.get("teams")
    if not isinstance(teams, list) or not teams:
        raise SystemExit("config/teams.json needs a non-empty 'teams' list")
    for i, t in enumerate(teams):
        for key in ("title", "path", "id"):
            if not t.get(key):
                raise SystemExit(f"config/teams.json team #{i + 1} is missing '{key}'")
    return teams


def score(c: dict) -> str | None:
    s = c.get("score")
    if isinstance(s, dict):
        return s.get("displayValue")
    return s


def parse_game(e: dict, team_id: str) -> dict:
    c = e["competitions"][0]
    us = next((x for x in c["competitors"] if x["team"]["id"] == team_id), c["competitors"][0])
    them = next(x for x in c["competitors"] if x is not us)
    st = c["status"]["type"]
    rank = (them.get("curatedRank") or {}).get("current")
    tv = []
    for b in c.get("broadcasts") or []:
        name = (b.get("media") or {}).get("shortName")
        if name and name not in tv:
            tv.append(name)
    link = next((l["href"] for l in e.get("links") or [] if l.get("href", "").startswith("https://")), None)
    game = {
        "date": e["date"],
        "time_valid": e.get("timeValid") is not False,
        "state": st.get("state"),  # pre | in | post
        "status": st.get("shortDetail") or st.get("detail"),
        "canceled": any(w in (st.get("name") or "").upper() for w in ("POSTPON", "CANCEL")),
        "prefix": "vs" if c.get("neutralSite") or us.get("homeAway") == "home" else "at",
        "opponent": them["team"].get("shortDisplayName") or them["team"].get("displayName"),
        "rank": rank if rank and rank <= 25 else None,
        "tv": ", ".join(tv),
        "link": link,
        "postseason": (e.get("seasonType") or {}).get("type") == 3,
    }
    if st.get("state") == "post" and score(us) is not None:
        game["result"] = {
            "wl": "W" if us.get("winner") else "L" if them.get("winner") else "T",
            "us": score(us),
            "them": score(them),
        }
    return game


def fetch_team(t: dict) -> dict:
    url = BASE.format(path=t["path"], id=t["id"])
    reg = get_json(url)
    try:
        post = get_json(url + "?seasontype=3")
    except Exception:  # noqa: BLE001 - postseason is optional
        post = {}
    seen, events = set(), []
    for e in (reg.get("events") or []) + (post.get("events") or []):
        if e["id"] not in seen:
            seen.add(e["id"])
            events.append(e)
    events.sort(key=lambda e: e["date"])

    team, season = reg["team"], reg.get("season") or {}
    offseason = "off season" in (season.get("name") or "").lower()
    clubhouse = team.get("clubhouse")
    return {
        "title": t["title"],
        "color": t.get("color"),
        "record": team.get("recordSummary"),
        "standing": team.get("standingSummary"),
        "record_note": f"{season.get('displayName')} final record" if offseason else None,
        "link": clubhouse if clubhouse and clubhouse.startswith("https://") else None,
        "games": [parse_game(e, team["id"]) for e in events],
        "error": None,
    }


def fetch() -> dict:
    teams = validate(load_config("teams.json"))

    previous = {}
    try:
        prev = json.loads((DATA_DIR / "sports.json").read_text())
        previous = {t["title"]: t for t in (prev.get("data") or {}).get("teams", [])}
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    out, failures = [], 0
    for t in teams:
        try:
            out.append(fetch_team(t))
        except Exception as e:  # noqa: BLE001
            failures += 1
            print(f"[sports] {t['title']}: {e}", file=sys.stderr)
            kept = previous.get(t["title"])
            if kept:
                out.append({**kept, "error": str(e)})
            else:
                out.append({"title": t["title"], "color": t.get("color"), "games": [], "error": str(e)})
    if failures == len(teams):
        raise RuntimeError("every team failed to load")
    return {"teams": out}


if __name__ == "__main__":
    sys.exit(run("sports", fetch))
