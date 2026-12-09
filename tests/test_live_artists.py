"""The tracked-artist list must not hold the same artist twice."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

from live_music import check_artists  # noqa: E402


class CheckArtists(unittest.TestCase):
    def test_different_names_pass(self):
        check_artists([{"name": "Juicy J"}, {"name": "Three 6 Mafia"}])

    def test_same_name_twice_stops(self):
        with self.assertRaises(SystemExit) as stop:
            check_artists([{"name": "Juicy J"}, {"name": "Danzig"}, {"name": "Juicy J", "hint": "rapper"}])
        self.assertIn("Juicy J", str(stop.exception))

    def test_case_and_punctuation_are_ignored(self):
        with self.assertRaises(SystemExit):
            check_artists([{"name": "E-40"}, {"name": "e 40"}])


if __name__ == "__main__":
    unittest.main()
