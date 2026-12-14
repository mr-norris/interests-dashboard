"""Summary of what a pull request changes in config/, for the owner to read before merging.

The owner's other agent (Muse) adds shows and galleries by pull request, and the owner reviews each one
because everything merged is public. This writes the review aid: per config file, which entries were
added, removed or changed; whether each changed file still passes its job's own check; and a few things
worth a second look (removed entries, files outside config/, an email address, wording about how
something was found; a new gallery with no address or neighborhood, or a new art event that ends up with
no neighborhood).

It runs in .github/workflows/config-check.yml from the copy of this script on main, never from the pull
request's own code. It reads both versions of each file with `git show`, makes no outside request, and
needs nothing but the standard library.

    python fetchers/pr_summary.py --head <ref> [--base <ref>] [--out summary.md]

Exit code 1 when a changed config file isn't valid JSON or fails its check; 0 otherwise.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = "<!-- config-summary -->"
MAX_ROWS = 25

# The job that checks each hand-kept file, and the name it goes by on the page.
VALIDATORS = {
    "comedy.py": ("Comedy links", {"config/comedy-venues.json"}),
    "art.py": ("Art", {"config/galleries.json"}),
    "date_night.py": ("Restaurants", {"config/date-night-candidates.json", "config/eastside.json"}),
    "drinks.py": ("Drinks", {"config/drinks.json", "config/eastside.json"}),
    "quick_bites.py": ("Quick Bites", {"config/quick-bites.json", "config/eastside.json"}),
    "live_music.py": ("Live music", {"config/music-shows.json", "config/music-venues.json",
                                     "config/live-artists.json", "config/show-kinds.json",
                                     "config/la-county.json"}),
    "easter_egg.py": ("Easter egg", {"config/easter-egg.json"}),
}

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Muse's guide: describe a source by what it is, never by how it was found or who follows whom.
HOW_FOUND = re.compile(r"(?i)\b(follow(?:s|ed|ing|ers?)?|liked|likes|dm(?:s|'?d)?|saved posts?|(?:my|his|the owner'?s) feed)\b")


# ---------- comparing two versions of a list ----------

def ident(item) -> str:
    """A name for one entry that stays the same when its details are edited."""
    if not isinstance(item, dict):
        return str(item)
    for key in ("name", "word"):
        if item.get(key):
            return str(item[key])
    when = item.get("date") or (f"every {item['weekly']}" if item.get("weekly") else None)
    parts = [item.get("title"), item.get("venue") or item.get("gallery"), when]
    return " · ".join(str(p) for p in parts if p) or json.dumps(item, sort_keys=True)[:80]


def keyed(items: list) -> dict:
    out: dict = {}
    for item in items:
        key, n = ident(item), 2
        while key in out:  # the same entry listed twice: keep both
            key, n = f"{ident(item)} ({n})", n + 1
        out[key] = item
    return out


def diff_items(old: list, new: list) -> dict:
    """{'added': [(name, item)], 'removed': [(name, item)], 'changed': [(name, [fields], old, new)]}."""
    a, b = keyed(old), keyed(new)
    changed = []
    for key in b:
        if key in a and a[key] != b[key]:
            before, after = a[key], b[key]
            if isinstance(before, dict) and isinstance(after, dict):
                fields = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
            else:
                fields = []
            changed.append((key, fields, before, after))
    return {
        "added": [(k, b[k]) for k in b if k not in a],
        "removed": [(k, a[k]) for k in a if k not in b],
        "changed": changed,
    }


def diff_file(old: dict | list | None, new: dict | list | None) -> dict:
    """Per top-level list, the entries added, removed and changed; plus other top-level keys that changed."""
    old = old if isinstance(old, dict) else ({"entries": old} if isinstance(old, list) else {})
    new = new if isinstance(new, dict) else ({"entries": new} if isinstance(new, list) else {})
    lists, settings = {}, []
    for key in list(dict.fromkeys([*old, *new])):
        before, after = old.get(key), new.get(key)
        if before == after:
            continue
        if isinstance(before if before is not None else [], list) and isinstance(after if after is not None else [], list):
            lists[key] = diff_items(before or [], after or [])
        else:
            settings.append(key)
    return {"lists": lists, "settings": settings}


# ---------- things worth a second look ----------

def strings(value, path=""):
    """Every string inside a value, with where it sits ("note", "performers")."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from strings(v, k if not path else f"{path}.{k}")
    elif isinstance(value, list):
        for v in value:
            yield from strings(v, path)


def private_flags(where: str, value) -> list[str]:
    """Places to look, never the text itself: the summary is posted in public."""
    flags = []
    for field, text in strings(value):
        spot = f"{where}, field `{field}`" if field else where
        if EMAIL.search(text):
            flags.append(f"An email address in {spot}.")
        if field != "muse" and HOW_FOUND.search(text) and "instagram.com" not in text.lower():
            flags.append(f"Wording about how something was found, or who follows whom, in {spot}.")
    return flags


