"""Checks for fetchers/skylight_books.py: reading the store's RSVP listing, which of its events are talks to
show, and their rows in the merged list. No outside calls; the listing below is hand-written in the page's
layout with made-up events.

Run from the repository root:  python3 -m unittest discover tests
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetchers"))

import live_music as lm  # noqa: E402
import skylight_books as sb  # noqa: E402

CFG = {"listing": "https://example.org/host/skylight-books", "venue": "Skylight Books", "neighborhood": "Los Feliz",
       "address": "1818 N Vermont Ave"}
STORE = {"@type": "Place", "name": "Skylight Books",
         "address": {"@type": "PostalAddress", "streetAddress": "1818 N Vermont Ave, Los Angeles, CA 90027, USA"}}
FREE = [{"@type": "AggregateOffer", "offerCount": 1, "availability": "InStock"},
        {"@type": "Offer", "name": "Free RSVP", "price": 0, "availability": "InStock"}]


def item(name, start, slug="rsvp-someone", **over):
    ev = {"@context": "https://schema.org", "@type": "Event", "name": name, "url": f"https://example.org/{slug}",
          "startDate": start, "endDate": start, "location": STORE,
          "eventStatus": "https://schema.org/EventScheduled",
          "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
          "description": "RSVP on a ticketing site.", "offers": FREE}
    ev.update(over)
    return ev


def page(*items):
    profile = {"@context": "https://schema.org", "@type": "ProfilePage", "mainEntity": {"@type": "Organization", "name": "Skylight Books"}}
    lst = {"@context": "https://schema.org", "@type": "ItemList",
           "itemListElement": [{"@type": "ListItem", "position": i, "item": it} for i, it in enumerate(items)]}
    return ("<html><head><title>Skylight Books</title>"
            f'<script type="application/ld+json">{json.dumps(profile)}</script>'
            f'<script type="application/ld+json">{json.dumps(lst)}</script>'
            "</head><body><button>Load more</button></body></html>")


READING = item("RSVP for Ada Example at Skylight Books 1/12/27", "2027-01-12T19:00:00-0800", "rsvp-example")
OLD = item("RSVP for Past Person at Skylight Books 9/29/26", "2026-09-29T19:00:00-0700", "rsvp-past")


class Listing(unittest.TestCase):
    def test_reads_each_event(self):
        found = sb.listing(page(OLD, READING))
        self.assertEqual(len(found), 2)
        ev = found[1]
        self.assertEqual(ev["name"], "RSVP for Ada Example at Skylight Books 1/12/27")
        self.assertEqual(ev["start"].isoformat(), "2027-01-12T19:00:00-08:00")
        self.assertEqual(ev["link"], "https://example.org/rsvp-example")
        self.assertTrue(ev["scheduled"] and ev["in_person"] and ev["free"])
        self.assertIn("1818 N Vermont Ave", ev["street"])

    def test_a_page_with_no_list_has_no_events(self):
        self.assertEqual(sb.listing("<html><title>Just a moment...</title></html>"), [])
        self.assertEqual(sb.listing('<script type="application/ld+json">{not json</script>'), [])

    def test_times(self):
        self.assertEqual(sb.start_time("2027-07-06T19:00:00-0700").isoformat(), "2027-07-06T19:00:00-07:00")
        self.assertEqual(sb.start_time("2027-01-12T19:00:00-08:00").isoformat(), "2027-01-12T19:00:00-08:00")
        self.assertEqual(sb.start_time("2027-01-13T03:00:00.000Z").isoformat(), "2027-01-12T19:00:00-08:00")
        self.assertEqual(sb.start_time("2027-01-12T19:00").isoformat(), "2027-01-12T19:00:00-08:00")
        self.assertIsNone(sb.start_time("2027-01-12"))
        self.assertIsNone(sb.start_time(None))

    def test_a_paid_listing_is_not_free(self):
        paid = item("RSVP for Ada Example at Skylight Books", "2027-01-12T19:00:00-0800",
                    offers=[{"@type": "Offer", "name": "Book and seat", "price": 32}])
        self.assertFalse(sb.listing(page(paid))[0]["free"])
        self.assertFalse(sb.listing(page(item("RSVP for A at Skylight Books", "2027-01-12T19:00:00-0800", offers=[])))[0]["free"])


class WhoItIsFor(unittest.TestCase):
    def test_the_stores_rsvp_titles(self):
        self.assertEqual(sb.rsvp_for("RSVP for Thomas Example at Skylight Books 1/13/27", "Skylight Books"), "Thomas Example")
        self.assertEqual(sb.rsvp_for("RSVP for Hernandez Brothers at Skylight Books", "Skylight Books"), "Hernandez Brothers")
        self.assertEqual(sb.rsvp_for("rsvp for A. Writer w/ B. Friend at skylight books 2/4", "Skylight Books"), "A. Writer w/ B. Friend")

    def test_anything_else_is_not_an_rsvp(self):
        self.assertIsNone(sb.rsvp_for("At Skylight: Tarot Readings with Someone!", "Skylight Books"))
        self.assertIsNone(sb.rsvp_for("RSVP for Someone at Another Store 1/13/27", "Skylight Books"))
        self.assertIsNone(sb.rsvp_for("Tickets for Someone at Skylight Books 1/13/27", "Skylight Books"))


class WhichEvents(unittest.TestCase):
    def sort(self, *items, today="2027-01-01"):
        return sb.sort_events(sb.listing(page(*items)), CFG, today)

    def test_a_reading_is_kept_under_the_authors_name(self):
        shows, left = self.sort(OLD, READING)
        self.assertEqual(shows, [{"title": "Ada Example", "venue": "Skylight Books", "start": "2027-01-12T19:00:00-08:00",
                                  "link": "https://example.org/rsvp-example", "neighborhood": "Los Feliz", "cover": "Free"}])
        self.assertEqual(left, [])  # the September event is past: dropped without a word

    def test_left_out_with_why(self):
        tarot = item("At Skylight: Tarot Readings with Someone!", "2027-01-10T12:00:00-0800")
        off = item("RSVP for B at Skylight Books 1/11/27", "2027-01-11T19:00:00-0800",
                   eventStatus="https://schema.org/EventCancelled")
        online = item("RSVP for C at Skylight Books 1/12/27", "2027-01-12T19:00:00-0800",
                      eventAttendanceMode="https://schema.org/OnlineEventAttendanceMode")
        away = item("RSVP for D at Skylight Books 1/13/27", "2027-01-13T19:00:00-0800",
                    location={"@type": "Place", "name": "A Theater", "address": {"streetAddress": "1 Main St, Los Angeles, CA"}})
        untimed = item("RSVP for E at Skylight Books 1/14/27", "2027-01-14")
        shows, left = self.sort(tarot, off, online, away, untimed, READING)
        self.assertEqual([s["title"] for s in shows], ["Ada Example"])
        self.assertEqual([(x["date"], x["why"].split(":")[0]) for x in left], [
            ("2027-01-10", "not named as an RSVP for someone at the store"), ("2027-01-11", "not marked as scheduled"),
            ("2027-01-12", "not in person"), ("2027-01-13", "not at the store"), ("2027-01-14", "no time of day")])

    def test_in_date_order_and_no_cover_when_paid(self):
        later = item("RSVP for Zed at Skylight Books 1/20/27", "2027-01-20T19:00:00-0800", offers=[{"@type": "Offer", "price": 10}])
        shows, _ = self.sort(later, READING)
        self.assertEqual([s["title"] for s in shows], ["Ada Example", "Zed"])
        self.assertNotIn("cover", shows[1])

    def test_today_is_kept(self):
        shows, _ = self.sort(READING, today="2027-01-12")
        self.assertEqual(len(shows), 1)
        self.assertEqual(self.sort(READING, today="2027-01-13")[0], [])


class Settings(unittest.TestCase):
    def test_the_real_file_passes(self):
        cfg = sb.settings(json.loads((ROOT / "config" / "skylight-books.json").read_text()))
        self.assertEqual((cfg["venue"], cfg["neighborhood"]), ("Skylight Books", "Los Feliz"))
        self.assertTrue(cfg["listing"].startswith("https://"))

    def test_a_missing_field_stops_the_job(self):
        for key in ("listing", "venue", "neighborhood", "address"):
            with self.assertRaises(SystemExit) as stop:
                sb.settings({k: v for k, v in CFG.items() if k != key})
            self.assertIn(key, str(stop.exception))
        with self.assertRaises(SystemExit):
            sb.settings({**CFG, "listing": "http://example.org/host"})
        with self.assertRaises(SystemExit):
            sb.settings([])


class MergedRows(unittest.TestCase):
    NIGHTS = [{"title": "Ada Example", "venue": "Skylight Books", "start": "2027-01-12T19:00:00-08:00",
               "link": "https://example.org/rsvp-example", "neighborhood": "Los Feliz", "cover": "Free"},
              {"title": "Zed", "venue": "Skylight Books", "start": "2027-01-20T19:00:00-08:00", "link": None, "neighborhood": "Los Feliz"}]

    def rows(self, manual=frozenset()):
        return lm.club_rows(self.NIGHTS, "2027-01-08", "2027-01-15", set(manual), [], {"losfeliz": "Los Feliz"},
                            source="skylight books")

    def test_a_talk_inside_the_week_with_its_own_neighborhood(self):
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["title"], row["venue"], row["kind"], row["source"], row["cover"]),
                         ("Ada Example", "Skylight Books", "talk", "skylight books", "Free"))
        self.assertEqual(row["hood"], "Los Feliz")
        self.assertEqual(row["link"], "https://example.org/rsvp-example")

    def test_a_hand_entered_show_that_night_wins(self):
        self.assertEqual(self.rows({("2027-01-12", lm.venue_key("Skylight Books"))}), [])

    def test_a_tracked_authors_talk_is_kept_past_the_week_for_my_picks(self):
        rows = lm.club_rows(self.NIGHTS, "2027-01-08", "2027-01-15", set(), [], {}, artists=[{"name": "Zed"}])
        self.assertEqual([(r["title"], r["tracked"], r["kind"]) for r in rows],
                         [("Ada Example", [], "talk"), ("Zed", ["Zed"], "talk")])

    def test_the_clubs_rows_keep_their_source(self):
        rows = lm.club_rows([{"title": "A Talk", "venue": "The Adventurers' Club", "start": "2027-01-14T18:00:00-08:00",
                              "link": None, "neighborhood": "Lincoln Heights"}],
                            "2027-01-08", "2027-01-15", set(), [], {"lincolnheights": "Lincoln Heights"})
        self.assertEqual((rows[0]["source"], rows[0]["cover"]), ("adventurers club", None))


if __name__ == "__main__":
    unittest.main()
