"""Checks for how far ahead the Movies, Comedy and Live Music jobs keep what they find, for the page's date menu:
the 'ahead_days' setting, and which Academy Museum screening pages a run asks for. No outside calls; the calendar
page below is hand-written in the site's layout with made-up programs.

Run from the repository root:  python3 -m unittest discover tests
"""

import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetchers"))

import jambase  # noqa: E402
import repertory as rep  # noqa: E402
from common import MAX_AHEAD_DAYS, ahead_days  # noqa: E402


class AheadDays(unittest.TestCase):
    def test_without_the_setting_the_job_keeps_its_week(self):
        self.assertEqual(ahead_days({"window_days": 7}, 7, "x.json"), 7)

    def test_a_month(self):
        self.assertEqual(ahead_days({"ahead_days": 30}, 7, "x.json"), 30)
        self.assertEqual(ahead_days({"ahead_days": 7}, 7, "x.json"), 7)
        self.assertEqual(ahead_days({"ahead_days": MAX_AHEAD_DAYS}, 7, "x.json"), MAX_AHEAD_DAYS)

    def test_a_bad_value_stops_the_job_and_names_the_file(self):
        for bad in (6, MAX_AHEAD_DAYS + 1, "30", 30.0, True, None):
            with self.assertRaises(SystemExit) as stop:
                ahead_days({"ahead_days": bad}, 7, "repertory.json")
            self.assertIn("config/repertory.json", str(stop.exception))

    def test_the_real_files(self):
        for name in ("repertory.json", "comedy-venues.json", "music-venues.json"):
            cfg = json.loads((ROOT / "config" / name).read_text())
            self.assertEqual(ahead_days(cfg, int(cfg["window_days"]), name), 30, name)


def program(slug, day, kind="Screenings", title="<i>A Film</i>"):
    return ('{"__typename":"ProgramEvent","sys":{"id":"x"},"slug":"%s","activeStartDate":"%sT00:00:00.000-08:00",'
            '"activeEndDate":"%sT00:00:00.000-08:00","programTypesCollection":{"items":[{"title":"%s"}]},'
            '"title":{"html":"%s"}}' % (slug, day, day, kind, title))


def calendar(*programs):
    blob = "[" + ",".join(programs) + "]"
    return "<html><script>self.__next_f.push([1,%s])</script></html>" % json.dumps(blob)


TODAY = date(2027, 1, 4)


class AcademyPrograms(unittest.TestCase):
    PAGE = calendar(program("this-week", "2027-01-06"), program("a-tour", "2027-01-07", kind="Tours"),
                    program("in-three-weeks", "2027-01-25"), program("too-far", "2027-02-20"), program("past", "2027-01-02"))

    def test_screenings_inside_the_days_kept(self):
        got = rep.academy_programs(self.PAGE, TODAY, date(2027, 2, 3))
        self.assertEqual({k: v[0].isoformat() for k, v in got.items()}, {"this-week": "2027-01-06", "in-three-weeks": "2027-01-25"})
        self.assertEqual(got["this-week"][1], "<i>A Film</i>")

    def test_a_page_with_no_programs_at_all_is_an_error(self):
        with self.assertRaises(ValueError):
            rep.academy_programs("<html><script>self.__next_f.push([1,\"nothing\"])</script></html>", TODAY, TODAY)
        # Programs on the page but none of them screenings in range: an empty calendar, not a broken page.
        self.assertEqual(rep.academy_programs(calendar(program("a-tour", "2027-01-07", kind="Tours")), TODAY, TODAY), {})


class AcademyPagesToRead(unittest.TestCase):
    PROGRAMS = {"mon": (date(2027, 1, 4), ""), "next-mon": (date(2027, 1, 11), ""), "day-8": (date(2027, 1, 12), ""),
                "week-3": (date(2027, 1, 20), ""), "week-4": (date(2027, 1, 28), "")}

    def test_a_first_run_reads_everything_soonest_first(self):
        self.assertEqual(rep.academy_to_read(self.PROGRAMS, {}, TODAY, 25), ["mon", "next-mon", "day-8", "week-3", "week-4"])

    def test_a_program_further_out_is_read_once(self):
        read = {"day-8": "2027-01-03", "week-3": "2027-01-03"}
        self.assertEqual(rep.academy_to_read(self.PROGRAMS, read, TODAY, 25), ["mon", "next-mon", "week-4"])

    def test_the_coming_week_is_read_every_night(self):
        read = {slug: "2027-01-03" for slug in self.PROGRAMS}
        self.assertEqual(rep.academy_to_read(self.PROGRAMS, read, TODAY, 25), ["mon", "next-mon"])
        # A day later the program on day 8 has come inside the week, so it is read again.
        self.assertEqual(rep.academy_to_read({k: v for k, v in self.PROGRAMS.items() if k != "mon"}, read, date(2027, 1, 5), 25),
                         ["next-mon", "day-8"])

    def test_no_more_than_the_limit_and_the_week_comes_first(self):
        self.assertEqual(rep.academy_to_read(self.PROGRAMS, {}, TODAY, 3), ["mon", "next-mon", "day-8"])
        self.assertEqual(rep.academy_to_read(self.PROGRAMS, {}, TODAY, 1), ["mon"])


