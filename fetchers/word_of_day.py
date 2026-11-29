"""Word of the day: one English word and one Mexican Spanish word.

English: Wiktionary's Word of the Day feed (freely licensed, CC BY-SA 4.0, attribution on the page).
  Merriam-Webster's feed was the first choice but its terms of use (checked November 28, 2026)
  forbid republishing its content and automated collection, so it is not used.

Mexican Spanish: picked from config/palabras-mx.json by date, in Los Angeles time. Each pass through
  the list is shuffled with a fixed seed, so no word repeats until the list is used up. Editing the
  list changes the order from that day on.

Run daily. Writes data/word_of_day.json with a few days ahead, so the page has the right word
even if a scheduled run is late.
"""

from __future__ import annotations

import html
import random
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

from common import USER_AGENT, load_config, run

LA = ZoneInfo("America/Los_Angeles")
FEED = "https://en.wiktionary.org/w/api.php?action=featuredfeed&feed=wotd&feedformat=rss"
REGISTERS = {"everyday", "colloquial", "vulgar"}
POS = {
    "n": "noun", "v": "verb", "adj": "adjective", "adv": "adverb", "prop n": "proper noun",
    "prep": "preposition", "interj": "interjection", "pron": "pronoun", "conj": "conjunction",
    "phr": "phrase", "prov": "proverb", "num": "numeral", "det": "determiner", "abbr": "abbreviation",
}


class Senses(HTMLParser):
    """Collects the text of top-level <li> items inside the WOTD description, skipping nested lists."""

    def __init__(self) -> None:
        super().__init__()
        self.in_desc = False
        self.div_depth = 0
        self.list_depth = 0
        self.skip = 0  # inside <style>/<sup> etc.
        self.current: list[str] | None = None
        self.senses: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div" and a.get("id") == "WOTD-rss-description":
            self.in_desc, self.div_depth = True, 1
            return
        if not self.in_desc:
            return
        if tag == "div":
            self.div_depth += 1
        elif tag in ("ol", "ul", "dl"):
            self.list_depth += 1
        elif tag == "li" and self.list_depth == 1:
            self.current = []
        elif tag in ("style", "sup", "audio", "script"):
            self.skip += 1

    def handle_endtag(self, tag):
        if not self.in_desc:
            return
        if tag == "div":
            self.div_depth -= 1
            if self.div_depth == 0:
                self.in_desc = False
        elif tag in ("ol", "ul", "dl"):
            self.list_depth -= 1
        elif tag == "li" and self.list_depth == 1 and self.current is not None:
            text = re.sub(r"\s+", " ", "".join(self.current)).strip()
            if text:
                self.senses.append(text)
            self.current = None
        elif tag in ("style", "sup", "audio", "script"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if self.in_desc and self.current is not None and self.list_depth == 1 and not self.skip:
            self.current.append(data)


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def english_words() -> list[dict]:
    req = urllib.request.Request(FEED, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        root = ET.fromstring(resp.read())
    out = []
    for item in root.find("channel").findall("item"):
        desc = item.findtext("description") or ""
        title = re.search(r'id="WOTD-rss-title">(.*?)</span>', desc, re.S)
        if not title:
            continue
        word = strip_tags(title.group(1))
        pos_m = re.search(r'id="WOTD-rss-title">.*?</a></b>\s*<i>(.*?)</i>', desc, re.S)
        pos = strip_tags(pos_m.group(1)) if pos_m else ""
        p = Senses()
        p.feed(desc)
        # The item title says which day it's for ("Word of the day for November 28"); the year comes from pubDate.
        pub = parsedate_to_datetime(item.findtext("pubDate"))
        m = re.search(r"for (\w+ \d+)$", item.findtext("title") or "")
        day = datetime.strptime(f"{m.group(1)} {pub.year}", "%B %d %Y").date() if m else pub.date()
        out.append({
            "date": day.isoformat(),
            "word": word,
            "pos": POS.get(pos, pos),
            "definition": p.senses[0] if p.senses else None,
            "senses": p.senses[:3],
            "link": "https://en.wiktionary.org/wiki/" + urllib.parse.quote(word.replace(" ", "_")) + "#English",
        })
    if not out:
        raise ValueError("no words found in the Wiktionary feed")
    return sorted(out, key=lambda w: w["date"])


def load_words(include_vulgar: bool) -> list[dict]:
    raw = load_config("palabras-mx.json")
    words = raw.get("words") if isinstance(raw, dict) else None
    if not isinstance(words, list) or not words:
        raise SystemExit("config/palabras-mx.json needs a non-empty 'words' list")
    problems, seen = [], set()
    for i, w in enumerate(words, 1):
        missing = [k for k in ("word", "pos", "meaning_es", "gloss_en", "example", "register") if not w.get(k)]
        if missing:
            problems.append(f"entry {i} ({w.get('word', '?')}) is missing {', '.join(missing)}")
        elif w["register"] not in REGISTERS:
            problems.append(f"entry {i} ({w['word']}) has register '{w['register']}'; use everyday, colloquial or vulgar")
        key = (w.get("word") or "").lower()
        if key in seen:
            problems.append(f"entry {i} ({w['word']}) is a duplicate")
        seen.add(key)
    if problems:
        raise SystemExit("config/palabras-mx.json: " + "; ".join(problems[:5]))
    return [w for w in words if include_vulgar or w["register"] != "vulgar"]


def spanish_for(day: date, words: list[dict], start: date) -> dict:
    n = len(words)
    cycle, pos = divmod((day - start).days, n)
    order = list(range(n))
    random.Random(f"palabras-mx-{cycle}").shuffle(order)
    w = words[order[pos]]
    lookup = urllib.parse.quote(w.get("lookup") or w["word"].strip("¿?¡!"))
    return {
        "date": day.isoformat(),
        **{k: w[k] for k in ("word", "pos", "meaning_es", "gloss_en", "example", "register")},
        "dem_link": f"https://dem.colmex.mx/Ver/{lookup}",
        "rae_link": f"https://dle.rae.es/{lookup}",
    }


def fetch() -> dict:
    cfg = load_config("word-of-day.json")
    include_vulgar = bool(cfg.get("include_vulgar", True))
    words = load_words(include_vulgar)
    start = date.fromisoformat(cfg.get("rotation_start", "2026-01-01"))
    today = datetime.now(LA).date()
    days = range(-1, int(cfg.get("days_ahead", 7)) + 1)
    spanish = [spanish_for(today + timedelta(days=d), words, start) for d in days]

    english, english_error = [], None
    try:
        english = english_words()
    except Exception as e:  # noqa: BLE001 - keep the Spanish word even if Wiktionary is down
        english_error = str(e)
        print(f"[word_of_day] English word unavailable: {e}", file=sys.stderr)

    return {
        "english": english,
        "english_error": english_error,
        "spanish": spanish,
        "spanish_list_size": len(words),
        "include_vulgar": include_vulgar,
    }


if __name__ == "__main__":
    sys.exit(run("word_of_day", fetch))
