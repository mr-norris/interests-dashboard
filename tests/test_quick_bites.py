"""The Quick Bites list check (fetchers/quick_bites.py). The weekly pick is the one Drinks uses (test_drinks.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import quick_bites  # noqa: E402

HOODS = {"Silver Lake", "Echo Park", "Highland Park"}


def place(name, hood="Silver Lake", kind="tacos", price="$", **more):
    return {"name": name, "address": "1 Main St", "neighborhood": hood, "type": kind, "price": price, **more}


class CheckList(unittest.TestCase):
    def test_a_good_list_passes(self):
        places = [place("A"), place("B", "Echo Park", ["noodles", "other"], "$$"), place("C", "Highland Park", "pizza")]
        active, per_week = quick_bites.check({"places": places}, HOODS)
        self.assertEqual((len(active), per_week), (3, 3))

    def test_an_empty_list_passes(self):
        self.assertEqual(quick_bites.check({"places": []}, HOODS), ([], 3))

    def test_a_short_list_passes(self):
        active, _ = quick_bites.check({"places": [place("A"), place("B", paused=True)]}, HOODS)
        self.assertEqual([p["name"] for p in active], ["A"])

    def bad(self, places, words):
        with self.assertRaises(SystemExit) as stop:
            quick_bites.check({"places": places}, HOODS)
        self.assertIn(words, str(stop.exception))

    def test_a_missing_list_fails(self):
        with self.assertRaises(SystemExit) as stop:
            quick_bites.check({}, HOODS)
        self.assertIn("'places' list", str(stop.exception))

    def test_an_unknown_kind_fails(self):
        self.bad([place("A", kind="sushi")], "type must be one or more of")

    def test_a_price_over_two_signs_fails(self):
        self.bad([place("A", price="$$$")], "price must be $ or $$")

    def test_a_missing_price_fails(self):
        self.bad([{"name": "A", "address": "1 Main St", "neighborhood": "Silver Lake", "type": "tacos"}], "missing 'price'")

    def test_a_neighborhood_outside_the_eastside_fails(self):
        self.bad([place("A", "Los Feliz")], "isn't one of the Eastside neighborhoods")

    def test_the_same_place_twice_fails(self):
        self.bad([place("Taco A"), place("taco a")], "listed twice")

    def test_a_plain_http_link_fails(self):
        self.bad([place("A", website="http://a.example")], "must start with https://")


class CardFields(unittest.TestCase):
    def test_a_card_carries_its_kinds_and_label(self):
        c = quick_bites.card(place("A", kind=["noodles", "other"], cuisine="Thai"))
        self.assertEqual((c["types"], c["cuisine"], c["price"]), (["noodles", "other"], "Thai", "$"))
        self.assertTrue(c["map"].startswith("https://www.google.com/maps/search/"))


if __name__ == "__main__":
    unittest.main()
