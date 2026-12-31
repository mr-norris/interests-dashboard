"""GitHub issues from the restaurant headlines: one for each new place covered in the owner's neighborhoods, and
one for each sign that a place on his lists may have closed.

No outside site is read here; the stories are in data/restaurants.json, written by restaurants.py.

  - "new-place": an Eastside story about a place that isn't on the Restaurants, Drinks or Quick Bites lists
    (`leads` in date_night.py; the page's "not on your list yet" shows the newest five). At most 10 a run, so a
    feed gone wrong can't open a flood; the rest follow the next night.
  - "place-check": a closing story that names a place on those lists (`closings` in the data).

  - One issue per story, opened once. The owner closes it when he has looked; a closed
    issue is never reopened or repeated, so closing it is how a false alarm is dismissed.
  - Nothing is added, paused or removed by a job. The page shows nothing about the issues.
  - Two publications covering the same new place open two issues: a headline alone doesn't say they match.

Run by the daily workflow after the data commit:

    python fetchers/place_flags.py            # open the missing issues (needs gh and GH_TOKEN)
    python fetchers/place_flags.py --dry-run  # print what would be opened
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys

from common import DATA_DIR
from date_night import leads, load_candidates

LABEL = "place-check"
LEAD_LABEL = "new-place"
MAX_LEADS = 10
MARK = re.compile(r"<!-- (?:place-check|new-place): (\S+) -->")
FILES = {"Restaurants": "config/date-night-candidates.json", "Drinks": "config/drinks.json",
         "Quick Bites": "config/quick-bites.json"}


def one_line(text: str) -> str:
    """A headline made safe to put inside a Markdown link: one line, no brackets or mentions."""
    return re.sub(r"\s+", " ", str(text)).replace("[", "(").replace("]", ")").replace("@", "＠").strip()


def issue_for(closing: dict, mention: str = "") -> dict:
    """The title and body of the issue for one closing story."""
    places = closing.get("places") or []
    names = [one_line(p["name"]) for p in places]
    title = f"Re-check: {', '.join(names)} ({closing.get('source', 'Eater LA')} closing story)"
    rows = []
    for p in places:
        files = ", ".join(f"{label} (`{FILES.get(label, 'config/')}`)" for label in p.get("lists") or [])
        hood = f", {one_line(p['neighborhood'])}" if p.get("neighborhood") else ""
        rows.append(f"- **{one_line(p['name'])}**{hood}: on {files}")
    body = "\n".join([
        f"{closing.get('source', 'Eater LA')} published a closing story that names a place on the lists:",
        "",
        f"[{one_line(closing['title'])}]({closing['link']}) ({closing['published'][:10]})",
        "",
        *rows,
        "",
        "**This is a name matched in the story's headline or web address, nothing more.** The story may be about another place with the "
        "same name, one location of several, or a temporary closure. Nothing has been paused or removed.",
        "",
        "- If the place has closed: add `\"paused\": true` to its entry in the file above (or remove the entry), "
        "then close this issue.",
        "- If it hasn't: close this issue. It won't be opened again for this story.",
        "",
        f"<!-- place-check: {closing['link']} -->",
        *([f"cc {mention}"] if mention else []),
    ])
    return {"key": closing["link"], "title": title[:240], "body": body}


def flags(data: dict, mention: str = "") -> list[dict]:
    """An issue for every closing story in the feed job's data that names at least one place."""
    return [issue_for(c, mention) for c in data.get("closings") or [] if c.get("places") and c.get("link")]


def lead_issue(lead: dict, mention: str = "") -> dict:
    """The title and body of the issue for one story about a place that isn't on the lists."""
    source, headline, hoods = lead.get("source", "Eater LA"), one_line(lead["title"]), ", ".join(lead["eastside"])
    body = "\n".join([
        f"{source} covered a place in {hoods} that doesn't seem to be on the lists:",
        "",
        f"[{headline}]({lead['link']}) ({lead['published'][:10]})",
        "",
        "**Matched on the headline, web address and tags alone.** It may be an older place, one already listed that the headline doesn't name, "
        "or not a place to eat at all. Nothing has been added.",
        "",
        "- To add it: comment with the list it belongs on (Restaurants, Drinks or Quick Bites). It still has to be "
        "looked up and added; no job does that.",
        "- To pass: close this issue. It won't be opened again for this story.",
        "",
        f"<!-- new-place: {lead['link']} -->",
        *([f"cc {mention}"] if mention else []),
    ])
    return {"key": lead["link"], "title": f"New place? {headline} ({hoods}; {source})"[:240], "body": body}


def new_leads() -> list[dict]:
    """The stories about places that aren't on the lists. A list that fails its check stops only these."""
    try:
        return leads(load_candidates()[0])
    except SystemExit as e:
        print(f"[place_flags] no new-place issues this run: {e}", file=sys.stderr)
        return []


def reported(bodies: list[str]) -> set[str]:
    """The stories that already have an issue, open or closed."""
    return {m.group(1) for b in bodies for m in MARK.finditer(b or "")}


def gh(*args: str, stdin: str | None = None) -> str:
    done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:2])}: {done.stderr.strip()}")
    return done.stdout


def open_issues(label: str, color: str, about: str, wanted: list[dict], most: int | None) -> None:
    gh("label", "create", label, "--color", color, "--description", about, "--force")
    have = reported([i.get("body") or "" for i in json.loads(
        gh("issue", "list", "--label", label, "--state", "all", "--limit", "1000", "--json", "body"))])
    todo = [w for w in wanted if w["key"] not in have]
    print(f"[place_flags] {label}: {len(wanted)} stories, {len(todo)} not reported yet")
    for w in todo[:most]:
        print("[place_flags] opened", gh("issue", "create", "--title", w["title"], "--label", label, "--body-file", "-",
                                         stdin=w["body"]).strip())


def main() -> int:
    dry = "--dry-run" in sys.argv
    try:
        data = json.loads((DATA_DIR / "restaurants.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"[place_flags] can't read data/restaurants.json: {e}", file=sys.stderr)
        return 1
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "").strip()  # so GitHub emails the repository's owner
    mention = f"@{owner}" if owner else ""
    ok = True
    for label, color, about, wanted, most in (
        (LABEL, "FBCA04", "A sign that a listed place may have closed", flags(data, mention), None),
        (LEAD_LABEL, "0E8A16", "A place in the news that isn't on the lists", [lead_issue(x, mention) for x in new_leads()], MAX_LEADS),
    ):
        if not wanted:
            print(f"[place_flags] {label}: nothing to report")
            continue
        if dry:
            for w in wanted:
                print(f"--- would open (unless already reported): {w['title']}\n{w['body']}\n")
            continue
        try:
            open_issues(label, color, about, wanted, most)
        except RuntimeError as e:  # one kind failing leaves the other alone
            print(f"[place_flags] {label}: {e}", file=sys.stderr)
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
