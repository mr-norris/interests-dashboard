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

import html
import json
import os
import re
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


MAX_AHEAD_DAYS = 60


def ahead_days(cfg: dict, window: int, name: str) -> int:
    """How far ahead a section's job keeps what it finds, for the page's date menu: 'ahead_days' in the section's
    config file, a whole number of days from its 'window_days' (what the page lists before a date is chosen) to
    MAX_AHEAD_DAYS. Without it the job keeps only the window, as it did before the menu."""
    if not isinstance(cfg, dict) or "ahead_days" not in cfg:
        return window
    days = cfg["ahead_days"]
    if not isinstance(days, int) or isinstance(days, bool) or not window <= days <= MAX_AHEAD_DAYS:
        raise SystemExit(f"config/{name}: 'ahead_days' should be a whole number of days from {window} "
                         f"('window_days') to {MAX_AHEAD_DAYS}; 30 is about a month")
    return days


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
#   talk       a lecture, artist talk, author reading, panel or conversation: Before/After Dinner (Talks), not
#              Live music. Never guessed from a title ("talk" and "reading" turn up in band names): it comes
#              from the source (a talks series, a hand entry) or a hand correction. (Issue #56.)
SHOW_KINDS = {"music", "comedy", "trivia", "karaoke", "bingo", "wrestling", "event", "talk"}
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
    2. what the source says when it's specific: comedy, wrestling, event or talk (a club's calendar,
       Eventbrite's category, DICE's event type, a tracked act's own kind, a hand entry), or karaoke, trivia or
       bingo;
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



# ---------- reading a site's page ----------

# What the last get_page call got back, for a reader's own error when a page arrives but holds nothing it expects.
last_page = ""


def describe_response(status: int, ctype: str | None, body: bytes) -> str:
    """One line saying what a site sent: status, type, size and how it starts (never more than 80 characters of it)."""
    start = re.sub(r"\s+", " ", body[:80].decode("utf-8", "replace")).strip()
    # A holding page (a bot check, a maintenance notice) says what it is in its title, which is past the first 80 bytes.
    m = re.search(r"<title[^>]*>(.*?)</title>", body[:20000].decode("utf-8", "replace"), re.S | re.I)
    title = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()[:60] if m else ""
    return f"HTTP {status}, {ctype or 'no content type'}, {len(body)} bytes, titled {title!r}, starts {start!r}" if title else \
        f"HTTP {status}, {ctype or 'no content type'}, {len(body)} bytes, starts {start!r}"


def get_page(url: str, accept: str = "text/html") -> str:
    """A site's page as text, asked for once with the dashboard's User-Agent. An answer other than a plain 200
    is not the page (HTTP 202 with a few bytes is a bot check's holding page), so it raises and says what came
    back. Nothing here retries or answers a check: when a site refuses the job, the reader fails and keeps its
    last good rows."""
    global last_page
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=30) as resp:
        status, ctype, body = resp.status, resp.headers.get("Content-Type"), resp.read()
    last_page = describe_response(status, ctype, body)
    if status != 200:
        raise ValueError(f"the site didn't send the page: {last_page}")
    return body.decode("utf-8", "replace")


def empty_page_note() -> str:
    """Appended to a reader's "nothing found" error: what the page that held nothing looked like."""
    return f" (got {last_page})" if last_page else ""


# ---------- whether a show bills a tracked artist ----------
#
# A name counts only as its own billed act: at the start or end of a title or next to a separator, with only
# filler such as "all night long" or "(DJ set)" in between. "Pink Fuzz" is not Fuzz, "Molly Santana" is not
# Santana, "Boris Brejcha" is not Boris. Used by every source of shows: jambase.py, live_music.py (hand-entered
# shows, venue calendars, JamBase) and nineteen_hz.py.

