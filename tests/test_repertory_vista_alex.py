"""The Vista's show times page (show_times) and the Alex Theatre's film pages (film_page) in fetchers/repertory.py."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import repertory  # noqa: E402

LIST = "https://example.test/sessions/"


def ld(data):
    return f'<script type="application/ld+json">\n{json.dumps(data)}\n</script>'


def film(title, day, *times, line=""):
    lis = "".join(f'<li> <a class="sold-out-session"><time>{t[:-1]}</time></a> <span class="screen-attribute tickets-sold-out">SOLD OUT</span></li>'
                  if t.endswith("*") else f'<li> <a href="x"> <time>{t}</time> </a> </li>' for t in times)
    return (f'<div\n        class="film "\n id=""> <h3 class="title">\n {title}\n </h3> <p><span class="censor">R</span>{line}</p>'
            f'<div class="date-container"><h4 class="date">{day}</h4><ul class="session-times">{lis}</ul></div></div>')


def event(name, start, n):
    return {"@type": "VisualArtsEvent", "name": name, "startDate": start, "url": f"https://example.test/purchase/{n}"}


VISTA = (ld({"@type": "MovieTheater", "name": "VISTA THEATER"})
         + ld([event("A New Film 35mm", "2026-12-30T15:00:00-08:00", 1), event("A New Film 35mm", "2026-12-30T19:30:00-08:00", 2),
               event("Pulp Fiction (16mm)", "2027-01-02T20:00:00-08:00", 3), event("Winter Kills/High Anxiety", "2027-01-05T14:00:00-08:00", 4),
               event("Coffy", "2027-01-01T23:59:00-08:00", 5), event("No start", "", 6)])
         + film("A New Film 35mm", "Wednesday 30, December", "3:00 PM", "7:30 PM*")
         + film("Pulp Fiction (16mm)", "Saturday 2, January", "8:00 PM", line="Video Archives 16mm Screening")
         + film("Winter Kills/High Anxiety", "Tuesday 5, January", "2:00 PM", line="Video Archives 16mm and VHS Screening")
         + film("Coffy", "Friday 1, January", "11:59 PM"))


class Vista(unittest.TestCase):
    def setUp(self):
        self.rows = repertory.show_times(VISTA, "Vista Theater", LIST)

    def test_each_showing_is_a_row_with_its_own_ticket_link(self):
        self.assertEqual(len(self.rows), 5)
        self.assertEqual((self.rows[0]["start"], self.rows[0]["link"]), ("2026-12-30T15:00:00-08:00", "https://example.test/purchase/1"))

    def test_the_film_format_moves_from_the_title_to_the_print_mark(self):
        self.assertEqual([r["title"] for r in self.rows[:3]], ["A New Film", "A New Film", "Pulp Fiction"])
        self.assertEqual([repertory.marks(r["text"])["print"] for r in self.rows], ["35mm", "35mm", "16mm", "16mm", None])

    def test_only_the_sold_out_showing_is_marked_and_it_links_to_the_list(self):
        self.assertEqual([r["sold_out"] for r in self.rows], [False, True, False, False, False])
        self.assertEqual(self.rows[1]["link"], LIST)

    def test_the_small_room_is_a_room_of_the_vista(self):
        self.assertEqual([r["venue"] for r in self.rows], ["Vista Theater", "Vista Theater", "Vista Theater · Video Archives",
                                                           "Vista Theater · Video Archives", "Vista Theater"])
        self.assertEqual([r["note"] for r in self.rows], [None, None, None, "VHS", None])

    def test_a_page_with_no_list_gives_nothing(self):
        self.assertEqual(repertory.show_times("<html></html>", "Vista Theater", LIST), [])


THEATER = {"@context": "https://schema.org", "@type": "MovieTheater", "name": "The Alex"}


def showing(n, start, stock="InStock"):
    return {"@type": "ScreeningEvent", "name": "Dune: Part Three", "startDate": start, "url": f"https://example.test/{n}/",
            "offers": {"@type": "Offer", "availability": f"https://schema.org/{stock}"}}


class Alex(unittest.TestCase):
    def test_a_films_showings(self):
        page = ld(THEATER) + ld({"@graph": [{"@type": "Movie", "name": "Dune: Part Three"}, THEATER,
                                            showing(1, "2026-12-30T16:05:00-08:00"), showing(2, "2026-12-31T03:00:00+00:00", "SoldOut")]})
        rows = repertory.film_page(page, "Alex Theatre", "https://example.test/")
        self.assertEqual([(r["title"], r["venue"], r["start"], r["link"], r["sold_out"]) for r in rows],
                         [("Dune: Part Three", "Alex Theatre", "2026-12-30T16:05:00-08:00", "https://example.test/1/", False),
                          ("Dune: Part Three", "Alex Theatre", "2026-12-30T19:00:00-08:00", "https://example.test/2/", True)])

    def test_a_film_with_no_showtimes_yet_gives_none(self):
        self.assertEqual(repertory.film_page(ld(THEATER) + ld({"@type": "Movie", "name": "Later"}), "Alex Theatre", ""), [])

    def test_another_page_in_its_place_is_an_error(self):
        with self.assertRaises(ValueError):
            repertory.film_page("<html><title>One moment</title></html>", "Alex Theatre", "")

    def test_a_conversation_marks_a_guest(self):
        self.assertTrue(repertory.marks("The Prestige Advance Screening + Conversation w/ Christopher Nolan")["guest"])


if __name__ == "__main__":
    unittest.main()
