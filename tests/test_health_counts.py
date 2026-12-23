"""Checks for what fetchers/health.py counts when it watches page readers for a sudden drop.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import health  # noqa: E402

FILES = {
    "comedy_shows": {"data": {"clubs": {
        # A quiet week: 2 shows inside the window, 137 read from the page.
        "The Elysian": {"ok": True, "shows": 2, "on_page": 137},
        # A failed read keeps its last good rows and has no on_page.
        "The Upstairs Comedy Club": {"ok": False, "shows": 4},
    }}},
    "venue_pages": {"data": {"venues": {"The High Low": {"ok": True, "shows": 1, "on_page": 20}}}},
    "repertory": {"data": {"cinemas": {"Vidiots": {"ok": True, "screenings": 3, "on_page": 40},
                                       "New Beverly Cinema": {"ok": True, "screenings": 12}}}},
}


def counts():
    with mock.patch.object(health, "load", side_effect=lambda name: FILES.get(name, {})), \
         mock.patch.object(health, "published_eventbrite", return_value={}):
        return health.counts()


class Counts(unittest.TestCase):
    def test_page_readers_are_counted_by_everything_on_the_page(self):
        c = counts()
        self.assertEqual(c["comedy:The Elysian"][1], 137)
        self.assertEqual(c["venue:The High Low"][1], 20)
        self.assertEqual(c["cinema:Vidiots"][1], 40)

    def test_without_on_page_the_window_count_is_used(self):
        c = counts()
        self.assertEqual(c["comedy:The Upstairs Comedy Club"][1], 4)
        self.assertEqual(c["cinema:New Beverly Cinema"][1], 12)


if __name__ == "__main__":
    unittest.main()