def gallery_flags(path: str, d: dict, after) -> list[str]:
    """New galleries missing an address or neighborhood, and new art events left with no neighborhood (its
    own, or its gallery's). The page files art by neighborhood, so each new one needs it (MUSE.md, job 4).
    Also any change to the owner's watched artists ('artists'), which Muse doesn't edit."""
    if path != "config/galleries.json" or not isinstance(after, dict):
        return []
    flags = []
    watched = d["lists"].get("artists", {})
    if any(watched.get(k) for k in ("added", "removed", "changed")):
        flags.append("The watched artists list (`artists`) changed. The owner keeps that list, so he merges this one.")
    for key, item in d["lists"].get("galleries", {}).get("added", []):
        missing = [f for f in ("address", "neighborhood") if not (isinstance(item, dict) and item.get(f))]
        if missing:
            flags.append(f"New gallery \"{md(key)}\" has no {' or '.join(missing)}. Both come from the gallery's own site.")
    hoods = {str(g.get("name", "")).casefold(): g.get("neighborhood")
             for g in after.get("galleries") or [] if isinstance(g, dict)}
    for key, item in d["lists"].get("events", {}).get("added", []):
        if isinstance(item, dict) and not item.get("neighborhood") and not hoods.get(str(item.get("gallery", "")).casefold()):
            flags.append(f"New art event \"{md(key)}\" has no neighborhood: its gallery has none, so set one on the event.")
    return flags


# ---------- writing it up ----------

def md(text) -> str:
    """Plain text safe to show in a GitHub comment: no markup, no links, and no @mention that would notify someone."""
    s = re.sub(r"\s+", " ", str(text)).strip()
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"([\\`*_\[\]()#|~])", r"\\\1", s)
    return s.replace("@", "&#64;")  # after the escaping above, which would break the entity's "#"


def describe(item) -> str:
    """The few details that tell the owner what an entry is."""
    if not isinstance(item, dict):
        return ""
    bits = []
    if item.get("time"):
        bits.append(str(item["time"]))
    if item.get("ends"):
        bits.append(f"until {item['ends']}")
    for key in ("neighborhood", "kind", "cover", "muse"):
        if item.get(key):
            bits.append(str(item[key]))
    return ", ".join(bits)


