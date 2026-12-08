"""The rule that names a venue's Eastside neighborhood for the page's filter (fetchers/common.py)."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import common  # noqa: E402

EASTSIDE = {"neighborhoods": [
    {"name": "Downtown LA", "names": ["Downtown LA", "DTLA", "Fashion District", "Chinatown"]},
    {"name": "Frogtown", "names": ["Frogtown", "Elysian Valley"]},
    {"name": "Silver Lake", "names": ["Silver Lake", "Silverlake"]},
]}


class EastsideHood(unittest.TestCase):
    def setUp(self):
        with mock.patch.object(common, "load_config", return_value=EASTSIDE):
            self.names = common.eastside_names()

    def hood(self, raw):
        return common.eastside_hood(raw, self.names)

    def test_a_neighborhood_by_its_own_name(self):
        self.assertEqual(self.hood("Silver Lake"), "Silver Lake")

    def test_spelling_and_case_variants(self):
        self.assertEqual(self.hood("silverlake"), "Silver Lake")
        self.assertEqual(self.hood("DTLA"), "Downtown LA")

    def test_a_sub_area_counts_as_its_neighborhood(self):
        self.assertEqual(self.hood("Chinatown"), "Downtown LA")
        self.assertEqual(self.hood("Elysian Valley"), "Frogtown")

    def test_a_name_with_brackets(self):
        self.assertEqual(self.hood("Downtown LA (Fashion District)"), "Downtown LA")
        self.assertEqual(self.hood("Elysian Valley (Frogtown)"), "Frogtown")

    def test_elsewhere_is_none(self):
        for raw in ("Hollywood", "West Hollywood", "Pasadena", "South Pasadena", "Secret locations", "", None, 7):
            self.assertIsNone(self.hood(raw))

    def test_a_longer_name_that_only_contains_one_is_not_a_match(self):
        self.assertIsNone(self.hood("East Silver Lake Heights"))


class FilterButtons(unittest.TestCase):
    def buttons(self, hoods):
        with mock.patch.object(common, "load_config", return_value={"neighborhoods": hoods}):
            return common.eastside_buttons()

    def test_one_button_per_neighborhood_by_default(self):
        got = self.buttons([{"name": "Silver Lake", "names": []}, {"name": "Echo Park", "names": []}])
        self.assertEqual(got, [{"label": "Silver Lake", "hoods": ["Silver Lake"]}, {"label": "Echo Park", "hoods": ["Echo Park"]}])

    def test_a_shared_label_makes_one_button(self):
        got = self.buttons([
            {"name": "Glassell Park", "filter_button": "Cypress & Glassell Park", "names": []},
            {"name": "Silver Lake", "names": []},
            {"name": "Cypress Park", "filter_button": "Cypress & Glassell Park", "names": []},
        ])
        self.assertEqual(got, [{"label": "Cypress & Glassell Park", "hoods": ["Glassell Park", "Cypress Park"]},
                               {"label": "Silver Lake", "hoods": ["Silver Lake"]}])

    def test_an_empty_label_fails(self):
        with self.assertRaises(SystemExit):
            self.buttons([{"name": "Silver Lake", "filter_button": " ", "names": []}])


if __name__ == "__main__":
    unittest.main()
