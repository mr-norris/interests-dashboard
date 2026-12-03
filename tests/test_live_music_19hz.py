"""Checks for how fetchers/live_music.py tells a 19hz.info night from a show another source already lists at
the same venue that night. No outside calls.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import live_music as lm  # noqa: E402


def there(*names):
    return {lm.words(n) for n in names}


class SameBill(unittest.TestCase):
    def test_same_show_under_another_title(self):
        for ours, theirs in [
            ("The Hellp", there("The Hellp")),
            ("Hostile: Space Wizard, Hydraulix, Mushroom Cloud", there("Space Wizard", "Hydraulix", "Mushroom Cloud")),
            ("Emancipator - Chrysalis Tour", there("Emancipator")),
            ("Omaks", there("OMAKS")),
            ("Frost Children", there("Frost Children", "kuru")),
        ]:
            self.assertTrue(lm.billed_alike([ours], theirs), ours)

    def test_a_different_bill_the_same_night(self):
        self.assertFalse(lm.billed_alike(["Midwxst"], there("Gabriela Bee", "Luna Day")))
        self.assertFalse(lm.billed_alike(["Late Night Disco: Some DJ"], there("An Early Band")))

    def test_nothing_else_there(self):
        self.assertFalse(lm.billed_alike(["Demola"], set()))

    def test_very_short_names_dont_match(self):
        self.assertFalse(lm.billed_alike(["DJ XY and friends"], there("XY")))


class VenueKey(unittest.TestCase):
    def test_same_venue(self):
        self.assertEqual(lm.venue_key("Fonda Theatre"), lm.venue_key("The Fonda Theatre"))
        self.assertEqual(lm.venue_key("Gold Diggers"), lm.venue_key("Gold-Diggers"))

    def test_different_venue(self):
        self.assertNotEqual(lm.venue_key("The Echo"), lm.venue_key("Echoplex"))


if __name__ == "__main__":
    unittest.main()
