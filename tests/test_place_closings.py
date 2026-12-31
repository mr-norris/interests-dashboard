"""Closing stories that name a listed place (fetchers/restaurants.py), and the issues opened for them
(fetchers/place_flags.py)."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import place_flags  # noqa: E402
import restaurants  # noqa: E402

CATS = {"LA Restaurant Closings"}
PLACES = [
    {"name": "Bavel", "list": "Restaurants", "neighborhood": "Downtown LA"},
    {"name": "Justine's Wine Bar", "list": "Restaurants", "neighborhood": "Frogtown"},
    {"name": "Justine's Wine Bar", "list": "Drinks", "neighborhood": "Frogtown"},
    {"name": "The Hummingbird", "list": "Restaurants", "neighborhood": "Echo Park"},
    {"name": "Homage Brewing", "list": "Drinks", "neighborhood": "Downtown LA"},
    {"name": "Ine", "list": "Restaurants", "neighborhood": "Silver Lake"},
    {"name": "Pizzanista!", "list": "Quick Bites", "neighborhood": "Downtown LA"},
]


def named(text, hoods=()):
    return [p["name"] for p in restaurants.closing_matches(text, list(hoods), PLACES)]


class IsClosing(unittest.TestCase):
    def test_a_closing_category_counts(self):
        self.assertTrue(restaurants.is_closing("A Beloved Spot Bows Out", ["LA Restaurant News", "LA Restaurant Closings"], CATS))

    def test_closing_words_in_the_headline_count(self):
        for title in ("Bavel Is Closing After Eight Years", "Arts District Favorite Closes This Month",
                      "Silver Lake Bar Shutters", "The Last Day for a Chinatown Classic", "Echo Park Cafe Will Close in January"):
            self.assertTrue(restaurants.is_closing(title, [], CATS), title)

    def test_other_headlines_do_not(self):
        for title in ("Restaurants Open for Christmas in Los Angeles", "A New Bar Opens Close to Dodger Stadium",
                      "Where to Find the Best Tamales in Los Angeles", "Disclosure: the Closet Bar Opens"):
            self.assertFalse(restaurants.is_closing(title, ["Dining Out in LA"], CATS), title)


class NameKeys(unittest.TestCase):
    def test_a_leading_the_is_dropped(self):
        self.assertEqual(restaurants.name_keys("The Hummingbird"), ["hummingbird"])

    def test_a_generic_last_word_is_optional_when_two_words_are_left(self):
        self.assertEqual(restaurants.name_keys("Justine's Wine Bar"), ["justine s wine bar", "justine s"])

    def test_a_generic_last_word_stays_when_one_word_would_be_left(self):
        self.assertEqual(restaurants.name_keys("Homage Brewing"), ["homage brewing"])

    def test_a_neighborhood_is_never_the_short_form(self):
        self.assertEqual(restaurants.name_keys("Highland Park Brewery"), ["highland park brewery"])
        self.assertEqual(restaurants.name_keys("Eagle Rock Brewery"), ["eagle rock brewery"])

    def test_a_leading_bar_stays(self):
        self.assertEqual(restaurants.name_keys("Bar Flores"), ["bar flores"])


class ClosingMatches(unittest.TestCase):
    def test_a_name_in_the_headline_is_found(self):
        self.assertEqual(named("Bavel Is Closing After Eight Years in the Arts District"), ["Bavel"])

    def test_a_name_only_in_the_web_address_is_found(self):
        self.assertEqual(named("An Echo Park Favorite Says Goodbye the hummingbird closing echo park"), ["The Hummingbird"])

    def test_a_place_on_two_lists_is_given_once_with_both(self):
        hits = restaurants.closing_matches("Justine’s Is Closing in Frogtown", ["Frogtown"], PLACES)
        self.assertEqual([(h["name"], h["lists"]) for h in hits], [("Justine's Wine Bar", ["Restaurants", "Drinks"])])

    def test_names_match_whole_words_only(self):
        self.assertEqual(named("Bavella Pizza Closes in Venice"), [])
        self.assertEqual(named("An Homage to a Closed Diner"), [])

    def test_a_very_short_name_needs_its_neighborhood(self):
        self.assertEqual(named("Ine Closes Its Doors"), [])
        self.assertEqual(named("Ine Closes Its Doors in Silver Lake", ["Silver Lake"]), ["Ine"])

    def test_punctuation_in_a_name_is_ignored(self):
        self.assertEqual(named("Pizzanista Closing Downtown"), ["Pizzanista!"])

    def test_a_story_naming_no_listed_place_finds_nothing(self):
        self.assertEqual(named("A Santa Monica Steakhouse Is Closing After 40 Years"), [])


class Issues(unittest.TestCase):
    CLOSING = {"title": "Bavel Is [Closing] @everyone\nAfter Eight Years", "link": "https://la.eater.com/x/bavel-closing",
               "published": "2026-12-11T18:00:00+00:00", "source": "Eater LA",
               "places": [{"name": "Bavel", "lists": ["Restaurants"], "neighborhood": "Downtown LA"}]}

    def test_the_issue_names_the_place_the_file_and_the_story(self):
        issue = place_flags.issue_for(self.CLOSING, mention="@someone")
        self.assertEqual(issue["title"], "Re-check: Bavel (Eater LA closing story)")
        for part in ("**Bavel**, Downtown LA", "config/date-night-candidates.json", "https://la.eater.com/x/bavel-closing",
                     "2026-12-11", '"paused": true', "cc @someone"):
            self.assertIn(part, issue["body"])

    def test_a_headline_cannot_break_the_link_or_mention_anyone(self):
        body = place_flags.issue_for(self.CLOSING)["body"]
        self.assertIn("[Bavel Is (Closing) ＠everyone After Eight Years](https://la.eater.com/x/bavel-closing)", body)
        self.assertNotIn("cc ", body)

    def test_a_story_already_reported_is_recognised_open_or_closed(self):
        issue = place_flags.issue_for(self.CLOSING)
        self.assertEqual(place_flags.reported([issue["body"], "an unrelated issue", ""]), {issue["key"]})

    LEAD = {"title": "A [New] Bar\nIn Echo Park @all", "link": "https://lataco.com/new-bar", "published": "2026-12-20T18:00:00+00:00",
            "eastside": ["Echo Park"], "source": "L.A. TACO"}

    def test_a_new_place_gets_its_own_issue(self):
        issue = place_flags.lead_issue(self.LEAD, mention="@someone")
        self.assertEqual(issue["title"], "New place? A (New) Bar In Echo Park ＠all (Echo Park; L.A. TACO)")
        for part in ("L.A. TACO covered a place in Echo Park", "(https://lataco.com/new-bar) (2026-12-20)", "cc @someone"):
            self.assertIn(part, issue["body"])
        self.assertEqual(place_flags.reported([issue["body"]]), {"https://lataco.com/new-bar"})

    def test_reported_leads_are_skipped_and_a_run_opens_only_so_many(self):
        wanted = [place_flags.lead_issue({**self.LEAD, "link": f"https://lataco.com/{i}"}) for i in range(5)]
        calls = []

        def gh(*args, stdin=None):
            calls.append((args[:2], stdin))
            return json.dumps([{"body": wanted[0]["body"]}]) if args[:2] == ("issue", "list") else "url"
        with mock.patch.object(place_flags, "gh", gh):
            place_flags.open_issues("new-place", "0E8A16", "x", wanted, 2)
        self.assertEqual([s for a, s in calls if a == ("issue", "create")], [wanted[1]["body"], wanted[2]["body"]])

    def test_only_stories_that_name_a_place_get_an_issue(self):
        data = {"closings": [self.CLOSING, {**self.CLOSING, "link": "https://la.eater.com/y", "places": []}]}
        self.assertEqual([f["key"] for f in place_flags.flags(data)], ["https://la.eater.com/x/bavel-closing"])
        self.assertEqual(place_flags.flags({}), [])


if __name__ == "__main__":
    unittest.main()