# Punctuation that separates billed acts. A hyphen counts only with a space on each side, so "El-P" stays whole.
SEPARATOR = re.compile(r"[,:;/|()\[\]{}+&•·–—]|\s-\s")
# Words that separate billed acts.
CONNECTIVES = {"b2b", "b3b", "with", "w", "x", "vs", "and", "feat", "featuring", "ft", "presents", "present", "meets", "plus"}
# Words allowed between a name and the nearest separator. "dj" is not a left filler: "DJ Boris" isn't Boris.
LEFT_FILLER = {"an", "evening", "night", "special", "guest", "guests", "live", "headliner"}
RIGHT_FILLER = {"all", "night", "long", "live", "dj", "set", "sets", "extended", "hybrid", "open", "to", "close",
                "friends", "residency", "tour", "show", "solo", "band", "album", "release", "party", "hr", "hour",
                "hours", "la", "debut", "sunset", "sunrise", "only", "performance"}


def fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").casefold()


def tokens(s: str) -> tuple[list[str], list[bool]]:
    """A title's words (letters and digits only) and, for each word, whether a separator comes before it."""
    words, sep_before, last = [], [], 0
    text = fold(s)
    for m in re.finditer(r"[a-z0-9]+", text):
        words.append(m.group(0))
        sep_before.append(not sep_before or bool(SEPARATOR.search(text[last:m.start()])))
        last = m.end()
    return words, sep_before


def name_words(name: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", fold(name))


def billed(title: str, name: str) -> bool | None:
    """True when `name` is billed as its own act in `title`; None when it appears but only inside a longer
    name ("Boris Brejcha" for Boris); False when it doesn't appear at all. "&", "+" and "and" inside a name
    are interchangeable ("King Gizzard and the Lizard Wizard")."""
    joined = re.sub(r"\s*[&+]\s*", " and ", name)
    results = {_billed(title, n) for n in {name, joined, re.sub(r"(?i)\band\b", " ", joined)}}
    return True if True in results else (None if None in results else False)


def _billed(title: str, name: str) -> bool | None:
    words, sep_before = tokens(title)
    want = name_words(name)
    if not want:
        return False
    found = False
    for i in range(len(words) - len(want) + 1):
        if words[i:i + len(want)] != want:
            continue
        found = True
        j = i + len(want)
        k, left = i - 1, None
        while left is None:
            if k < 0 or sep_before[k + 1] or words[k] in CONNECTIVES:
                left = True
            elif words[k] in LEFT_FILLER:
                k -= 1
            else:
                left = False
        k, right = j, None
        while right is None:
            if k >= len(words) or sep_before[k] or words[k] in CONNECTIVES:
                right = True
            elif words[k] in RIGHT_FILLER or words[k].isdigit():
                k += 1
            else:
                right = False
        if left and right:
            return True
    return None if found else False


def _whole(text: str, name: str) -> bool:
    return f" {' '.join(name_words(name))} " in f" {' '.join(name_words(text))} "


def billed_artists(title: str, performers: list[str], artists: list[dict]) -> tuple[list[str], list[str]]:
    """The tracked artists a show bills, then those whose name is there only as part of a longer name (not
    counted; for the job output). `artists` is the list in config/live-artists.json.

      - An artist's name or one of its `also` names must be billed as its own act (`billed`) in the title or in
        one of the performers.
      - An entry with `match_title` is a night or series, not an act ("LA Dead Night"), so its names count
        wherever they appear as whole words.
      - A title or performer saying "tribute" is left out: a tribute act isn't the artist.
    """
    texts = [t for t in [title, *performers] if t and not _whole(t, "tribute")]
    hits, near = [], []
    for a in artists:
        names = [a["name"], *a.get("also", [])]
        if a.get("match_title"):
            results = {True if _whole(t, n) else False for t in texts for n in names}
        else:
            results = {billed(t, n) for t in texts for n in names}
        if True in results:
            hits.append(a["name"])
        elif None in results:
            near.append(a["name"])
    return sorted(set(hits)), sorted(set(near))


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
