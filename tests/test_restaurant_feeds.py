"""The feeds read beside Eater LA's (`more_feeds` in config/restaurants.json, fetchers/restaurants.py)."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetchers"))

import date_night  # noqa: E402
import restaurants  # noqa: E402

HOODS = restaurants.load_eastside()
FEEDS = {f["source_name"]: f for f in json.loads((ROOT / "config" / "restaurants.json").read_text())["more_feeds"]}  # the real settings
FEED = FEEDS["L.A. TACO"]
PLACES = [
    {"name": "Zizou", "list": "Restaurants", "neighborhood": "Lincoln Heights"},
    {"name": "Taco Zone", "list": "Quick Bites", "neighborhood": "Echo Park"},
]


def item(title, tags=(), link="https://lataco.com/a-story"):
    return {"title": title, "link": link, "published": "2026-12-01T20:00:00+00:00", "categories": ["Food", *tags]}


def story(*args, **kw):
    return restaurants.feature_story(item(*args, **kw), FEED, HOODS, PLACES)[0]


def closing(*args, **kw):
    return restaurants.feature_story(item(*args, **kw), FEED, HOODS, PLACES)[1]


class ParseRss(unittest.TestCase):
    def test_a_story_is_read(self):
        xml = """<rss><channel><title>Food</title><item><title>Tacos &#038; Beer</title><link>https://lataco.com/x</link>
            <pubDate>Tue, 22 Dec 2026 20:35:00 +0000</pubDate><category><![CDATA[Food]]></category>
            <category><![CDATA[Silver Lake]]></category></item>
            <item><title>No link</title></item></channel></rss>""".encode()
        self.assertEqual(restaurants.parse_rss(xml), [{"title": "Tacos & Beer", "link": "https://lataco.com/x",
                         "published": "2026-12-22T20:35:00+00:00", "categories": ["Food", "Silver Lake"]}])

    def test_an_empty_feed_is_an_error(self):
        with self.assertRaises(ValueError):
            restaurants.parse_rss(b"<rss><channel/></rss>")


class FeatureStory(unittest.TestCase):
    def test_a_neighborhood_in_the_headline_counts(self):
        s = story("Before One of Mexico’s Best Chefs Opens His Arts District Restaurant Next Week")
        self.assertEqual((s["kind"], s["eastside"], s["source"]), ("Feature", ["Downtown LA"], "L.A. TACO"))

    def test_a_neighborhood_tag_counts(self):
        self.assertEqual(story("NELA’s Most Coveted Swedish Pastries", ["Highland Park", "NELA"])["eastside"], ["Highland Park"])

    def test_a_neighborhood_in_the_web_address_counts(self):
        self.assertEqual(story("A New Bakery", link="https://lataco.com/bakery-eagle-rock")["eastside"], ["Eagle Rock"])

    def test_elsewhere_is_left_out(self):
        self.assertIsNone(story("A New Backyard-Only Brazilian Steakhouse Opens In Pasadena"))
        self.assertIsNone(story("A Restaurant Opens", ["Downtown"]))  # bare "Downtown" doesn't count

    def test_two_tags_side_by_side_do_not_make_a_name(self):
        self.assertIsNone(story("A New Bar", ["silver", "lake"]))

    def test_guides_news_and_opinion_are_left_out(self):
        for tag in ("L.A. Taco Guides", "guides", "News", "Opinion"):
            self.assertIsNone(story("13 Best Donut Shops, From Long Beach to Eagle Rock", [tag]), tag)

    def test_a_listed_place_is_not_a_new_lead(self):
        self.assertIsNone(story("Behold Lincoln Heights’ Moroccan Fried Sardine Taco", ["Zizou"]))

    def test_a_listed_place_somewhere_else_does_not_hide_a_new_one(self):
        self.assertEqual(story("Try a Pop-Up at Zizou Before Its Chef Opens an Arts District Restaurant")["eastside"], ["Downtown LA"])

    def test_only_headline_date_kind_and_link_are_kept(self):
        self.assertEqual(set(story("A New Bar In Echo Park")), {"title", "link", "published", "kind", "eastside", "source"})


class OtherFeeds(unittest.TestCase):
    def kept(self, title, source="Time Out", paused=(), link="https://www.timeout.com/los-angeles/news/x"):
        return restaurants.feature_story({**item(title, link=link), "categories": []}, FEEDS[source], HOODS, PLACES, paused)[0]

    def test_time_out_needs_a_food_word(self):
        self.assertIsNotNone(self.kept("Silver Lake’s new Thai spot has 12 ways to do pad Thai"))
        self.assertIsNotNone(self.kept("The century-old Original Pantry Cafe will reopen in downtown L.A."))
        self.assertIsNone(self.kept("More than 600 original manga drawings are coming to this Downtown L.A. museum"))
        self.assertIsNotNone(self.kept("Oriel in Chinatown", link="https://www.timeout.com/los-angeles/bars/oriel"))

    def test_best_of_lists_are_left_out_but_a_best_new_place_is_not(self):
        for title in ("The 13 best pizza spots in Silver Lake", "Best Restaurants in Echo Park (2026)", "Where to Eat in Chinatown"):
            self.assertIsNone(self.kept(title, "Food Journal Magazine"), title)
        self.assertIsNotNone(self.kept("One of L.A.’s Best Chefs Opens in Echo Park", "Food Journal Magazine"))

    def test_a_paused_place_is_not_a_new_lead(self):
        paused = [{"name": "Camélia", "list": "Restaurants", "neighborhood": "Downtown LA"}]
        self.assertIsNone(self.kept("Camélia Adds a Bar in the Arts District", paused=paused))

    def test_a_last_dinner_or_last_call_is_a_closing(self):
        for title in ("Taco Zone Will Serve Its Last Dinner on January 10", "Taco Zone Announces Last Call"):
            c = restaurants.feature_story(item(title), FEEDS["Food Journal Magazine"], HOODS, PLACES)[1]
            self.assertEqual([p["name"] for p in c["places"]], ["Taco Zone"], title)


class Closing(unittest.TestCase):
    def test_a_closing_story_naming_a_listed_place_is_flagged(self):
        c = closing("Taco Zone Closes In Echo Park")
        self.assertEqual(([p["name"] for p in c["places"]], c["source"]), (["Taco Zone"], "L.A. TACO"))

    def test_an_obituary_counts_and_the_name_can_be_a_tag(self):
        self.assertEqual([p["name"] for p in closing("An Echo Park Legend, 1968-2026", ["Obituary", "taco zone"])["places"]], ["Taco Zone"])

    def test_a_closing_is_never_a_lead(self):
        self.assertIsNone(story("A Silver Lake Bar Shutters"))
        self.assertIsNone(closing("A Silver Lake Bar Shutters"))


class Fetch(unittest.TestCase):
    EATER = [{"title": "A Bar Opens in Echo Park", "link": "https://la.eater.com/a", "published": "2099-01-01T00:00:00+00:00",
              "categories": ["LA Restaurant Openings"]}]

    def test_the_second_feed_failing_leaves_eater_alone(self):
        with mock.patch.object(restaurants, "read_feed", return_value=self.EATER), \
             mock.patch.object(restaurants, "read_rss", side_effect=OSError("down")):
            d = restaurants.fetch()
        self.assertIn("https://la.eater.com/a", [s["link"] for s in d["stories"]])
        self.assertFalse(d["feeds"]["L.A. TACO"]["ok"])


class Suggestions(unittest.TestCase):
    def test_features_are_suggested_unless_the_place_is_on_any_list(self):
        rows = [{"title": t, "link": "https://lataco.com/" + str(i), "eastside": ["Echo Park"], "kind": "Feature", "published": "2026-12-01"}
                for i, t in enumerate(("Taco Zone Has a New Salsa", "A New Bar In Echo Park"))]
        with mock.patch.object(date_night, "watched_places", side_effect=lambda paused=False: [] if paused else PLACES), \
             mock.patch.object(date_night, "DATA_DIR") as d:
            d.__truediv__.return_value.read_text.return_value = json.dumps({"data": {"stories": rows}})
            self.assertEqual([s["title"] for s in date_night.leads([])], ["A New Bar In Echo Park"])


if __name__ == "__main__":
    unittest.main()
