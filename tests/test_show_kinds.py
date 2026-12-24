"""Checks for classify_show in fetchers/common.py: the one place a show's kind is decided.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

from common import SHOW_KINDS, _norm, classify_show, show_kind_rules, title_kind  # noqa: E402

RULES = [
    {"title": _norm("Popular Kids Club"), "venue": _norm("Permanent Records Roadhouse"), "kind": "comedy"},
    {"title": _norm("Karaoke Band"), "venue": None, "kind": "music"},
]


class ClassifyShow(unittest.TestCase):
    def kind(self, title, venue="Some Bar", source=None, rules=RULES):
        return classify_show(rules, title, venue, source)

    def test_default_is_music(self):
        self.assertEqual(self.kind("Bed Bug Guru"), "music")
        self.assertEqual(self.kind("Bed Bug Guru", source="music"), "music")

    def test_title_words(self):
        self.assertEqual(self.kind("Industry Night Karaoke"), "karaoke")
        self.assertEqual(self.kind("Music Trivia"), "trivia")
        self.assertEqual(self.kind("Shitshow Bingo"), "bingo")
        self.assertEqual(self.kind("Cupid Comedy"), "comedy")

    def test_title_words_are_whole_words(self):
        self.assertEqual(self.kind("The Trivialists"), "music")
        self.assertEqual(self.kind("Comedyfest Afterparty DJs"), "music")

    def test_title_beats_a_source_that_says_music(self):
        # Eventbrite files a karaoke night under Music; it's still karaoke.
        self.assertEqual(self.kind("Karaoke Night", source="music"), "karaoke")

    def test_comedy_in_the_title_only_counts_when_the_source_says_nothing(self):
        self.assertEqual(self.kind("Songs from the Comedy Album", source="music"), "music")
        self.assertEqual(self.kind("Songs from the Comedy Album"), "comedy")

    def test_a_specific_source_kind_wins_over_the_title(self):
        self.assertEqual(self.kind("Comedy Trivia Night", source="comedy"), "comedy")
        self.assertEqual(self.kind("Highest In The Room 5", source="wrestling"), "wrestling")
        self.assertEqual(self.kind("Holiday Market", source="event"), "event")

    def test_a_talk_comes_from_the_source_never_from_the_title(self):
        # Issue #56: "talk", "reading" and "lecture" turn up in band names and song titles.
        self.assertEqual(self.kind("The Science of Friendship", source="talk"), "talk")
        self.assertEqual(self.kind("Karaoke and a Talk", source="talk"), "talk")
        self.assertEqual(self.kind("Talk Talk Tribute"), "music")
        self.assertEqual(self.kind("Reading Rainbow Lecture Series", source="music"), "music")
        rules = RULES + [{"title": _norm("Lecture Night"), "venue": None, "kind": "talk"}]
        self.assertEqual(self.kind("Lecture Night: Bats", rules=rules), "talk")

    def test_hand_corrections_win_over_everything(self):
        self.assertEqual(self.kind("Popular Kids Club: Holiday Special", "Permanent Records Roadhouse"), "comedy")
        self.assertEqual(self.kind("Popular Kids Club", "Another Room"), "music")  # the correction names its venue
        self.assertEqual(self.kind("The Karaoke Band", source="music"), "music")

    def test_unknown_source_kinds_are_ignored(self):
        self.assertEqual(self.kind("Bed Bug Guru", source="dj night"), "music")

    def test_every_answer_is_a_known_kind(self):
        for title in ("", "Karaoke", "Trivia", "Bingo", "Comedy", "A Band"):
            for source in (None, *SHOW_KINDS, "nonsense"):
                self.assertIn(self.kind(title, source=source), SHOW_KINDS)

    def test_title_kind(self):
        self.assertEqual(title_kind("Karaoke w/ Cousin Vinny!"), "karaoke")
        self.assertIsNone(title_kind("Permanent Damage"))

    def test_the_real_corrections_file_loads(self):
        self.assertTrue(all(r["kind"] in SHOW_KINDS for r in show_kind_rules()))


if __name__ == "__main__":
    unittest.main()
