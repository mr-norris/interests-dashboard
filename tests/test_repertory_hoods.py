"""The neighborhood each cinema and screening gets for the page's filter (add_hoods in fetchers/repertory.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import repertory  # noqa: E402

HOODS = {"eaglerock": "Eagle Rock", "losfeliz": "Los Feliz"}
CFG = {"cinemas": [
    {"name": "Vidiots", "neighborhood": "Eagle Rock"},
    {"name": "New Beverly Cinema", "neighborhood": "Fairfax"},
    {"name": "American Cinematheque",
     "theater_neighborhoods": {"Aero Theatre": "Santa Monica", "Egyptian Theatre": "Hollywood", "Los Feliz 3": "Los Feliz"}},
]}


def data(*screenings):
    return {"cinemas": {c["name"]: {"ok": True} for c in CFG["cinemas"]},
            "screenings": [{"title": "A film", "cinema": c, "venue": v} for c, v in screenings]}


class Hoods(unittest.TestCase):
    def test_a_cinema_gets_its_neighborhood_or_none(self):
        got = repertory.add_hoods(data(), CFG, HOODS)["cinemas"]
        self.assertEqual({n: c["hood"] for n, c in got.items()},
                         {"Vidiots": "Eagle Rock", "New Beverly Cinema": None, "American Cinematheque": None})

    def test_a_screening_takes_its_cinemas_neighborhood(self):
        got = repertory.add_hoods(data(("Vidiots", "Vidiots"), ("New Beverly Cinema", "New Beverly")), CFG, HOODS)
        self.assertEqual([s["hood"] for s in got["screenings"]], ["Eagle Rock", None])

    def test_a_screening_at_a_theater_takes_the_theaters_neighborhood(self):
        got = repertory.add_hoods(data(("American Cinematheque", "Los Feliz 3 (Cinematheque)"),
                                       ("American Cinematheque", "Aero Theatre (Cinematheque)"),
                                       ("American Cinematheque", "Egyptian Theatre (Cinematheque)")), CFG, HOODS)
        self.assertEqual([s["hood"] for s in got["screenings"]], ["Los Feliz", None, None])

    def test_a_cinema_missing_from_the_config_has_none(self):
        got = repertory.add_hoods({"cinemas": {"Gone": {}}, "screenings": [{"cinema": "Gone", "venue": "Gone"}]}, CFG, HOODS)
        self.assertEqual((got["cinemas"]["Gone"]["hood"], got["screenings"][0]["hood"]), (None, None))


if __name__ == "__main__":
    unittest.main()
