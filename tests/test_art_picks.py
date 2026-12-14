"""Checks for watched artists in fetchers/art.py: which art events go to My Picks.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import art  # noqa: E402
import pr_summary  # noqa: E402

EASTSIDE = {"neighborhoods": [{"name": "Downtown LA", "names": ["Downtown LA"]}]}
TODAY = datetime.now(art.LA).date()
SOON = (TODAY + timedelta(days=3)).isoformat()
FAR = (TODAY + timedelta(days=art.AHEAD_DAYS + 30)).isoformat()
ARTISTS = [{"name": "Raymond Pettibon"}, {"name": "Terry Allen"}]


def run(events, artists=ARTISTS):
    cfg = {"artists": artists, "galleries": [{"name": "Regen Projects", "neighborhood": "Hollywood"}], "events": events}
    files = {"galleries.json": cfg, "eastside.json": EASTSIDE}
    with mock.patch.object(art, "load_config", side_effect=lambda name: files[name]):
        return art.fetch()


def event(**extra):
    return {"title": "Opening", "gallery": "Regen Projects", "date": SOON, "kind": "opening", **extra}


class Picks(unittest.TestCase):
    def test_a_name_in_the_title(self):
        out = run([event(title="Raymond Pettibon: New Drawings")])
        self.assertEqual(out["events"][0]["picks"], ["Raymond Pettibon"])

    def test_a_name_in_the_artists_list(self):
        out = run([event(title="Group show", artists=["Jane Doe", "Terry Allen"])])
        self.assertEqual(out["events"][0]["picks"], ["Terry Allen"])

    def test_whole_words_only_and_case_ignored(self):
        self.assertEqual(art.picks_for({"title": "TERRY ALLEN, Juarez"}, ["Terry Allen"]), ["Terry Allen"])
        self.assertEqual(art.picks_for({"title": "Terry Allenby retrospective"}, ["Terry Allen"]), [])
        # a title ending "Terry" and an artist list starting "Allen" is not a match
        self.assertEqual(art.picks_for({"title": "Works by Terry", "artists": ["Allen Ruppersberg"]}, ["Terry Allen"]), [])

    def test_other_events_have_no_picks(self):
        self.assertEqual(run([event()])["events"][0]["picks"], [])

    def test_a_watched_artists_show_is_kept_however_far_ahead(self):
        out = run([event(title="Raymond Pettibon", date=FAR), event(title="Someone else", date=FAR)])
        self.assertEqual([e["title"] for e in out["events"]], ["Raymond Pettibon"])

    def test_no_artists_list_is_fine(self):
        cfg = {"galleries": [], "events": [event()]}
        with mock.patch.object(art, "load_config", side_effect=lambda n: {"galleries.json": cfg, "eastside.json": EASTSIDE}[n]):
            self.assertEqual(art.fetch()["events"][0]["picks"], [])

    def test_bad_entries_stop_the_run(self):
        for artists in ({"name": "x"}, [{"note": "no name"}], [{"name": "Terry Allen"}, {"name": "terry  allen"}]):
            with self.assertRaises(SystemExit):
                run([event()], artists)
        with self.assertRaises(SystemExit):
            run([event(artists="Terry Allen")])


class Summary(unittest.TestCase):
    PATH = "config/galleries.json"

    def test_a_change_to_the_watched_artists_is_flagged(self):
        before = {"artists": ARTISTS, "galleries": [], "events": []}
        after = {"artists": ARTISTS + [{"name": "Someone New"}], "galleries": [], "events": []}
        d = pr_summary.diff_file(before, after)
        self.assertTrue(any("watched artists" in f for f in pr_summary.gallery_flags(self.PATH, d, after)))

    def test_an_event_naming_a_watched_artist_is_not_flagged(self):
        before = {"artists": ARTISTS, "galleries": [{"name": "Regen Projects", "neighborhood": "Hollywood"}], "events": []}
        after = {**before, "events": [event(title="Raymond Pettibon")]}
        d = pr_summary.diff_file(before, after)
        self.assertEqual(pr_summary.gallery_flags(self.PATH, d, after), [])


if __name__ == "__main__":
    unittest.main()
