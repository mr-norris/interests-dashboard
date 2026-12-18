"""The Upstairs Comedy Club's reader (comedy_shows.upstairs): its date lines are typed by hand, with the tags
in a different place from one show to the next."""

import sys
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import comedy_shows  # noqa: E402

TODAY = date(2026, 12, 17)


def show(slug, title, line, tixr=None):
    link = f'<a href="https://www.tixr.com/groups/upstairs/events/{tixr}">Tickets</a>' if tixr else ""
    return (f'<h2 class="elementor-heading-title elementor-size-default"><a href="https://theupstairsla.com/{slug}/">{title}</a></h2>'
            f'<div class="elementor-widget-container"><p>{line}</p><p>Join us for a night of laughter.</p>{link}</div>')


def read(*shows):
    with mock.patch.object(comedy_shows, "get", return_value="<html><body>" + "".join(shows) + "</body></html>"):
        return comedy_shows.upstairs(TODAY)


class Upstairs(unittest.TestCase):
    def test_every_way_the_site_writes_the_date_line_is_read(self):
        got = read(
            show("a", "THE UPSTAIRS COMEDY SHOWCASE", "<var>Thu, Dec 17</var> at 7<var>:45 PM PST</var>&nbsp;at&nbsp;<var>The Upstairs&nbsp;</var><em>Comedy Club</em>"),
            show("b", "THE UPSTAIRS COMEDY SHOWCASE", "<var>Fri, Dec 18</var>&nbsp;at 7<var>:45 PM PST</var>&nbsp;at&nbsp;<var>The Upstairs&nbsp;</var>"),
            show("c", "NEW YEARS EVE", "<i>Thu, Dec 31</i> at <var>07:30 PM PST</var> (East coast count down) at <var>The Upstairs </var>"),
            show("d", "NEW YEARS EVE", "<i>Thu, Dec 31</i> at 10<var>:00 PM PST</var> (West coast count down) at <var>The Upstairs </var>"),
            show("e", "SPECIAL EVENT: WILLIE BARCENA", "<i>Sat, March 27</i>&nbsp;at 9<var>:30 PM PST </var>at <var>The Upstairs&nbsp;</var>"),
        )
        self.assertEqual([s["start"] for s in got], [
            "2026-12-17T19:45:00-08:00", "2026-12-18T19:45:00-08:00", "2026-12-31T19:30:00-08:00",
            "2026-12-31T22:00:00-08:00", "2027-03-27T21:30:00-07:00"])

    def test_title_case_and_the_ticket_link(self):
        got = read(show("a", "CHRIS D&#8217;ELIA &#38; FRIENDS", "<var>Sun, Dec 27</var> at 7<var>:00 PM PST</var>", tixr="chris-1"),
                   show("b", "DOUBLE TAKE: A Live Comedy Special Taping", "<i>Sat, Jan 30</i> at <var>06:00 PM PST</var>"))
        self.assertEqual(got[0]["title"], "Chris D’Elia & Friends")
        self.assertEqual(got[0]["link"], "https://www.tixr.com/groups/upstairs/events/chris-1")
        self.assertEqual(got[1]["title"], "DOUBLE TAKE: A Live Comedy Special Taping")
        self.assertEqual(got[1]["link"], "https://theupstairsla.com/b/")

    def test_a_show_with_no_readable_date_is_left_out_and_said_so(self):
        with mock.patch("sys.stderr") as err:
            got = read(show("a", "SHOWCASE", "<var>Thu, Dec 17</var> at 7<var>:45 PM PST</var>"),
                       show("b", "SHOWCASE", "<var>Fri, Dec 18</var> at 8<var>:00 PM PST</var>"),
                       show("c", "MYSTERY NIGHT", "Date to be announced"))
        self.assertEqual(len(got), 2)
        self.assertIn("1 of 3 shows", "".join(c.args[0] for c in err.write.call_args_list))

    def test_a_page_where_most_dates_cannot_be_read_fails(self):
        with mock.patch("sys.stderr"), self.assertRaises(ValueError):
            read(show("a", "SHOWCASE", "<var>Thu, Dec 17</var> at 7<var>:45 PM PST</var>"),
                 show("b", "ONE", "Soon"), show("c", "TWO", "Soon"))


if __name__ == "__main__":
    unittest.main()
