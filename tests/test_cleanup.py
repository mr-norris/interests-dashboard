"""Checks for fetchers/cleanup.py: which entries count as past, and that cutting them out leaves the rest of
the file exactly as written. No outside calls; the real config files aren't touched.

Run from the repository root:  python3 -m unittest discover tests
"""

import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import cleanup  # noqa: E402

CUTOFF = date(2027, 3, 1)

# Made-up entries, laid out the way the hand-kept files are (and with one entry on a single line).
SHOWS = """{
  "_help": "Text with [brackets], {braces} and \\"quotes\\", which must not confuse the reader.",
  "shows": [
    {
      "title": "Old one-off, with a comma] and a brace}",
      "venue": "Some Bar",
      "date": "2027-02-10",
      "time": "20:00"
    },
    {
      "title": "Weekly night",
      "venue": "Some Bar",
      "weekly": "Tuesday",
      "time": "21:00",
      "ends": "2026-10-31"
    },
    { "title": "Just inside the keep period", "venue": "Other Room", "date": "2027-03-01", "time": "19:00" },
    {
      "title": "Upcoming",
      "venue": "Other Room",
      "date": "2027-06-01",
      "time": "20:00",
      "performers": [
        "Someone"
      ]
    },
    {
      "title": "Old and last in the file",
      "venue": "Other Room",
      "date": "2027-02-28",
      "time": "20:00"
    }
  ]
}
"""

EVENTS = [
    {"title": "Old opening", "gallery": "A", "date": "2027-02-01", "kind": "opening"},
    {"title": "Old opening, show still on view", "gallery": "A", "date": "2027-01-15", "ends": "2027-04-01", "kind": "opening"},
    {"title": "Closed exhibition", "gallery": "B", "date": "2026-11-01", "ends": "2027-02-20", "kind": "exhibition"},
    {"title": "Exhibition with no closing day", "gallery": "B", "date": "2026-11-01", "kind": "exhibition"},
    {"title": "Old talk with no kind", "gallery": "C", "date": "2027-02-27"},
    {"title": "Unreadable date", "gallery": "C", "date": "sometime", "kind": "talk"},
    {"title": "Unreadable ends", "gallery": "C", "date": "2026-01-01", "ends": "soon", "kind": "exhibition"},
    {"title": "Upcoming talk", "gallery": "C", "date": "2027-03-05", "kind": "talk"},
]


class Picking(unittest.TestCase):
    def test_shows(self):
        drop, notes = cleanup.past_shows(json.loads(SHOWS)["shows"], CUTOFF)
        self.assertEqual(drop, [0, 4])
        self.assertEqual(len(notes), 1)
        self.assertIn("Weekly night", notes[0])

    def test_events(self):
        drop, notes = cleanup.past_events(EVENTS, CUTOFF)
        self.assertEqual([EVENTS[i]["title"] for i in drop], ["Old opening", "Closed exhibition", "Old talk with no kind"])
        self.assertEqual(len(notes), 1)
        self.assertIn("Exhibition with no closing day", notes[0])

    def test_odd_entries_are_left(self):
        self.assertEqual(cleanup.past_shows(["text", {"title": "No date"}, {"date": 20270101}], CUTOFF), ([], []))
        self.assertEqual(cleanup.past_events([None, {"title": "No date"}], CUTOFF), ([], []))


class Cutting(unittest.TestCase):
    def test_rest_of_the_file_is_untouched(self):
        new, removed, _ = cleanup.clean(SHOWS, "shows", cleanup.past_shows, CUTOFF)
        self.assertEqual([r["title"] for r in removed], ["Old one-off, with a comma] and a brace}", "Old and last in the file"])
        self.assertEqual([s["title"] for s in json.loads(new)["shows"]], ["Weekly night", "Just inside the keep period", "Upcoming"])
        # Every line that's left is a line of the original, in the same order, and the file ends the same way.
        old_lines, at = SHOWS.split("\n"), 0
        for line in new.split("\n"):
            at = old_lines.index(line, at) + 1
        self.assertTrue(new.endswith("    }\n  ]\n}\n"))
        self.assertIn('    { "title": "Just inside the keep period", "venue": "Other Room", "date": "2027-03-01", "time": "19:00" },\n', new)

    def test_nothing_past_changes_nothing(self):
        new, removed, _ = cleanup.clean(SHOWS, "shows", cleanup.past_shows, date(2026, 1, 1))
        self.assertEqual((new, removed), (SHOWS, []))

    def test_each_position(self):
        text = '{"a": [1, 2], "events": [\n  {"n": 1},\n  {"n": 2},\n  {"n": 3}\n], "z": "]"}\n'
        for drop, want in [([0], [2, 3]), ([1], [1, 3]), ([2], [1, 2]), ([0, 2], [2]), ([0, 1, 2], [])]:
            new = cleanup.remove_elements(text, "events", drop)
            parsed = json.loads(new)
            self.assertEqual([e["n"] for e in parsed["events"]], want, drop)
            self.assertEqual((parsed["a"], parsed["z"]), ([1, 2], "]"))
        self.assertEqual(cleanup.remove_elements(text, "events", [1]), '{"a": [1, 2], "events": [\n  {"n": 1},\n  {"n": 3}\n], "z": "]"}\n')

    def test_line_endings_survive(self):
        text = SHOWS.replace("\n", "\r\n")
        new, _, _ = cleanup.clean(text, "shows", cleanup.past_shows, CUTOFF)
        self.assertNotIn("\n", new.replace("\r\n", ""))

    def test_missing_list(self):
        with self.assertRaises(ValueError):
            cleanup.clean('{"other": []}', "shows", cleanup.past_shows, CUTOFF)
        with self.assertRaises(ValueError):
            cleanup.clean('{"shows": {}}', "shows", cleanup.past_shows, CUTOFF)


if __name__ == "__main__":
    unittest.main()
