"""Checks for how fetchers/venue_pages.py reads Largo at the Coronet's ticket listing, and how
fetchers/live_music.py decides whether a show on it is comedy or a concert. No outside calls: the pages here are
written by hand in the listing's layout, with made-up shows.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import live_music as lm  # noqa: E402
import venue_pages as vp  # noqa: E402


def card(show_id, slug, name, day_label, long_date):
    """One show as the listing lays it out."""
    href = f"/event/{slug}/{show_id}?afflky=largoatthecoronet"
    return (f'<div id="li{show_id}" class="search-event"><div class="img-holder"><div class="get-tickets-overlay">'
            f'<p class="hover-name">{name}</p><p class="hover-date">{day_label}</p><div class="button lrg-btn">'
            f'<a href="{href}" aria-label="Buy tickets for {name} on {long_date}">GET TICKETS</a></div></div>'
            f'<img src="https://images.example/x" alt="{name}-img" /><div class="event-date">{day_label}</div></div>'
            f'<div class="event-info" onclick="window.location=\'{href}\';"><div class="event-name">{name}</div>'
            f'<div class="event-location">Los Angeles, CA </div><div class="clear-b"> </div></div>'
            f'<div class="card-cta"><button class="btn-buy">Buy Tickets</button></div><div class="clear-b"> </div></div>')


def listing(*cards):
    return '<html><body><div class="events-grid"> ' + "".join(cards) + "</div></body></html>"


def show_page(time="08:00PM", place=" at Largo at the Coronet"):
    return ("<html><script>dataLayer.push({ 'clientName': 'Largo At The Coronet', 'eventID': '1', 'eventName': 'A Show', "
            f"'eventDate': 'January 5, 2027', 'eventDay': 'Tuesday', 'eventTime': '{time}', 'eventLocation': '{place}' ,"
            "'event': 'eventDetails' });</script></html>")


TWO = listing(card("101", "a-comic-and-friends", "A Comic &amp; Friends", "Tuesday, January 05", "January 05 2027"),
              card("102", "a-band-on-tour", "A Band on Tour", "Wednesday, January 06", "January 06 2027"))


class Listing(unittest.TestCase):
    def test_reads_each_show(self):
        self.assertEqual(vp.largo_listing(TWO), [
            {"id": "101", "title": "A Comic & Friends", "day": "2027-01-05",
             "link": "https://wl.eventim.us/event/a-comic-and-friends/101?afflky=largoatthecoronet"},
            {"id": "102", "title": "A Band on Tour", "day": "2027-01-06",
             "link": "https://wl.eventim.us/event/a-band-on-tour/102?afflky=largoatthecoronet"},
        ])

    def test_a_title_with_on_in_it(self):
        page = listing(card("103", "notes-on-a-year", "Notes on a Year", "Friday, January 08", "January 08 2027"))
        self.assertEqual(vp.largo_listing(page)[0]["title"], "Notes on a Year")
        self.assertEqual(vp.largo_listing(page)[0]["day"], "2027-01-08")

    def test_a_show_listed_twice_counts_once(self):
        one = card("101", "a-comic-and-friends", "A Comic", "Tuesday, January 05", "January 05 2027")
        self.assertEqual(len(vp.largo_listing(listing(one, one))), 1)

    def test_a_page_with_no_shows(self):
        self.assertEqual(vp.largo_listing("<html><body>Please wait</body></html>"), [])
        self.assertEqual(vp.largo_listing(listing('<div id="li9" class="search-event"><p>no link here</p></div>')), [])


class ShowPage(unittest.TestCase):
    def test_time(self):
        for said, time in [("08:00PM", "20:00"), ("7:30PM", "19:30"), ("12:00PM", "12:00"), ("12:30AM", "00:30"),
                           ("09:30 pm", "21:30")]:
            self.assertEqual(vp.largo_show_page(show_page(said))["time"], time, said)

    def test_place(self):
        self.assertEqual(vp.largo_show_page(show_page())["place"], "Largo at the Coronet")
        self.assertEqual(vp.largo_show_page(show_page(place=" at Another Theater"))["place"], "Another Theater")

    def test_a_page_without_a_time(self):
        self.assertIsNone(vp.largo_show_page("<html><title>You are in the waiting room</title></html>"))
        self.assertIsNone(vp.largo_show_page(show_page("25:00PM")))


class Rows(unittest.TestCase):
    def setUp(self):
        self.listed = vp.largo_listing(TWO)

    def test_time_from_the_shows_page(self):
        rows, assumed, elsewhere = vp.largo_rows(self.listed, {"101": {"time": "19:00", "place": "Largo at the Coronet"}})
        self.assertEqual(rows[0]["start"], "2027-01-05T19:00:00-08:00")
        self.assertNotIn("time_assumed", rows[0])
        self.assertEqual(rows[0]["link"], self.listed[0]["link"])
        # The second show's page hasn't been read: the usual 8 PM, marked.
        self.assertEqual(rows[1]["start"], "2027-01-06T20:00:00-08:00")
        self.assertTrue(rows[1]["time_assumed"])
        self.assertEqual(assumed, ["A Band on Tour (2027-01-06)"])
        self.assertEqual(elsewhere, [])

    def test_a_show_somewhere_else_is_left_out(self):
        rows, _, elsewhere = vp.largo_rows(self.listed, {"102": {"time": "20:00", "place": "Another Theater"}})
        self.assertEqual([r["title"] for r in rows], ["A Comic & Friends"])
        self.assertEqual(elsewhere, ["A Band on Tour (2027-01-06, at Another Theater)"])

    def test_no_kind_unless_the_title_says(self):
        rows, _, _ = vp.largo_rows(self.listed, {})
        self.assertEqual([r["kind"] for r in rows], [None, None])


class Requests(unittest.TestCase):
    """How many pages a run asks for."""

    def run_reader(self, cards, pages, today=date(2027, 1, 1), answers=None):
        asked = []

        def get(url):
            asked.append(url)
            if url.endswith("/largoatthecoronet"):
                return listing(*cards)
            answer = (answers or {}).get(url.split("/")[-1].split("?")[0], show_page())
            if isinstance(answer, Exception):
                raise answer
            return answer

        with mock.patch.object(vp, "get", get), mock.patch("sys.stderr"):
            rows = vp.largo(today, pages)
        return rows, asked[1:]

    def many(self, n, start_day=2):
        return [card(str(200 + i), f"show-{i}", f"Show {i}", "x", f"January {start_day + i:02d} 2027") for i in range(n)]

    def test_each_shows_page_is_read_once(self):
        pages = {}
        rows, asked = self.run_reader(self.many(3), pages)
        self.assertEqual(len(asked), 3)
        self.assertEqual(set(pages), {"200", "201", "202"})
        self.assertFalse(any(r.get("time_assumed") for r in rows))
        _, asked = self.run_reader(self.many(3), pages)
        self.assertEqual(asked, [])

    def test_no_more_than_the_limit_a_run_nearest_first(self):
        pages = {}
        rows, asked = self.run_reader(list(reversed(self.many(11))), pages)
        self.assertEqual(len(asked), vp.LARGO_PAGES_PER_RUN)
        self.assertEqual(set(pages), {str(200 + i) for i in range(vp.LARGO_PAGES_PER_RUN)})
        self.assertEqual(sum(1 for r in rows if r.get("time_assumed")), 11 - vp.LARGO_PAGES_PER_RUN)

    def test_shows_far_ahead_wait(self):
        far = [card("300", "later", "Later", "x", "March 01 2027")]
        rows, asked = self.run_reader(far, {})
        self.assertEqual(asked, [])
        self.assertTrue(rows[0]["time_assumed"])

    def test_a_refused_page_ends_the_page_reads(self):
        pages = {}
        rows, asked = self.run_reader(self.many(4), pages, answers={"201": ValueError("the site didn't send the page: HTTP 403")})
        self.assertEqual(len(asked), 2)  # the first was read, the second refused, the rest left for another day
        self.assertEqual(set(pages), {"200"})
        self.assertEqual(len(rows), 4)

    def test_a_waiting_room_ends_the_page_reads(self):
        pages = {}
        _, asked = self.run_reader(self.many(3), pages, answers={"200": "<html><title>Waiting room</title></html>"})
        self.assertEqual(len(asked), 1)
        self.assertEqual(pages, {})

    def test_shows_gone_from_the_listing_are_forgotten(self):
        pages = {"199": {"time": "20:00", "place": "Largo at the Coronet"}}
        self.run_reader(self.many(1), pages)
        self.assertEqual(set(pages), {"200"})


class ComedyOrConcert(unittest.TestCase):
    """page_row_kind(kind, by_default, on_jambase, default_kind, checkable) -> (kind, unconfirmed)."""

    def test_largo_is_comedy_unless_jambase_has_the_concert(self):
        self.assertEqual(lm.page_row_kind("music", True, False, "comedy", True), ("comedy", False))
        self.assertEqual(lm.page_row_kind("music", True, True, "comedy", True), ("music", False))

    def test_comedy_even_when_jambase_cant_be_checked(self):
        self.assertEqual(lm.page_row_kind("music", True, False, "comedy", False), ("comedy", False))

    def test_something_said_what_it_is(self):
        # A hand correction, a tracked artist or a word in the title: by_default is false, so the kind stands.
        self.assertEqual(lm.page_row_kind("music", False, False, "comedy", True), ("music", False))
        self.assertEqual(lm.page_row_kind("trivia", False, False, "comedy", True), ("trivia", False))

    def test_other_venues_keep_the_cross_check(self):
        self.assertEqual(lm.page_row_kind("music", True, False, None, True), ("music", True))
        self.assertEqual(lm.page_row_kind("music", True, False, None, False), ("music", False))
        self.assertEqual(lm.page_row_kind("music", True, True, None, True), ("music", False))

    def test_the_real_venue_list(self):
        venues, *_ = lm.load_venues()
        kinds = {v["name"]: v["default_kind"] for v in venues if v.get("default_kind")}
        self.assertEqual(kinds, {"Largo at the Coronet": "comedy"})


if __name__ == "__main__":
    unittest.main()
