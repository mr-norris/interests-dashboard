"""Checks for fetchers/pr_summary.py: the summary posted on a pull request that changes config/.

Run from the repository root:  python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

from pr_summary import MARKER, diff_file, diff_items, gallery_flags, ident, md, private_flags, render  # noqa: E402

SHOW = {"title": "Jazz night", "venue": "Nico's", "weekly": "Thursday", "time": "20:00"}
ONE_OFF = {"title": "Four Tet (DJ set)", "venue": "Footsie's", "date": "2027-01-16", "time": "22:00"}
OPENING = {"title": "Opening: Example", "gallery": "Example Gallery", "date": "2027-01-09", "ends": "2027-02-20"}


class Ident(unittest.TestCase):
    def test_names_and_titles(self):
        self.assertEqual(ident({"name": "Lodge Room", "address": "104 N Ave 56"}), "Lodge Room")
        self.assertEqual(ident(SHOW), "Jazz night · Nico's · every Thursday")
        self.assertEqual(ident(ONE_OFF), "Four Tet (DJ set) · Footsie's · 2027-01-16")
        self.assertEqual(ident(OPENING), "Opening: Example · Example Gallery · 2027-01-09")
        self.assertEqual(ident("Pasadena"), "Pasadena")

    def test_an_edit_to_details_keeps_the_same_name(self):
        self.assertEqual(ident(SHOW), ident({**SHOW, "time": "21:00", "cover": "Free"}))


class Diff(unittest.TestCase):
    def test_added_removed_changed(self):
        d = diff_items([SHOW, ONE_OFF], [{**SHOW, "time": "21:00"}, OPENING])
        self.assertEqual([k for k, _ in d["added"]], [ident(OPENING)])
        self.assertEqual([k for k, _ in d["removed"]], [ident(ONE_OFF)])
        self.assertEqual([(k, f) for k, f, _, _ in d["changed"]], [(ident(SHOW), ["time"])])

    def test_reordering_is_not_a_change(self):
        d = diff_items([SHOW, ONE_OFF], [ONE_OFF, SHOW])
        self.assertEqual((d["added"], d["removed"], d["changed"]), ([], [], []))

    def test_the_same_entry_twice_is_kept_twice(self):
        d = diff_items([SHOW], [SHOW, dict(SHOW)])
        self.assertEqual(len(d["added"]), 1)

    def test_a_replaced_list_shows_as_removals(self):
        # What happened on December 1, 2026: a batch replaced the whole events list.
        old = [{**OPENING, "title": f"Show {i}"} for i in range(45)]
        d = diff_file({"events": old}, {"events": [OPENING]})
        self.assertEqual(len(d["lists"]["events"]["removed"]), 45)
        self.assertEqual(len(d["lists"]["events"]["added"]), 1)

    def test_other_keys_are_settings(self):
        d = diff_file({"window_days": 14, "shows": [SHOW]}, {"window_days": 7, "shows": [SHOW]})
        self.assertEqual((d["lists"], d["settings"]), ({}, ["window_days"]))

    def test_a_new_file(self):
        d = diff_file(None, {"shows": [SHOW]})
        self.assertEqual(len(d["lists"]["shows"]["added"]), 1)


class Flags(unittest.TestCase):
    def test_email(self):
        flags = private_flags("a new entry", {"note": "Ask someone@example.com for the list."})
        self.assertEqual(len(flags), 1)
        self.assertIn("email address", flags[0])
        self.assertNotIn("someone@example.com", flags[0])  # the summary is public: point, don't quote

    def test_how_it_was_found(self):
        self.assertTrue(private_flags("x", {"note": "Found because the owner follows this bar."}))
        self.assertTrue(private_flags("the pull request's title", "Shows from accounts he liked"))

    def test_ordinary_notes_pass(self):
        self.assertEqual(private_flags("x", {"note": "Announced on the venue's Instagram, 2026-12-01.",
                                             "link": "https://www.instagram.com/examplebar"}), [])
        self.assertEqual(private_flags("x", {**ONE_OFF, "performers": ["Four Tet"]}), [])


class GalleryFlags(unittest.TestCase):
    PATH = "config/galleries.json"
    PLACED = {"name": "Example Gallery", "neighborhood": "Highland Park", "address": "123 Example St"}

    def flags(self, before, after, path=PATH):
        return gallery_flags(path, diff_file(before, after), after)

    def test_a_new_gallery_needs_an_address_and_a_neighborhood(self):
        flags = self.flags({"galleries": []}, {"galleries": [{"name": "Bare Gallery", "instagram": "bare"}]})
        self.assertEqual(len(flags), 1)
        self.assertIn("no address or neighborhood", flags[0])
        flags = self.flags({"galleries": []}, {"galleries": [{"name": "Half Gallery", "neighborhood": "Echo Park"}]})
        self.assertIn("has no address.", flags[0])

    def test_a_complete_gallery_and_its_event_pass(self):
        after = {"galleries": [self.PLACED], "events": [OPENING]}
        self.assertEqual(self.flags({"galleries": [], "events": []}, after), [])

    def test_a_new_event_needs_a_neighborhood_from_somewhere(self):
        bare = {"name": "Example Gallery"}
        before = {"galleries": [bare], "events": []}
        flags = self.flags(before, {"galleries": [bare], "events": [OPENING]})
        self.assertEqual(len(flags), 1)
        self.assertIn("no neighborhood", flags[0])
        # Its own neighborhood is enough: a gallery with two spaces, or no fixed address.
        self.assertEqual(self.flags(before, {"galleries": [bare], "events": [{**OPENING, "neighborhood": "Hollywood"}]}), [])
        # So is a venue that isn't in the galleries list at all, when the event names one.
        elsewhere = {**OPENING, "gallery": "Some Warehouse", "neighborhood": "Frogtown"}
        self.assertEqual(self.flags(before, {"galleries": [bare], "events": [elsewhere]}), [])

    def test_existing_entries_and_other_files_are_left_alone(self):
        bare = {"name": "Old Gallery"}
        old_event = {**OPENING, "gallery": "Old Gallery"}
        state = {"galleries": [bare], "events": [old_event]}
        self.assertEqual(self.flags(state, {**state, "events": [{**old_event, "time": "18:00"}]}), [])
        self.assertEqual(self.flags({"shows": []}, {"shows": [SHOW]}, path="config/music-shows.json"), [])


class Render(unittest.TestCase):
    def text(self, **kw):
        base = dict(files={}, checks=[], other_files=[], unparsed=[], flags=[])
        return render(**{**base, **kw})

    def test_starts_with_the_marker_the_workflow_looks_for(self):
        self.assertTrue(self.text().startswith(MARKER))

    def test_counts_and_removals(self):
        d = diff_file({"shows": [SHOW, ONE_OFF]}, {"shows": [SHOW, OPENING]})
        text = self.text(files={"config/music-shows.json": d}, checks=[("Live music", True, "")])
        self.assertIn("1 added, 1 removed, 0 changed", text)
        self.assertIn("**Removed:** Four Tet", text)
        self.assertIn("1 entry was removed", text)
        self.assertIn("Live music: passes its check", text)

    def test_a_failed_check_and_bad_json(self):
        text = self.text(checks=[("Art", False, "config/galleries.json: Example needs a date")],
                         unparsed=["config/music-shows.json"])
        self.assertIn("**Failed:** Art: config/galleries.json: Example needs a date", text)
        self.assertIn("isn't valid JSON", text)

    def test_files_outside_config_are_called_out(self):
        self.assertIn("`fetchers/common.py`", self.text(other_files=["fetchers/common.py"]))

    def test_long_lists_are_cut(self):
        d = diff_file({"events": []}, {"events": [{**OPENING, "title": f"Show {i}"} for i in range(40)]})
        self.assertIn("and 15 more", self.text(files={"config/galleries.json": d}))

    def test_text_from_the_pull_request_cannot_mention_or_link(self):
        self.assertEqual(md("@someone [x](https://example.com) <b>"),
                         "&#64;someone \\[x\\]\\(https://example.com\\) &lt;b&gt;")


if __name__ == "__main__":
    unittest.main()
