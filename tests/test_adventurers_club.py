"""Checks for fetchers/adventurers_club.py: reading a calendar file, and which of the club's events are nights
to show. No outside calls.

Run from the repository root:  python3 -m unittest discover tests
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetchers"))

import adventurers_club as ac  # noqa: E402
import live_music as lm  # noqa: E402

CFG = {"calendar": "https://example.org/events.ics", "venue": "The Adventurers' Club", "neighborhood": "Lincoln Heights",
       "address": "2433 N. Broadway", "show": ["Open Night"], "closed": ["Club Dark"]}

HOME = "LOCATION:The Adventurers Club of Los Angeles\\, 2433 N. Broadway\\, Los Angeles\\, CA\\, 90031\\, United States"


def event(*lines):
    return "\r\n".join(["BEGIN:VEVENT", *lines, "END:VEVENT"])


def calendar(*blocks):
    return "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "TZID:America/Los_Angeles", *blocks, "END:VCALENDAR", ""])


OPEN = event("UID:449@example.org", "DTSTART;TZID=America/Los_Angeles:20270114T180000",
             "DTEND;TZID=America/Los_Angeles:20270114T223000",
             "URL:https://example.org/events/the-endless-summer-a-life-of-adventure-with-d", " ick-metz/",
             "SUMMARY:The Endless Summer: A Life of Adventure with Dick Metz",
             "DESCRIPTION:Thursday\\, January 14 - a talk.\\nDinner at 6:30.",
             "CATEGORIES:Open Night", HOME)
DARK = event("DTSTART;TZID=America/Los_Angeles;VALUE=DATE:20261231", "DTEND;TZID=America/Los_Angeles;VALUE=DATE:20270101",
             "SUMMARY:Club Dark- New Years", "CATEGORIES:Club Dark", HOME)


def sort(text, today="2026-12-24", cfg=CFG):
    return ac.sort_events(ac.events(text), cfg, today)


class ReadingTheFile(unittest.TestCase):
    def test_an_event(self):
        (ev,) = ac.events(calendar(OPEN))
        self.assertEqual(ev["title"], "The Endless Summer: A Life of Adventure with Dick Metz")
        self.assertEqual(ev["start"].isoformat(), "2027-01-14T18:00:00-08:00")
        self.assertEqual(ev["categories"], ["Open Night"])
        self.assertIn("2433 N. Broadway, Los Angeles", ev["location"])

    def test_a_split_line_is_put_back_together(self):
        (ev,) = ac.events(calendar(OPEN))
        self.assertEqual(ev["link"], "https://example.org/events/the-endless-summer-a-life-of-adventure-with-dick-metz/")

    def test_a_title_keeps_its_colons_commas_and_ampersands(self):
        (ev,) = ac.events(calendar(event("DTSTART:20270121T180000", "SUMMARY:Beyond the Podium: An Olympic &amp\\; Paralympic Agent\\, Abroad")))
        self.assertEqual(ev["title"], "Beyond the Podium: An Olympic & Paralympic Agent, Abroad")

    def test_several_categories(self):
        (ev,) = ac.events(calendar(event("DTSTART;VALUE=DATE:20261224", "SUMMARY:Dark", "CATEGORIES:Club Dark,Weekly Program")))
        self.assertEqual(ev["categories"], ["Club Dark", "Weekly Program"])

    def test_an_all_day_event_has_a_date_and_no_time(self):
        (ev,) = ac.events(calendar(DARK))
        self.assertIsNone(ev["start"])
        self.assertEqual(ev["day"], "2026-12-31")

    def test_a_time_in_utc_is_given_in_los_angeles_time(self):
        (ev,) = ac.events(calendar(event("DTSTART:20270115T020000Z", "SUMMARY:x")))
        self.assertEqual(ev["start"].isoformat(), "2027-01-14T18:00:00-08:00")

    def test_summer_time(self):
        (ev,) = ac.events(calendar(event("DTSTART;TZID=America/Los_Angeles:20270415T180000", "SUMMARY:x")))
        self.assertEqual(ev["start"].isoformat(), "2027-04-15T18:00:00-07:00")

    def test_text_outside_an_event_is_ignored(self):
        self.assertEqual(ac.events(calendar("BEGIN:VTIMEZONE", "TZID:America/Los_Angeles", "DTSTART:20261101T010000", "END:VTIMEZONE")), [])
        self.assertEqual(ac.events("<html><title>Just a moment...</title></html>"), [])


class WhichNights(unittest.TestCase):
    def test_an_open_night_is_kept(self):
        shows, left = sort(calendar(OPEN))
        self.assertEqual(left, [])
        self.assertEqual(shows, [{"title": "The Endless Summer: A Life of Adventure with Dick Metz", "venue": "The Adventurers' Club",
                                  "start": "2027-01-14T18:00:00-08:00", "neighborhood": "Lincoln Heights",
                                  "link": "https://example.org/events/the-endless-summer-a-life-of-adventure-with-dick-metz/"}])

    def test_a_closed_night_is_dropped_without_a_report(self):
        self.assertEqual(sort(calendar(DARK)), ([], []))

    def test_a_members_night_is_left_out_and_reported(self):
        shows, left = sort(calendar(OPEN.replace("CATEGORIES:Open Night", "CATEGORIES:Members Night")))
        self.assertEqual(shows, [])
        self.assertEqual(left[0]["why"], "category: Members Night")
        self.assertEqual(left[0]["date"], "2027-01-14")

    def test_no_category_is_not_guessed(self):
        shows, left = sort(calendar(OPEN.replace("CATEGORIES:Open Night\r\n", "")))
        self.assertEqual(shows, [])
        self.assertEqual(left[0]["why"], "category: none")

    def test_members_nights_show_when_the_owner_adds_them(self):
        cfg = {**CFG, "show": ["Open Night", "members night"]}
        shows, left = sort(calendar(OPEN.replace("CATEGORIES:Open Night", "CATEGORIES:Members Night")), cfg=cfg)
        self.assertEqual((len(shows), left), (1, []))

    def test_an_event_somewhere_else_is_left_out(self):
        shows, left = sort(calendar(OPEN.replace(HOME, "LOCATION:Griffith Observatory\\, 2800 E Observatory Rd")))
        self.assertEqual(shows, [])
        self.assertTrue(left[0]["why"].startswith("not at the clubhouse"))

    def test_an_open_night_with_no_time_is_left_out(self):
        shows, left = sort(calendar(DARK.replace("CATEGORIES:Club Dark", "CATEGORIES:Open Night")))
        self.assertEqual(shows, [])
        self.assertEqual(left[0]["why"], "no time of day")

    def test_past_nights_are_dropped_and_the_rest_are_in_order(self):
        later = OPEN.replace("20270114", "20270211")
        shows, _ = sort(calendar(later, OPEN), today="2027-01-15")
        self.assertEqual([s["start"][:10] for s in shows], ["2027-02-11"])
        shows, _ = sort(calendar(later, OPEN), today="2027-01-14")
        self.assertEqual([s["start"][:10] for s in shows], ["2027-01-14", "2027-02-11"])


class OnThePage(unittest.TestCase):
    """live_music.py's rows for the club's nights."""
    NIGHTS = [{"title": "The Endless Summer: A Life of Adventure with Dick Metz", "venue": "The Adventurers' Club",
               "start": "2027-01-14T18:00:00-08:00", "link": "https://example.org/e/1", "neighborhood": "Lincoln Heights"},
              {"title": "Faces of the Omo Valley", "venue": "The Adventurers' Club",
               "start": "2027-02-11T18:00:00-08:00", "link": "https://example.org/e/2", "neighborhood": "Lincoln Heights"}]
    HOODS = {"lincolnheights": "Lincoln Heights"}

    def rows(self, first="2027-01-08", last="2027-01-15", manual=frozenset(), rules=()):
        return lm.club_rows(self.NIGHTS, first, last, set(manual), list(rules), self.HOODS)

    def test_a_night_inside_the_week_is_a_talk_in_its_neighborhood(self):
        (row,) = self.rows()
        self.assertEqual((row["kind"], row["hood"], row["venue"]), ("talk", "Lincoln Heights", "The Adventurers' Club"))
        self.assertEqual((row["start"], row["link"], row["tracked"]), ("2027-01-14T18:00:00-08:00", "https://example.org/e/1", []))

    def test_a_night_outside_the_week_waits(self):
        self.assertEqual(self.rows(last="2027-01-13"), [])
        self.assertEqual(self.rows(first="2027-01-15", last="2027-01-22"), [])
        self.assertEqual(len(self.rows(last="2027-02-11")), 2)

    def test_a_hand_entered_show_that_night_wins(self):
        self.assertEqual(self.rows(manual={("2027-01-14", lm.venue_key("Adventurers' Club"))}), [])

    def test_the_real_data_file_makes_rows(self):
        f = ROOT / "data" / "adventurers_club.json"
        if not f.exists():
            self.skipTest("no data file yet")
        nights = (json.loads(f.read_text()).get("data") or {}).get("shows", [])
        from common import eastside_names
        rows = lm.club_rows(nights, "0000-00-00", "9999-99-99", set(), [], eastside_names())
        self.assertEqual(len(rows), len(nights))
        self.assertTrue(all(r["kind"] == "talk" and r["hood"] == "Lincoln Heights" for r in rows))


class TheConfigFile(unittest.TestCase):
    def test_the_real_file_passes(self):
        cfg = ac.settings(json.loads((ROOT / "config" / "adventurers-club.json").read_text()))
        self.assertTrue(cfg["calendar"].startswith("https://"))
        self.assertIn("Open Night", cfg["show"])

    def test_mistakes_are_named(self):
        for change, word in [({"calendar": "http://example.org/x.ics"}, "calendar"), ({"venue": " "}, "venue"),
                             ({"neighborhood": None}, "neighborhood"), ({"show": []}, "show"), ({"show": "Open Night"}, "show"),
                             ({"closed": [3]}, "closed")]:
            with self.assertRaises(SystemExit) as e:
                ac.settings({**CFG, **change})
            self.assertIn(f"'{word}'", str(e.exception), change)

    def test_the_neighborhood_is_one_of_the_pages(self):
        from common import eastside_hood, eastside_names
        cfg = json.loads((ROOT / "config" / "adventurers-club.json").read_text())
        self.assertEqual(eastside_hood(cfg["neighborhood"], eastside_names()), cfg["neighborhood"])


if __name__ == "__main__":
    unittest.main()
