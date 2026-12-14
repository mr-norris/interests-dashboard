"""Whether a show bills a tracked artist (common.billed_artists, and jambase.tracked_in on top of it)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import jambase  # noqa: E402
from common import billed_artists  # noqa: E402

ARTISTS = [
    {"name": "Fuzz"},
    {"name": "Santana"},
    {"name": "Ween"},
    {"name": "Dean Ween", "also": ["The Dean Ween Group"]},
    {"name": "Gibby Haynes", "also": ["Love, Gibby"]},
    {"name": "Neil Young", "also": ["Neil Young & Crazy Horse"]},
    {"name": "LA Dead Night", "match_title": True, "title_only": True},
]


def hits(title, performers=()):
    return billed_artists(title, list(performers), ARTISTS)[0]


def near(title, performers=()):
    return billed_artists(title, list(performers), ARTISTS)[1]


class BilledArtists(unittest.TestCase):
    def test_another_act_sharing_a_word_is_not_the_artist(self):
        self.assertEqual(hits("Pink Fuzz", ["Pink Fuzz"]), [])
        self.assertEqual(hits("Molly Santana", ["Molly Santana"]), [])

    def test_and_is_reported_as_a_near_miss(self):
        self.assertEqual(near("Pink Fuzz", ["Pink Fuzz"]), ["Fuzz"])
        self.assertEqual(near("Molly Santana"), ["Santana"])

    def test_the_artist_alone_or_beside_a_separator_counts(self):
        for title in ("Fuzz", "FUZZ", "Fuzz, Osees", "Osees w/ Fuzz", "Fuzz: Record Release", "An Evening with Santana",
                      "Santana - Oneness Tour"):
            self.assertTrue(set(hits(title)) & {"Fuzz", "Santana"}, title)

    def test_a_name_in_the_lineup_counts_when_the_title_is_something_else(self):
        self.assertEqual(hits("Levitation Presents", ["Osees", "Fuzz"]), ["Fuzz"])

    def test_a_lineup_entry_that_is_a_longer_name_does_not(self):
        self.assertEqual(hits("Desert Daze", ["Pink Fuzz", "Molly Santana"]), [])

    def test_an_also_name_counts_and_does_not_drag_in_a_shorter_artist(self):
        self.assertEqual(hits("The Dean Ween Group"), ["Dean Ween"])
        self.assertEqual(near("The Dean Ween Group"), ["Ween"])
        self.assertEqual(hits("Love, Gibby"), ["Gibby Haynes"])
        self.assertEqual(hits("Neil Young & Crazy Horse"), ["Neil Young"])

    def test_tribute_acts_do_not_count(self):
        self.assertEqual(hits("A Neil Young Tribute"), [])
        self.assertEqual(hits("New Year's Eve", ["Peenus (Ween tribute)", "Fuzz"]), ["Fuzz"])

    def test_a_night_marked_match_title_counts_anywhere_in_the_title(self):
        self.assertEqual(hits("A New Year's Eve Celebration with LA Dead Night Allstars"), ["LA Dead Night"])
        self.assertEqual(hits("LA Dead Night: Mystery Train"), ["LA Dead Night"])

    def test_a_show_naming_no_one_finds_nothing(self):
        self.assertEqual(billed_artists("Karaoke Night", [], ARTISTS), ([], []))


class TrackedIn(unittest.TestCase):
    BY_JB = {"jambase:1": {"name": "Santana"}}

    def test_a_jambase_artist_id_counts_whatever_the_title_says(self):
        ev = {"title": "Blessings and Miracles", "performers": ["Carlos Santana Band"], "performer_ids": ["jambase:1"]}
        self.assertEqual(jambase.tracked_in(ev, self.BY_JB, ARTISTS), (["Santana"], []))

    def test_another_acts_id_with_a_shared_word_does_not(self):
        ev = {"title": "Molly Santana", "performers": ["Molly Santana"], "performer_ids": ["jambase:12359759"]}
        self.assertEqual(jambase.tracked_in(ev, self.BY_JB, ARTISTS), ([], ["Santana"]))

    def test_a_billed_name_counts_without_an_id(self):
        ev = {"title": "Love, Gibby", "performers": ["Love, Gibby"], "performer_ids": ["jambase:9"]}
        self.assertEqual(jambase.tracked_in(ev, self.BY_JB, ARTISTS), (["Gibby Haynes"], []))


if __name__ == "__main__":
    unittest.main()