class AcademyProgramPage(unittest.TestCase):
    def test_a_screening_from_the_pages_data(self):
        ld = {"@context": "https://schema.org", "@type": "ScreeningEvent", "name": "A Film in 35mm",
              "startDate": "2027-01-25T19:30:00-08:00", "location": {"name": "David Geffen Theater"},
              "offers": {"availability": "https://schema.org/SoldOut"}}
        rows = rep.academy_page_rows("<html>" + json.dumps(ld, separators=(",", ":")) + "</html>", "https://example.org/p", "<i>A Film</i>")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["title"], row["venue"], row["start"], row["link"], row["sold_out"]),
                         ("A Film in 35mm", "Academy Museum · David Geffen", "2027-01-25T19:30:00-08:00", "https://example.org/p", True))

    def test_a_page_without_the_data_has_no_screenings(self):
        self.assertEqual(rep.academy_page_rows("<html>nothing here</html>", "https://example.org/p", ""), [])


class AcademyReadOnce(unittest.TestCase):
    """Two nights of the reader against made-up pages: a program three weeks out is asked for once, and its
    screening is carried from the first night's data on the second."""

    def setUp(self):
        import tempfile
        self.dir = tempfile.TemporaryDirectory()
        self.asked = []
        self.saved = (rep.get, rep.DATA_DIR, rep.academy_read)
        rep.DATA_DIR = Path(self.dir.name)
        rep.academy_read = {}

        def page(slug, start):
            ld = {"@context": "https://schema.org", "@type": "ScreeningEvent", "name": slug, "startDate": start,
                  "location": {"name": "Ted Mann Theater"}}
            return "<html>" + json.dumps(ld, separators=(",", ":")) + "</html>"
        pages = {"https://www.academymuseum.org/calendar": calendar(program("soon", "2027-01-06"), program("later", "2027-01-25")),
                 "https://www.academymuseum.org/programs/detail/soon": page("soon", "2027-01-06T19:30:00-08:00"),
                 "https://www.academymuseum.org/programs/detail/later": page("later", "2027-01-25T19:30:00-08:00")}

        def fake_get(url):
            self.asked.append(url.rsplit("/", 1)[-1])
            return pages[url]
        rep.get = fake_get

    def tearDown(self):
        rep.get, rep.DATA_DIR, rep.academy_read = self.saved
        self.dir.cleanup()

    def night(self):
        self.asked.clear()
        rows = rep.academy_museum({"link": "https://example.org"}, TODAY, date(2027, 2, 3))
        # What fetch() would write: each row with its cinema, and the pages read.
        kept = [{**{k: v for k, v in r.items() if k not in ("_kept", "text")}, "cinema": "Academy Museum"} for r in rows]
        (rep.DATA_DIR / "repertory.json").write_text(json.dumps({"data": {"screenings": kept, "academy_pages": rep.academy_read}}))
        return rows

    def test_two_nights(self):
        first = self.night()
        self.assertEqual(self.asked, ["calendar", "soon", "later"])
        self.assertEqual(sorted(r["title"] for r in first), ["later", "soon"])
        second = self.night()
        self.assertEqual(self.asked, ["calendar", "soon"])
        self.assertEqual(sorted(r["title"] for r in second), ["later", "soon"])
        carried = next(r for r in second if r["title"] == "later")
        self.assertTrue(carried["_kept"])
        self.assertEqual(carried["start"], "2027-01-25T19:30:00-08:00")
        self.assertEqual(rep.academy_read, {"soon": TODAY.isoformat(), "later": TODAY.isoformat()})


class JamBaseSweep(unittest.TestCase):
    def test_what_the_weekly_sweep_keeps(self):
        last = "2027-02-03"
        self.assertTrue(jambase.sweep_keeps("2027-01-20T20:00:00-08:00", [], last))   # any concert inside the days kept
        self.assertTrue(jambase.sweep_keeps("2027-02-03T20:00:00-08:00", [], last))
        self.assertFalse(jambase.sweep_keeps("2027-02-04T20:00:00-08:00", [], last))  # further out: tracked artists only
        self.assertTrue(jambase.sweep_keeps("2027-05-01T20:00:00-07:00", ["Ween"], last))
        self.assertFalse(jambase.sweep_keeps(None, [], last))


if __name__ == "__main__":
    unittest.main()
