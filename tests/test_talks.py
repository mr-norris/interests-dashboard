"""Checks for the talk series in fetchers/eventbrite_shows.py (config/talks.json, issue #56): the list check,
what counts as a talk, and where a talk is.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

from common import _norm, eastside_names, load_config  # noqa: E402
from eventbrite_shows import is_talk, norm, talk_place, talk_rows, talk_series  # noqa: E402

LA_NAMES = {norm("Los Angeles"), norm("Long Beach"), norm("Pasadena")}
HOODS = eastside_names()
BARS = {"name": "Lectures on Tap", "eventbrite": {"organizer": "1"}, "keep": "all"}
HOME = {"name": "The Society", "eventbrite": {"organizer": "2"}, "venue": "The Society", "neighborhood": "Los Feliz"}


def listing(title, day="2026-12-28", time="19:30", venue="Silver Lake", city="Los Angeles", fmt=None, **more):
    return {"id": title, "name": {"text": title}, "url": "https://www.eventbrite.com/e/1",
            "start": {"local": f"{day}T{time}:00"}, "format": {"name": fmt} if fmt else None,
            "venue": {"name": venue, "address": {"city": city, "region": "CA"}}, **more}


class TheList(unittest.TestCase):
    def test_the_real_file_passes(self):
        self.assertTrue(talk_series(load_config("talks.json")))

    def test_an_entry_needs_a_name_and_one_eventbrite_number(self):
        for bad in ({}, {"name": "X"}, {"name": "X", "eventbrite": {}},
                    {"name": "X", "eventbrite": {"organizer": "12", "event": "34"}},
                    {"name": "X", "eventbrite": {"event": "https://www.eventbrite.com/e/34"}},
                    {"name": "X", "eventbrite": {"organizer": "12"}, "keep": "everything"},
                    {"name": "X", "eventbrite": {"organizer": "12"}, "hold": "yes"},
                    {"name": "X", "eventbrite": {"organizer": "12"}, "neighborhood": ""}):
            with self.assertRaises(SystemExit, msg=bad):
                talk_series({"series": [bad]})
        self.assertEqual(len(talk_series({"series": [BARS, HOME]})), 2)

    def test_a_series_listed_twice_stops_the_run(self):
        with self.assertRaises(SystemExit):
            talk_series({"series": [BARS, dict(BARS)]})
        with self.assertRaises(SystemExit):
            talk_series({})


class WhatCounts(unittest.TestCase):
    def test_a_series_that_is_all_talks_keeps_everything(self):
        self.assertTrue(is_talk(listing("Lectures on Tap - Bat Genomes and their Superpowers"), BARS, []))

    def test_talks_readings_panels_and_conversations_count(self):
        for title in ('"The Magic of Books" Monthly Lecture Series', "Artist Talk w/ Two Painters",
                      "Deep Dive Poetry Reading in the Library", "A Panel on Sacred Architecture",
                      "Two Authors in Conversation"):
            self.assertTrue(is_talk(listing(title), HOME, []), title)

    def test_the_format_eventbrite_gives_decides_when_there_is_one(self):
        self.assertTrue(is_talk(listing("Building Belief", fmt="Seminar or Talk"), HOME, []))
        self.assertTrue(is_talk(listing("A Century of Hollywood", fmt="Appearance or Signing"), HOME, []))
        self.assertFalse(is_talk(listing("Building Belief", fmt="Concert or Performance"), HOME, []))
        self.assertFalse(is_talk(listing("Building Belief"), HOME, []))
        # Filed as a class: a reading group is not an author's reading, whatever its title says.
        self.assertFalse(is_talk(listing("The Reading Group", fmt="Class, Training, or Workshop"), HOME, []))
        self.assertFalse(is_talk(listing("Monthly Astrology Gathering and Talk", fmt="Meeting or Networking Event"), HOME, []))
        self.assertFalse(is_talk(listing("A Poet's Life: Screening & Conversation", fmt="Screening"), HOME, []))

    def test_workshops_classes_and_screenings_do_not(self):
        for title in ("Quantum Reality (Workshop)", "A Six-Week Class on the Tarot", "Film Screening and Talk",
                      "Sound Bath and Lecture"):
            self.assertFalse(is_talk(listing(title, fmt="Seminar or Talk"), HOME, []), title)

    def test_a_hand_correction_wins_either_way(self):
        rules = [{"title": _norm("Grief Choir"), "venue": _norm("The Society"), "kind": "talk"},
                 {"title": _norm("Lecture Series"), "venue": None, "kind": "event"}]
        self.assertTrue(is_talk(listing("Grief Choir in the Library"), HOME, rules))
        self.assertFalse(is_talk(listing("Monthly Lecture Series"), HOME, rules))
        self.assertFalse(is_talk(listing("Lectures on Tap - Lecture Series Special"), BARS, rules))


class Where(unittest.TestCase):
    def test_a_series_with_a_home_uses_it(self):
        self.assertEqual(talk_place(listing("X", venue="Auditorium"), HOME, LA_NAMES, HOODS), ("The Society", "Los Feliz"))

    def test_an_area_given_as_the_venue_is_the_neighborhood(self):
        self.assertEqual(talk_place(listing("X", venue="Silver Lake"), BARS, LA_NAMES, HOODS), ("Silver Lake, Los Angeles", "Silver Lake"))
        self.assertEqual(talk_place(listing("X", venue="Arts District"), BARS, LA_NAMES, HOODS)[1], "Downtown LA")
        self.assertEqual(talk_place(listing("X", venue="Hollywood"), BARS, LA_NAMES, HOODS), ("Hollywood, Los Angeles", None))
        self.assertEqual(talk_place(listing("X", venue="Long Beach", city="Long Beach"), BARS, LA_NAMES, HOODS), ("Long Beach", None))

    def test_online_and_out_of_area_are_left_out(self):
        self.assertIsNone(talk_place(listing("X", city="San Diego"), BARS, LA_NAMES, HOODS))
        self.assertIsNone(talk_place(listing("X", online_event=True), BARS, LA_NAMES, HOODS))
        self.assertIsNone(talk_place(listing("X", venue=None, city=None), HOME, LA_NAMES, HOODS))


class Rows(unittest.TestCase):
    def rows(self, series, events, seen=None):
        return talk_rows(series, events, [], LA_NAMES, HOODS, date(2026, 12, 23), date(2026, 12, 30), set() if seen is None else seen)

    def test_a_row_is_a_talk_with_its_link_and_neighborhood(self):
        rows, judged = self.rows(BARS, [listing("Lectures on Tap - The Science of Friendship",
                                                ticket_availability={"is_sold_out": True})])
        self.assertEqual(len(judged), 1)
        r = rows[0]
        self.assertEqual((r["kind"], r["hood"], r["series"], r["status"], r["link"]),
                         ("talk", "Silver Lake", "Lectures on Tap", "Sold out", "https://www.eventbrite.com/e/1"))
        self.assertEqual(r["start"], "2026-12-28T19:30:00-08:00")

    def test_only_this_week_and_only_once(self):
        seen = set()
        events = [listing("A"), listing("A"), listing("Later", day="2027-01-15"), listing("Elsewhere", city="Austin")]
        rows, judged = self.rows(BARS, events, seen)
        self.assertEqual([r["title"] for r in rows], ["A"])
        self.assertEqual([j["title"] for j in judged], ["A", "Elsewhere"])
        self.assertFalse(judged[1]["in_area"])

    def test_what_is_not_a_talk_is_judged_but_not_kept(self):
        rows, judged = self.rows(HOME, [listing("Tarot Workshop"), listing("A Lecture on Tarot")])
        self.assertEqual([r["title"] for r in rows], ["A Lecture on Tarot"])
        self.assertEqual([j["talk"] for j in judged], [False, True])


if __name__ == "__main__":
    unittest.main()
