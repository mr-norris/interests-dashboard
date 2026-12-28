"""Brain Dead Studios' screenings (listings, coming_soon and with_page in fetchers/repertory.py): the ticketing
system's feed gives the list, and the cinema's "coming soon" page adds each film's format, its sold-out mark and
the events the feed leaves out."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import repertory  # noqa: E402

FEED = {"theater_name": "Brain Dead Studios",
        "movies": [{"movie_id": 1, "movie_name": "Fight Club", "release_year": "1999"},
                   {"movie_id": 2, "movie_name": "Sell Your House &amp; Last Stop in Yuma County", "release_year": ""},
                   {"movie_id": 3, "movie_name": "Chungking Express", "release_year": "1994"}],
        "showtimes": [{"movie_id": 1, "qualifier": "", "datetime": "20261230193000", "purchase_url": "https://example.test/purchase/11/"},
                      {"movie_id": 2, "qualifier": "", "datetime": "20270120183000", "purchase_url": "https://tickets.test/e?a=1&amp;b=2"},
                      {"movie_id": 3, "qualifier": "", "datetime": "20261227201500", "purchase_url": "https://example.test/purchase/9/"},
                      {"movie_id": 99, "qualifier": "", "datetime": "20261231193000", "purchase_url": "https://example.test/purchase/12/"},
                      {"movie_id": 1, "qualifier": "", "datetime": "not a time", "purchase_url": "https://example.test/purchase/13/"}]}


def block(title, stamp, link, label, fmt=None):
    spec = f'<span><span class="show-spec-label">Format:</span> {fmt}</span>' if fmt else ""
    return (f'<h2 class="show-title"><a class="title" href="https://example.test/movies/x/">{title}</a></h2>'
            f'<ol class="showtimes showtime-button-row"> <li data-date="{stamp}" > <a href="{link}" rel="nofollow" title="" '
            f'data-showtime_id="1" class="showtime"> {label} </a> </li> </ul> <p class="show-specs"> '
            f'<span><span class="show-spec-label">Run Time:</span> 100 min.</span> {spec}</p>')


DEC_30, JAN_4, JAN_20 = 1798628400, 1799060400, 1800442800  # 3 AM in Los Angeles on each day, as the page stamps them
PAGE = ("<body>"
        + block("Fight Club", DEC_30, "https://example.test/purchase/11/", "7:30 pm", "35mm")
        + block("Sell Your House &amp; Last Stop in Yuma County", JAN_20, "https://tickets.test/e?a=1&#038;b=2&amp;c=3", "6:30 pm", "DCP")
        + block("A Comedy Special", JAN_4, "https://tickets.test/special", "7:00 pm")
        + "</body>")


class Listings(unittest.TestCase):
    def test_a_showtime_becomes_a_row(self):
        rows = repertory.listings(FEED, "Brain Dead Studios", "https://example.test/")
        self.assertEqual(rows[0]["title"], "Fight Club")
        self.assertEqual(rows[0]["venue"], "Brain Dead Studios")
        self.assertEqual(rows[0]["start"], "2026-12-30T19:30:00-08:00")
        self.assertEqual(rows[0]["link"], "https://example.test/purchase/11/")
        self.assertEqual(rows[0]["year"], 1999)

    def test_a_title_and_link_lose_their_html_escapes(self):
        row = repertory.listings(FEED, "Brain Dead Studios", "https://example.test/")[1]
        self.assertEqual(row["title"], "Sell Your House & Last Stop in Yuma County")
        self.assertEqual(row["link"], "https://tickets.test/e?a=1&b=2")

    def test_a_showtime_with_no_film_or_no_time_is_left_out(self):
        self.assertEqual(len(repertory.listings(FEED, "Brain Dead Studios", "https://example.test/")), 3)


class ComingSoon(unittest.TestCase):
    def test_each_showtime_has_its_title_start_link_and_format(self):
        shown = repertory.coming_soon(PAGE)
        self.assertEqual([(p["title"], p["start"], p["format"]) for p in shown],
                         [("Fight Club", "2026-12-30T19:30:00-08:00", "35mm"),
                          ("Sell Your House & Last Stop in Yuma County", "2027-01-20T18:30:00-08:00", "DCP"),
                          ("A Comedy Special", "2027-01-04T19:00:00-08:00", None)])
        self.assertEqual(shown[0]["link"], "https://example.test/purchase/11/")

    def test_a_show_with_no_tickets_left_is_sold_out(self):
        ld = ('<script type="application/ld+json">{"@graph":[{"@type":"ScreeningEvent","url":"https://example.test/purchase/11/",'
              '"offers":[{"availability":"https://schema.org/SoldOut"}]},{"@type":"ScreeningEvent","url":"https://tickets.test/special",'
              '"offers":[{"availability":"https://schema.org/InStock"}]}]}</script>')
        shown = repertory.coming_soon(ld + PAGE)
        self.assertEqual([p["sold_out"] for p in shown], [True, False, False])

    def test_a_page_with_no_showtimes_gives_nothing(self):
        self.assertEqual(repertory.coming_soon("<body><h1>Coming soon</h1></body>"), [])


class WithPage(unittest.TestCase):
    def setUp(self):
        self.rows = repertory.listings(FEED, "Brain Dead Studios", "https://example.test/")
        self.shown = repertory.coming_soon(PAGE)

    def prints(self, out):
        return {o["title"]: repertory.marks(o["text"])["print"] for o in out}

    def test_a_feed_row_takes_its_format_from_the_page(self):
        out = repertory.with_page(self.rows, self.shown, "Brain Dead Studios")
        self.assertEqual(self.prints(out)["Fight Club"], "35mm")
        self.assertIsNone(self.prints(out)["Sell Your House & Last Stop in Yuma County"])

    def test_an_event_only_on_the_page_is_added(self):
        out = repertory.with_page(self.rows, self.shown, "Brain Dead Studios")
        extra = [o for o in out if o["title"] == "A Comedy Special"]
        self.assertEqual(len(extra), 1)
        self.assertEqual((extra[0]["venue"], extra[0]["start"], extra[0]["link"]),
                         ("Brain Dead Studios", "2027-01-04T19:00:00-08:00", "https://tickets.test/special"))

    def test_a_show_whose_link_differs_between_the_two_is_listed_once(self):
        out = repertory.with_page(self.rows, self.shown, "Brain Dead Studios")
        self.assertEqual(len([o for o in out if o["title"].startswith("Sell Your House")]), 1)
        self.assertEqual(len(out), 4)

    def test_todays_screening_keeps_the_marks_an_earlier_run_gave_it(self):
        earlier = {"https://example.test/purchase/9/": {"print": "35mm", "sold_out": True}}
        out = repertory.with_page(self.rows, self.shown, "Brain Dead Studios", earlier)
        today = [o for o in out if o["title"] == "Chungking Express"][0]
        self.assertTrue(today["sold_out"])
        self.assertEqual(repertory.marks(today["text"])["print"], "35mm")

    def test_without_the_page_the_feed_is_still_listed(self):
        out = repertory.with_page(self.rows, [], "Brain Dead Studios")
        self.assertEqual([o["title"] for o in out], [r["title"] for r in self.rows])
        self.assertTrue(all(o["sold_out"] is False for o in out))


class RealConfig(unittest.TestCase):
    def test_every_cinema_in_the_config_has_a_reader(self):
        import json
        cfg = json.loads((Path(__file__).resolve().parent.parent / "config" / "repertory.json").read_text())
        self.assertEqual([c["name"] for c in cfg["cinemas"] if c["name"] not in repertory.READERS], [])
        self.assertTrue(all(c.get("link", "").startswith("https://") for c in cfg["cinemas"]))


if __name__ == "__main__":
    unittest.main()
