"""Checks for fetchers/nineteen_hz.py: the billed-act rule and the listing parser. No outside calls.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import nineteen_hz as nz  # noqa: E402

# Made-up rows in the listing's format (its second cell isn't closed, as on the real page).
PAGE = """
<table><thead><tr><th>Date/Time</th></tr></thead>
<tbody>
<tr><td>Fri: Mar 5 <br />(10pm-4am)</td><td><a href='https://example.com/a'>Test Night: Four Tet b2b Floating Points</a> @ Some Club (Hollywood/Los Angeles)<td>house</td><td>$40+ | 21+</td><td>Promoter</td><td></td><td><div class='shrink'>2027/03/05</div></td></tr>
<tr><td>Sat: Mar 6 <br />(8:15pm)</td><td><a href='https://example.com/b'>Boris Brejcha</a> @ Big Room (San Diego)<td>techno</td><td>free w/rsvp | 18+</td><td></td><td></td><td><div class='shrink'>2027/03/06</div></td></tr>
<tr><td>Fri: Apr 16-Sun: Apr 18, 2027 (Fri: 12pm-Sun: 2pm)</td><td><a href='https://example.com/c'>Desert Campout: DJ Harvey, Others</a> @ A Field (Joshua Tree)<td>disco</td><td>$200 | 21+</td><td></td><td></td><td><div class='shrink'>2027/04/16</div></td></tr>
<tr><td>Sun: Mar 7 <br />(12pm)</td><td>No Link Party @ Nowhere<td></td><td></td><td></td><td></td><td><div class='shrink'>2027/03/07</div></td></tr>
</tbody></table>
"""


class Billed(unittest.TestCase):
    def test_own_act(self):
        for title, name in [
            ("Boris", "Boris"), ("Boris, Earthless", "Boris"), ("DJ Harvey All Night Long", "DJ Harvey"),
            ("Four Tet (DJ Set)", "Four Tet"), ("An Evening with Four Tet", "Four Tet"),
            ("Floating Points and Four Tet", "Floating Points"), ("Thundercat: Distracted Af Tour", "Thundercat"),
            ("Mister Sunday: DJ Harvey b2b Theo Parrish", "Theo Parrish"), ("Joy Orbison w/ Overmono", "Joy Orbison"),
            ("Kaytranada 3 Hour Set", "Kaytranada"), ("Madlib - Sound Ancestors Live", "Madlib"), ("El-P", "El-P"),
            ("Moodymann presents Soul Skate", "Moodymann"),
        ]:
            self.assertIs(nz.billed(title, name), True, f"{name} in {title!r}")

    def test_inside_a_longer_name(self):
        for title, name in [
            ("Boris Brejcha", "Boris"), ("DJ Boris", "Boris"), ("DJ Harvey D", "DJ Harvey"),
            ("Darkside Of The Moon Party", "Darkside"), ("Fuzz Club Presents: Acid Night", "Fuzz"),
        ]:
            self.assertIsNone(nz.billed(title, name), f"{name} in {title!r}")

    def test_absent(self):
        self.assertIs(nz.billed("Space Taco: Thee-O, Seek-One", "Ween"), False)
        self.assertIs(nz.billed("Run The Jewels", "El-P"), False)

    def test_and_ampersand_plus(self):
        self.assertIs(nz.billed("King Gizzard and the Lizard Wizard", "King Gizzard & the Lizard Wizard"), True)
        self.assertIs(nz.billed("King Gizzard & The Lizard Wizard - Rave Set", "King Gizzard & the Lizard Wizard"), True)
        self.assertIs(nz.billed("Dead and Company", "Dead & Company"), True)


class Parse(unittest.TestCase):
    def setUp(self):
        self.events = nz.parse(PAGE)

    def test_rows(self):
        self.assertEqual(len(self.events), 4)
        e = self.events[0]
        self.assertEqual(e["title"], "Test Night: Four Tet b2b Floating Points")
        self.assertEqual((e["venue"], e["city"]), ("Some Club", "Hollywood/Los Angeles"))
        self.assertEqual(e["start"][:16], "2027-03-05T22:00")
        self.assertEqual((e["cover"], e["link"]), ("$40+", "https://example.com/a"))
        self.assertFalse(e["multi_day"])

    def test_times_and_multi_day(self):
        self.assertEqual(self.events[1]["start"][11:16], "20:15")
        self.assertTrue(self.events[2]["multi_day"])
        self.assertEqual(self.events[2]["start"][:16], "2027-04-16T12:00")
        self.assertEqual(self.events[3]["start"][11:16], "12:00")

    def test_missing_parts(self):
        e = self.events[3]
        self.assertEqual((e["venue"], e["city"], e["link"], e["cover"]), ("Nowhere", "", None, None))

    def test_area(self):
        area = {"los angeles", "hollywood", "long beach"}
        self.assertTrue(nz.in_area("Hollywood/Los Angeles", area))
        self.assertTrue(nz.in_area("DTLA/Los Angeles", area))
        self.assertFalse(nz.in_area("San Diego", area))
        self.assertFalse(nz.in_area("", area))


class Select(unittest.TestCase):
    """What the reader keeps: tracked artists' shows, and nights at the owner's venues."""

    AREA = {"los angeles", "hollywood"}
    VENUES = {"fonda theatre": "The Fonda Theatre", "gold diggers": "Gold-Diggers", "1720": "1720"}
    ARTISTS = [{"name": "Four Tet"}, {"name": "DJ Harvey", "allow_festivals": True}]

    def ev(self, title, venue, city="Hollywood/Los Angeles", multi_day=False):
        return {"title": title, "venue": venue, "city": city, "start": "2027-03-05T21:00:00-08:00",
                "multi_day": multi_day, "cover": None, "link": None}

    def keep(self, *events):
        return nz.select(list(events), self.ARTISTS, self.AREA, self.VENUES)

    def test_venue_key(self):
        self.assertEqual(nz.venue_key("The Fonda Theatre"), "fonda theatre")
        self.assertEqual(nz.venue_key("Gold-Diggers"), nz.venue_key("Gold Diggers"))
        self.assertEqual(nz.venue_key("The"), "the")

    def test_night_at_a_listed_venue(self):
        shows, _, _, unsure = self.keep(self.ev("Some DJ", "Fonda Theatre"), self.ev("Another DJ", "Gold Diggers"))
        self.assertEqual([s["at_venue"] for s in shows], ["The Fonda Theatre", "Gold-Diggers"])
        self.assertEqual([s["tracked"] for s in shows], [[], []])
        self.assertEqual(unsure, [])

    def test_other_venues_are_dropped(self):
        shows, _, _, _ = self.keep(self.ev("Some DJ", "Some Club"))
        self.assertEqual(shows, [])

    def test_tracked_artist_elsewhere_is_kept(self):
        shows, _, _, _ = self.keep(self.ev("Four Tet b2b Someone", "Some Club"))
        self.assertEqual((shows[0]["tracked"], shows[0]["at_venue"]), (["Four Tet"], None))

    def test_tracked_artist_at_a_listed_venue(self):
        shows, _, _, _ = self.keep(self.ev("Four Tet", "1720"))
        self.assertEqual((shows[0]["tracked"], shows[0]["at_venue"]), (["Four Tet"], "1720"))

    def test_same_name_outside_the_area_is_not_the_venue(self):
        shows, _, _, _ = self.keep(self.ev("Some DJ", "Fonda Theatre", city="San Diego"))
        self.assertEqual(shows, [])

    def test_a_longer_name_is_reported_not_counted(self):
        shows, _, _, unsure = self.keep(self.ev("Some DJ", "1720 Warehouse Annex"))
        self.assertEqual(shows, [])
        self.assertEqual(unsure, ["1720 Warehouse Annex (Hollywood/Los Angeles) for 1720"])

    def test_no_festivals_at_venues(self):
        shows, _, _, _ = self.keep(self.ev("Winter Fest: Many DJs", "1720"), self.ev("Weekender", "1720", multi_day=True))
        self.assertEqual(shows, [])

    def test_tribute_night(self):
        # A tribute isn't the tracked artist; at a listed venue it is still a night there.
        shows, _, _, _ = self.keep(self.ev("Four Tet Tribute Night", "Some Club"), self.ev("Four Tet Tribute Night", "1720"))
        self.assertEqual([(s["tracked"], s["at_venue"]) for s in shows], [([], "1720")])


if __name__ == "__main__":
    unittest.main()
