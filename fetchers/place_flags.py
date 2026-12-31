"""Places worth a re-check: one GitHub issue for each sign that a place on the owner's lists may have closed.

No outside site is read here. The one sign so far is a closing story in the Eater LA or L.A. TACO feed that names a place on
the Restaurants, Drinks or Quick Bites lists (`closings` in data/restaurants.json, written by restaurants.py).

  - One issue per story, labeled "place-check", opened once. The owner closes it when he has looked; a closed
    issue is never reopened or repeated, so closing it is how a false alarm is dismissed.
  - Nothing is paused or removed by a job. The issue says which file to edit.
  - The page shows nothing about it.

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

LABEL = "place-check"
MARK = re.compile(r"<!-- place-check: (\S+) -->")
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


def reported(bodies: list[str]) -> set[str]:
    """The stories that already have an issue, open or closed."""
    return {m.group(1) for b in bodies for m in MARK.finditer(b or "")}


def gh(*args: str, stdin: str | None = None) -> str:
    done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:2])}: {done.stderr.strip()}")
    return done.stdout


def main() -> int:
    dry = "--dry-run" in sys.argv
    try:
        data = json.loads((DATA_DIR / "restaurants.json").read_text()).get("data") or {}
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"[place_flags] can't read data/restaurants.json: {e}", file=sys.stderr)
        return 1
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "").strip()  # so GitHub emails the repository's owner
    wanted = flags(data, mention=f"@{owner}" if owner else "")
    if not wanted:
        print("[place_flags] no closing story names a listed place")
        return 0
    if dry:
        for w in wanted:
            print(f"--- would open (unless already reported): {w['title']}\n{w['body']}\n")
        return 0
    gh("label", "create", LABEL, "--color", "FBCA04", "--description", "A sign that a listed place may have closed", "--force")
    have = reported([i.get("body") or "" for i in json.loads(
        gh("issue", "list", "--label", LABEL, "--state", "all", "--limit", "500", "--json", "body"))])
    for w in wanted:
        if w["key"] in have:
            print(f"[place_flags] already reported: {w['title']}")
            continue
        print("[place_flags] opened", gh("issue", "create", "--title", w["title"], "--label", LABEL, "--body-file", "-",
                                         stdin=w["body"]).strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