def short(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "…"


def rows(lines: list[str]) -> list[str]:
    if len(lines) <= MAX_ROWS:
        return lines
    return lines[:MAX_ROWS] + [f"  - …and {len(lines) - MAX_ROWS} more"]


def render(files: dict, checks: list, other_files: list[str], unparsed: list[str], flags: list[str]) -> str:
    """The comment. `files` maps a config path to diff_file()'s result; `checks` is [(label, ok, message)]."""
    out = [MARKER, "### What this pull request changes in `config/`", ""]
    removed_total = 0
    if not files and not unparsed:
        out += ["No entries were added, removed or changed.", ""]
    for path, d in files.items():
        for name, part in d["lists"].items():
            a, r, c = part["added"], part["removed"], part["changed"]
            removed_total += len(r)
            out.append(f"**`{path}`, {md(name)}:** {len(a)} added, {len(r)} removed, {len(c)} changed")
            out += rows([f"- Added: {md(k)}" + (f" ({md(describe(v))})" if describe(v) else "") for k, v in a])
            out += rows([f"- **Removed:** {md(k)}" for k, _ in r])
            for key, fields, before, after in c[:MAX_ROWS]:
                detail = []
                for f in fields:
                    if f in ("note", "audit", "checked", "ticketing"):
                        detail.append(md(f))
                    else:
                        old_v = before.get(f) if isinstance(before, dict) else None
                        new_v = after.get(f) if isinstance(after, dict) else None
                        detail.append(f"{md(f)}: {md(short(old_v)) if old_v is not None else 'none'} → "
                                      f"{md(short(new_v)) if new_v is not None else 'none'}")
                out.append(f"- Changed: {md(key)}" + (f" ({'; '.join(detail)})" if detail else ""))
            if len(c) > MAX_ROWS:
                out.append(f"  - …and {len(c) - MAX_ROWS} more")
            out.append("")
        if d["settings"]:
            out += [f"**`{path}`:** also changed " + ", ".join(f"`{md(s)}`" for s in d["settings"]), ""]

    out.append("**Checks**")
    for path in unparsed:
        out.append(f"- **Failed:** `{path}` isn't valid JSON, so nothing in it could be read.")
    for label, ok, message in checks:
        out.append(f"- {md(label)}: passes its check" if ok else f"- **Failed:** {md(label)}: {md(message)}")
    if not checks and not unparsed:
        out.append("- None of the changed files has a check that runs here.")
    out.append("")

    look = []
    if removed_total:
        look.append(f"{removed_total} {'entry was' if removed_total == 1 else 'entries were'} removed (listed above). "
                    "Muse is asked to add to the lists, and to remove an entry only when it's wrong, cancelled or over.")
    if other_files:
        look.append("Files outside `config/` are changed too: " + ", ".join(f"`{md(f)}`" for f in other_files[:15])
                    + (f" and {len(other_files) - 15} more" if len(other_files) > 15 else "") + ".")
    look += flags
    out.append("**Worth a look before merging**")
    out += [f"- {x}" for x in look] or ["- Nothing flagged. This is a quick scan for removed entries, stray files, "
                                        "email addresses, a few phrases and art entries with no neighborhood; "
                                        "it doesn't replace reading the diff."]
    out += ["", "_Merging rebuilds the page within a few minutes._"]
    text = "\n".join(out) + "\n"
    return text if len(text) < 60000 else text[:60000] + "\n\n…(cut short)\n"


# ---------- reading the two versions and running the checks ----------

def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def show(ref: str, path: str) -> str | None:
    done = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else None


def run_checks(head: str, changed: set[str]) -> list:
    """Run each job whose config file changed, against main's code and data and the config main would hold
    after the merge. Works in a throwaway copy, so nothing here is written to the repository."""
    wanted = [(script, label) for script, (label, paths) in VALIDATORS.items() if paths & changed]
    if not wanted:
        return []
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(ROOT / "fetchers", work / "fetchers")
        shutil.copytree(ROOT / "data", work / "data")
        # main's config with only the pull request's changed files laid over it: what main would hold after
        # the merge. (A branch cut from an older main may lack config files added since.)
        shutil.copytree(ROOT / "config", work / "config")
        for path in sorted(changed):
            text = show(head, path)
            if text is None:
                (work / path).unlink(missing_ok=True)
            else:
                (work / path).write_text(text)
        for script, label in wanted:
            done = subprocess.run([sys.executable, script], cwd=work / "fetchers", capture_output=True, text=True,
                                  env={**os.environ, "JAMBASE_API_KEY": "", "EVENTBRITE_TOKEN": ""})
            lines = [ln for ln in done.stderr.strip().splitlines() if ln.strip()]
            failed = re.search(r"FAILED \((.*)\)\s*$", done.stderr.strip(), re.S)
            message = (failed.group(1) if failed else lines[-1] if lines else "it stopped without a message")
            message = re.sub(r"^\[[a-z_]+\]\s*", "", message)
            results.append((label, done.returncode == 0, message))
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--head", required=True, help="the pull request's commit")
    ap.add_argument("--base", default="HEAD", help="the branch it would merge into (default: what's checked out)")
    ap.add_argument("--out", default="-")
    args = ap.parse_args()

    start = git("merge-base", args.base, args.head).strip()
    names = [n for n in git("diff", "--name-only", start, args.head).splitlines() if n]
    config = sorted(n for n in names if n.startswith("config/") and n.endswith(".json"))
    other = sorted(n for n in names if n not in config)

    files, unparsed, flags = {}, [], []
    for path in config:
        before_text, after_text = show(start, path), show(args.head, path)
        try:
            before = json.loads(before_text) if before_text else None
        except json.JSONDecodeError:
            before = None
        if after_text is None:
            flags.append(f"`{path}` is deleted.")
            continue
        try:
            after = json.loads(after_text)
        except json.JSONDecodeError:
            unparsed.append(path)
            continue
        d = diff_file(before, after)
        if d["lists"] or d["settings"]:
            files[path] = d
        flags += gallery_flags(path, d, after)
        for name, part in d["lists"].items():
            for key, item in part["added"]:
                flags += private_flags(f"`{path}`, new entry \"{md(key)}\"", item)
            for key, fields, _, after_item in part["changed"]:
                touched = {f: after_item.get(f) for f in fields} if isinstance(after_item, dict) else after_item
                flags += private_flags(f"`{path}`, changed entry \"{md(key)}\"", touched)
    for label, text in (("title", os.environ.get("PR_TITLE", "")), ("description", os.environ.get("PR_BODY", ""))):
        flags += private_flags(f"the pull request's {label}", text)

    checks = run_checks(args.head, set(config) - set(unparsed))
    text = render(files, checks, other, unparsed, list(dict.fromkeys(flags)))
    if args.out == "-":
        sys.stdout.write(text)
    else:
        Path(args.out).write_text(text)
    return 1 if unparsed or any(not ok for _, ok, _ in checks) else 0


if __name__ == "__main__":
    sys.exit(main())
