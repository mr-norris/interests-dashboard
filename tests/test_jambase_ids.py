"""Checks for a venue's 'jambase_id' in config/music-venues.json (common.venue_jambase_ids). No outside calls.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

from common import venue_jambase_ids  # noqa: E402


class VenueIds(unittest.TestCase):
    def test_none_set(self):
        self.assertEqual(venue_jambase_ids({"name": "A Bar"}), [])

    def test_one(self):
        self.assertEqual(venue_jambase_ids({"name": "A Bar", "jambase_id": "jambase:62384"}), ["jambase:62384"])

    def test_several_keep_their_order_once_each(self):
        v = {"name": "A Bar", "jambase_id": ["jambase:2", "jambase:1", "jambase:2"]}
        self.assertEqual(venue_jambase_ids(v), ["jambase:2", "jambase:1"])

    def test_malformed_stops_with_the_venue_named(self):
        for bad in ["62384", "jambase:", "jambase:abc", "", [], ["jambase:1", 2], 62384, {"id": "jambase:1"}]:
            with self.assertRaises(SystemExit, msg=repr(bad)) as cm:
                venue_jambase_ids({"name": "A Bar", "jambase_id": bad})
            self.assertIn("A Bar", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
