"""Remove past entries from the two hand-kept lists that Muse and the owner add to.

config/music-shows.json and config/galleries.json only ever grew: a one-off show or an art event stayed in
the file after its date. The page never showed them (live_music.py and art.py drop anything past), but the
files got longer to hand-edit and for Muse to add to. The owner asked for this cleanup on December 2, 2026.

Once a week (the day in config/cleanup.json), the daily run removes:

  - from config/music-shows.json: one-off shows whose 'date' is more than `keep_days` ago;
  - from config/galleries.json: events whose last day ('ends', or 'date' when there is no 'ends') is more
    than `keep_days` ago.

Left alone: weekly nights (even one whose 'ends' has passed), the galleries themselves, exhibitions with no
'ends' (their closing day isn't known), and any entry whose date can't be read. Those that look finished are
listed in the job output for the owner.

The files are edited as text: each removed entry is cut out and every other character stays as written, so
hand formatting survives. Before writing, the result is parsed and compared with what was meant; on any
difference nothing is written. Removed entries stay in the git history. No outside calls.

    python3 fetchers/cleanup.py             # only on the configured weekday
    python3 fetchers/cleanup.py --any-day   # now, whatever the day
    python3 fetchers/cleanup.py --dry-run   # say what would go; write nothing
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timedelta
from typing import Callable
from zoneinfo import ZoneInfo

from common import CONFIG_DIR, load_config

LA = ZoneInfo("America/Los_Angeles")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_WS = re.compile(r"\s*")


def settings() -> tuple[int, str]:
    cfg = load_config("cleanup.json")
    keep, weekday = cfg.get("keep_days"), cfg.get("weekday")
    if not isinstance(keep, int) or isinstance(keep, bool) or not 1 <= keep <= 365:
        raise SystemExit("config/cleanup.json: 'keep_days' must be a whole number from 1 to 365")
    if weekday not in DAYS:
        raise SystemExit(f"config/cleanup.json: 'weekday' must be one of {', '.join(DAYS)}")
    return keep, weekday


def day(value) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def past_shows(shows: list, cutoff: date) -> tuple[list[int], list[str]]:
    """Which entries of music-shows.json to remove, and notes on finished ones that are left alone."""
    drop, notes = [], []
    for i, s in enumerate(shows):
        if not isinstance(s, dict):
            continue
        if s.get("weekly"):
            ends = day(s.get("ends"))
            if ends and ends < cutoff:
                notes.append(f"weekly night ended {ends}, left for the owner: {s.get('title')} at {s.get('venue')}")
            continue
        when = day(s.get("date"))
        if when and when < cutoff:
            drop.append(i)
    return drop, notes


def past_events(events: list, cutoff: date) -> tuple[list[int], list[str]]:
    """Which events of galleries.json to remove, and notes on finished ones that are left alone."""
    drop, notes = [], []
    for i, e in enumerate(events):
        if not isinstance(e, dict):
            continue
        start, ends = day(e.get("date")), day(e.get("ends"))
        if e.get("ends") and not ends:
            continue  # an 'ends' that can't be read: art.py reports it
        if not ends and (e.get("kind") or "event") == "exhibition":
            if start and start < cutoff:
                notes.append(f"exhibition with no 'ends', left for the owner: {e.get('title')} at {e.get('gallery')} (opened {start})")
            continue
        last = ends or start
        if last and last < cutoff:
            drop.append(i)
    return drop, notes


def array_spans(text: str, key: str) -> tuple[int, int, list[tuple[int, int]]]:
    """Where the top-level list `key` sits in a JSON file's text: the positions of its "[" and "]" and the
    (start, end) of each element as written."""
    dec = json.JSONDecoder()

    def skip(i: int) -> int:
        return _WS.match(text, i).end()

    i = skip(0)
    if text[i:i + 1] != "{":
        raise ValueError("the file isn't a JSON object")
    i = skip(i + 1)
    while text[i:i + 1] != "}":
        name, i = dec.raw_decode(text, i)
        i = skip(i)
        if text[i:i + 1] != ":":
            raise ValueError("expected ':'")
        i = skip(i + 1)
        if name == key:
            if text[i:i + 1] != "[":
                raise ValueError(f"'{key}' isn't a list")
            opening, spans = i, []
            i = skip(i + 1)
            while text[i:i + 1] != "]":
                _, end = dec.raw_decode(text, i)
                spans.append((i, end))
                i = skip(end)
                if text[i:i + 1] == ",":
                    i = skip(i + 1)
            return opening, i, spans
        _, i = dec.raw_decode(text, i)
        i = skip(i)
        if text[i:i + 1] == ",":
            i = skip(i + 1)
    raise ValueError(f"no '{key}' list in the file")


def remove_elements(text: str, key: str, drop: list[int]) -> str:
    """`text` with the elements of the top-level list `key` at the positions in `drop` cut out. Nothing else
    changes: each kept element keeps the comma and spacing that came before it."""
    gone = set(drop)
    if not gone:
        return text
    opening, closing, spans = array_spans(text, key)
    keep = [n for n in range(len(spans)) if n not in gone]
    if not keep:
        return text[:opening] + "[]" + text[closing + 1:]
    first = keep[0]
    body = text[spans[first][0]:spans[first][1]]
    for n in keep[1:]:
        body += text[spans[n - 1][1]:spans[n][0]] + text[spans[n][0]:spans[n][1]]
    return text[:spans[0][0]] + body + text[spans[-1][1]:]


def clean(text: str, key: str, pick: Callable[[list, date], tuple[list[int], list[str]]], cutoff: date) -> tuple[str, list[dict], list[str]]:
    """The cleaned text of one file, the entries removed, and notes. Raises ValueError rather than return
    text that doesn't parse to exactly the original minus those entries."""
    data = json.loads(text)
    items = data.get(key)
    if not isinstance(items, list):
        raise ValueError(f"no '{key}' list in the file")
    drop, notes = pick(items, cutoff)
    new = remove_elements(text, key, drop)
    expected = {**data, key: [x for n, x in enumerate(items) if n not in set(drop)]}
    if json.loads(new) != expected:
        raise ValueError("the edited text doesn't match the intended result; nothing written")
    return new, [items[n] for n in drop], notes


