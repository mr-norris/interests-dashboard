"""The Drinks list check and the weekly pick (fetchers/drinks.py)."""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import drinks  # noqa: E402

HOODS = {"Silver Lake", "Echo Park", "Highland Park"}


def bar(name, hood="Silver Lake", kind="wine", **more):
    return {"name": name, "address": "1 Main St", "neighborhood": hood, "type": kind, **more}


class CheckList(unittest.TestCase):
    def test_a_good_list_passes(self):
        bars = [bar("A"), bar("B", "Echo Park", ["cocktails", "wine"]), bar("C", "Highland Park", "bars", price="$")]
        active, per_week = drinks.check({"bars": bars}, HOODS)
        self.assertEqual((len(active), per_week), (3, 3))

    def test_paused_bars_are_skipped(self):
        bars = [bar("A"), bar("B"), bar("C"), bar("D", paused=True)]
        active, _ = drinks.check({"bars": bars}, HOODS)
        self.assertEqual([b["name"] for b in active], ["A", "B", "C"])

    def bad(self, bars, words):
        with self.assertRaises(SystemExit) as stop:
            drinks.check({"bars": bars}, HOODS)
        self.assertIn(words, str(stop.exception))

    def test_an_unknown_type_fails(self):
        self.bad([bar("A", kind="tiki"), bar("B"), bar("C")], "type must be one or more of")

    def test_a_type_listed_twice_fails(self):
        self.bad([bar("A", kind=["wine", "wine"]), bar("B"), bar("C")], "type must be one or more of")

    def test_a_neighborhood_outside_the_eastside_fails(self):
        self.bad([bar("A", "Los Feliz"), bar("B"), bar("C")], "isn't one of the Eastside neighborhoods")

    def test_a_missing_address_fails(self):
        self.bad([{"name": "A", "neighborhood": "Silver Lake", "type": "wine"}, bar("B"), bar("C")], "missing 'address'")

    def test_the_same_bar_twice_fails(self):
        self.bad([bar("Bar A"), bar("bar a"), bar("C")], "listed twice")

    def test_a_plain_http_link_fails(self):
        self.bad([bar("A", website="http://a.example"), bar("B"), bar("C")], "must start with https://")

    def test_too_few_active_bars_fails(self):
        self.bad([bar("A"), bar("B"), bar("C", paused=True)], "needs at least 3")

    def test_an_empty_list_fails(self):
        self.bad([], "non-empty 'bars' list")


class WeeklyPick(unittest.TestCase):
    def test_spreads_over_neighborhoods_and_types(self):
        bars = [bar("W1"), bar("W2"), bar("W3"),
                bar("C1", "Echo Park", "cocktails"), bar("B1", "Highland Park", "beer")]
        for seed in range(20):
            picks = drinks.choose(bars, 3, random.Random(seed), set())
            self.assertEqual(len({p["neighborhood"] for p in picks}), 3)
            self.assertEqual(len({drinks.types_of(p)[0] for p in picks}), 3)

    def test_avoids_last_weeks_picks_when_it_can(self):
        bars = [bar("A"), bar("B", "Echo Park"), bar("C", "Highland Park"), bar("D"), bar("E", "Echo Park"), bar("F", "Highland Park")]
        for seed in range(20):
            picks = drinks.choose(bars, 3, random.Random(seed), {"A", "B", "C"})
            self.assertEqual({p["name"] for p in picks}, {"D", "E", "F"})

    def test_uses_last_weeks_picks_when_nothing_else_is_left(self):
        bars = [bar("A"), bar("B"), bar("C")]
        picks = drinks.choose(bars, 3, random.Random(1), {"A", "B"})
        self.assertEqual({p["name"] for p in picks}, {"A", "B", "C"})

    def test_never_picks_a_bar_twice(self):
        bars = [bar("A"), bar("B")]
        picks = drinks.choose(bars, 3, random.Random(1), set())
        self.assertEqual(len(picks), 2)


if __name__ == "__main__":
    unittest.main()
