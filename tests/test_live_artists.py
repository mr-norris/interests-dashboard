"""The tracked-artist list must not hold the same artist twice."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

from live_music import check_artists, picks_window  # noqa: E402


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


class PicksWindow(unittest.TestCase):
    def test_three_months_unless_the_file_says_otherwise(self):
        self.assertEqual(picks_window({}), 90)
        self.assertEqual(picks_window({"picks_window_days": 180}), 180)

    def test_anything_but_a_sensible_number_of_days_stops(self):
        for bad in ("90", 0, 3, 9000, 90.5, True, None):
            with self.assertRaises(SystemExit, msg=repr(bad)):
                picks_window({"picks_window_days": bad})


if __name__ == "__main__":
    unittest.main()