FILES = [
    ("music-shows.json", "shows", past_shows, lambda s: f"{s.get('date')}  {s.get('title')} at {s.get('venue')}"),
    ("galleries.json", "events", past_events, lambda e: f"{e.get('ends') or e.get('date')}  {e.get('title')} at {e.get('gallery')}"),
]


def main(argv: list[str]) -> int:
    dry_run, any_day = "--dry-run" in argv, "--any-day" in argv
    keep_days, weekday = settings()
    today = datetime.now(LA).date()
    if not (dry_run or any_day) and DAYS[today.weekday()] != weekday:
        print(f"[cleanup] runs on {weekday}s; today is {DAYS[today.weekday()]}. Nothing to do.", file=sys.stderr)
        return 0
    cutoff = today - timedelta(days=keep_days)
    code = 0
    for name, key, pick, label in FILES:
        path = CONFIG_DIR / name
        try:
            with open(path, encoding="utf-8", newline="") as f:  # newline="" keeps the file's own line endings
                text = f.read()
            new, removed, notes = clean(text, key, pick, cutoff)
        except (OSError, ValueError) as e:  # a JSON error is a ValueError too
            print(f"[cleanup] config/{name}: {type(e).__name__}: {e}; left as it is", file=sys.stderr)
            code = 1
            continue
        verb = "would remove" if dry_run else "removed"
        print(f"[cleanup] config/{name}: {verb} {len(removed)} entries that ended before {cutoff}", file=sys.stderr)
        for r in removed:
            print(f"[cleanup]   {label(r)}", file=sys.stderr)
        for n in notes:
            print(f"[cleanup]   {n}", file=sys.stderr)
        if removed and not dry_run:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
