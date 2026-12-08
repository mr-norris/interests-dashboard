"""Checks for how fetchers/art.py names an art event's neighborhood.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import art  # noqa: E402

EASTSIDE = {"neighborhoods": [
    {"name": "Downtown LA", "names": ["Downtown LA", "DTLA", "Arts District", "Chinatown"]},
    {"name": "Frogtown", "names": ["Frogtown", "Elysian Valley"]},
    {"name": "Highland Park", "names": ["Highland Park"]},
]}
SOON = (datetime.now(art.LA).date() + timedelta(days=3)).isoformat()


def run(galleries, events):
    files = {"galleries.json": {"galleries": galleries, "events": events}, "eastside.json": EASTSIDE}
    with mock.patch.object(art, "load_config", side_effect=lambda name: files[name]):
        return art.fetch()


def event(**extra):
    return {"title": "Opening", "gallery": "Two Rooms", "date": SOON, "kind": "opening", **extra}


class Neighborhoods(unittest.TestCase):
    def test_an_event_takes_its_gallerys_neighborhood(self):
        out = run([{"name": "Two Rooms", "neighborhood": "Highland Park"}], [event()])
        self.assertEqual(out["events"][0]["neighborhood"], "Highland Park")

    def test_an_events_own_neighborhood_wins(self):
        out = run([{"name": "Two Rooms", "neighborhood": "Downtown LA"}], [event(neighborhood="West Hollywood")])
        self.assertEqual(out["events"][0]["neighborhood"], "West Hollywood")
        self.assertEqual(out["galleries"][0]["neighborhood"], "Downtown LA")

    def test_a_sub_area_is_written_as_its_eastside_neighborhood(self):
        out = run([{"name": "Two Rooms", "neighborhood": "Chinatown"}, {"name": "River Room", "neighborhood": "elysian valley"}],
                  [event(neighborhood="Arts District")])
        self.assertEqual({g["name"]: g["neighborhood"] for g in out["galleries"]},
                         {"Two Rooms": "Downtown LA", "River Room": "Frogtown"})
        self.assertEqual(out["events"][0]["neighborhood"], "Downtown LA")

    def test_names_outside_the_eastside_are_kept_as_written(self):
        out = run([{"name": "Two Rooms", "neighborhood": " Melrose Hill "}], [event()])
        self.assertEqual(out["events"][0]["neighborhood"], "Melrose Hill")

    def test_none_anywhere_is_none(self):
        out = run([{"name": "Two Rooms"}], [event(), event(title="Elsewhere", gallery="A warehouse")])
        self.assertEqual([e["neighborhood"] for e in out["events"]], [None, None])

    def test_an_empty_or_wrong_typed_neighborhood_is_refused(self):
        for bad in ("", "  ", ["Downtown LA"], 90012):
            with self.assertRaises(SystemExit):
                run([{"name": "Two Rooms", "neighborhood": bad}], [])
            with self.assertRaises(SystemExit):
                run([{"name": "Two Rooms"}], [event(neighborhood=bad)])


if __name__ == "__main__":
    unittest.main()
