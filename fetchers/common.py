"""Shared helpers for every fetcher.

Each fetcher writes data/<source>.json in the same shape:

    {
      "source": "<source>",
      "fetched_at": "<ISO time of the last successful fetch>",
      "last_attempt_at": "<ISO time of the most recent attempt>",
      "error": null | "<message from the most recent attempt>",
      "data": { ... source-specific ... }
    }

If a fetch fails, the previous "data" and "fetched_at" are kept and only
"last_attempt_at" and "error" change, so the page keeps showing the last
good data with its age.
"""

from __future__ import annotations

import json
import os
import sys
import time
import traceback
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONFIG_DIR = ROOT / "config"

# Generic contact so no personal details go out in requests.
# Override with the UA_CONTACT environment variable (an Actions secret) if needed.
USER_AGENT = "InterestsDashboard/0.1 ({})".format(
    os.environ.get("UA_CONTACT") or "https://github.com/mr-norris/interests-dashboard"
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def get_json(url: str, *, headers: dict[str, str] | None = None, timeout: int = 20, retries: int = 2) -> Any:
    """GET a URL and parse JSON, retrying briefly on network errors and 429/5xx."""
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        h.update(headers)
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
        if attempt < retries:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GET {url.split('?')[0]} failed: {last}")


def eastside_names() -> dict:
    """Every name and variant in config/eastside.json, squashed to letters and digits, mapped to its neighborhood's name."""
    squash = lambda t: "".join(ch for ch in t.casefold() if ch.isalnum())  # noqa: E731
    return {squash(n): hood["name"] for hood in load_config("eastside.json").get("neighborhoods", [])
            for n in [hood["name"], *hood.get("names", [])]}


def eastside_buttons() -> list[dict]:
    """The page's neighborhood filter buttons, from config/eastside.json: one per neighborhood, labeled with its
    name, except that neighborhoods sharing a 'filter_button' label share one button. Each is
    {"label": ..., "hoods": [neighborhood names]}; the order is the config's (the page sorts by label)."""
    buttons: dict[str, list[str]] = {}
    for hood in load_config("eastside.json").get("neighborhoods", []):
        label = hood.get("filter_button", hood["name"])
        if not isinstance(label, str) or not label.strip():
            raise SystemExit(f"config/eastside.json: {hood['name']} filter_button must be a label, like \"Cypress & Glassell Park\"")
        buttons.setdefault(label.strip(), []).append(hood["name"])
    return [{"label": label, "hoods": hoods} for label, hoods in buttons.items()]


def eastside_hood(raw, names: dict) -> str | None:
    """The Eastside neighborhood a place's 'neighborhood' text names, for the page's neighborhood filter (issue #27);
    None when the place is elsewhere. A sub-area counts as its neighborhood, and so does either half of a name
    with brackets: "Downtown LA (Fashion District)" and "Chinatown" are Downtown LA, "Elysian Valley" is Frogtown."""
    if not isinstance(raw, str):
        return None
    for part in [raw, *raw.replace(")", "(").split("(")]:
        hit = names.get("".join(ch for ch in part.casefold() if ch.isalnum()))
        if hit:
            return hit
    return None


def load_config(name: str) -> Any:
    path = CONFIG_DIR / name
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        raise SystemExit(f"Config file missing: config/{name}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"config/{name} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}")


def venue_jambase_ids(venue: dict) -> list[str]:
    """A venue's 'jambase_id' in config/music-venues.json: one ID, or a list when JamBase has more than one
    entry for the same room (Bigfoot Lodge has two at one address; the owner asked for both, December 3, 2026).
    Empty when none is set. Stops with a clear message on anything that isn't "jambase:<number>"."""
    raw = venue.get("jambase_id")
    if raw is None:
        return []
    out = [raw] if isinstance(raw, str) else raw
    if (not isinstance(out, list) or not out
            or not all(isinstance(x, str) and x.startswith("jambase:") and x[8:].isdigit() for x in out)):
        raise SystemExit(f"config/music-venues.json: {venue.get('name')}: 'jambase_id' must be \"jambase:<number>\" "
                         "or a list of them")
    return list(dict.fromkeys(out))


# What kind of night a show is. This is the one place it's decided (classify_show below); every fetcher that
# writes shows calls it, and the page only reads the answer. Before December 1, 2026 the same rules were spread
# over three fetchers and three places in the page's script.
#   music      a concert or DJ night (the default)
#   comedy     shown only in the comedy sections
#   karaoke, trivia   pop-in activities: Before/After Dinner (Misc.), not Live music
#   bingo      Misc. in Before/After Dinner; still listed in Live music (the owner asked only for karaoke and trivia)
#   wrestling  labeled on the row
#   event      neither music nor comedy (a market, a fair): Misc.
SHOW_KINDS = {"music", "comedy", "trivia", "karaoke", "bingo", "wrestling", "event"}
# A word in the title that settles the kind, checked in this order, as whole words.
TITLE_KINDS = [("karaoke", "karaoke"), ("trivia", "trivia"), ("bingo", "bingo")]


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").casefold()
    return " " + " ".join("".join(ch if ch.isalnum() else " " for ch in s).split()) + " "


def show_kind_rules() -> list[dict]:
    """config/show-kinds.json: hand corrections for a show's kind. Fails the run on a malformed entry."""
    rules = []
    for i, r in enumerate(load_config("show-kinds.json").get("shows", []), 1):
        if not isinstance(r, dict) or not str(r.get("title", "")).strip() or r.get("kind") not in SHOW_KINDS:
            raise SystemExit(f"config/show-kinds.json entry {i}: needs a 'title' and a 'kind' (one of {', '.join(sorted(SHOW_KINDS))})")
        rules.append({"title": _norm(r["title"]), "venue": _norm(r["venue"]) if r.get("venue") else None, "kind": r["kind"]})
    return rules


def show_kind_override(rules: list[dict], title: str, venue: str) -> str | None:
    """The kind a hand correction gives this show, or None."""
    t, v = _norm(title), _norm(venue)
    return next((r["kind"] for r in rules if r["title"] in t and (r["venue"] is None or r["venue"] == v)), None)


def title_kind(title: str) -> str | None:
    """The kind a show's title gives away on its own: karaoke, trivia, bingo or comedy; None when it doesn't say."""
    t = _norm(title)
    return next((kind for word, kind in TITLE_KINDS if f" {word} " in t), "comedy" if " comedy " in t else None)


def classify_show(rules: list[dict], title: str, venue: str, source_kind: str | None = None) -> str:
    """The kind of night a show is: always one of SHOW_KINDS. In order:

    1. a hand correction in config/show-kinds.json (rules from show_kind_rules());
    2. what the source says when it's specific: comedy, wrestling or event (a club's calendar, Eventbrite's
       category, DICE's event type, a tracked act's own kind), or karaoke, trivia or bingo;
    3. a word in the title: karaoke, trivia or bingo, even when the source filed it under music;
    4. "comedy" in the title, when the source gave no kind at all;
    5. otherwise music.
    """
    fixed = show_kind_override(rules, title, venue)
    if fixed:
        return fixed
    if source_kind in SHOW_KINDS and source_kind != "music":
        return source_kind
    said = title_kind(title)
    if said and (said != "comedy" or source_kind is None):
        return said
    return "music"


def run(source: str, fetch: Callable[[], Any]) -> int:
    """Run one fetcher and write data/<source>.json. Never raises; returns an exit code.

    Returns 0 on success and 1 on failure. The workflow treats a failure as a
    warning for that source only, so other fetchers still run.
    """
    path = DATA_DIR / f"{source}.json"
    previous: dict[str, Any] = {}
    if path.exists():
        try:
            previous = json.loads(path.read_text())
        except json.JSONDecodeError:
            previous = {}

    attempt = now_iso()
    try:
        data = fetch()
        out = {"source": source, "fetched_at": attempt, "last_attempt_at": attempt, "error": None, "data": data}
        code = 0
    except SystemExit as e:  # config validation messages
        out = {**previous, "source": source, "last_attempt_at": attempt, "error": str(e)}
        out.setdefault("fetched_at", None)
        out.setdefault("data", None)
        print(f"[{source}] {e}", file=sys.stderr)
        code = 1
    except Exception as e:  # keep last good data
        out = {**previous, "source": source, "last_attempt_at": attempt, "error": f"{type(e).__name__}: {e}"}
        out.setdefault("fetched_at", None)
        out.setdefault("data", None)
        traceback.print_exc()
        code = 1

    DATA_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    status = "ok" if code == 0 else f"FAILED ({out['error']})"
    print(f"[{source}] {status}")
    return code
