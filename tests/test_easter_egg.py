"""The easter egg's link check (fetchers/easter_egg.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import easter_egg  # noqa: E402


class Check(unittest.TestCase):
    def test_youtube_links_pass(self):
        for link in ("https://www.youtube.com/watch?v=abc123XYZ_-", "https://youtu.be/abc123XYZ_-?t=42",
                     "https://youtube.com/", "https://m.youtube.com/watch?v=abc", "https://music.youtube.com/watch?v=abc"):
            self.assertEqual(easter_egg.check({"video": link}), link)

    def test_spaces_around_the_link_are_trimmed(self):
        self.assertEqual(easter_egg.check({"video": "  https://youtu.be/abc\n"}), "https://youtu.be/abc")

    def test_the_help_line_is_ignored(self):
        self.assertEqual(easter_egg.check({"_help": "…", "video": "https://youtu.be/abc"}), "https://youtu.be/abc")

    def test_other_sites_fail(self):
        for link in ("https://example.com/watch?v=abc", "https://youtube.com.example.com/watch", "https://notyoutube.com/",
                     "https://www.youtube.com:8443/watch", "https://user@www.youtube.com/watch",
                     "https://www.youtube.com@example.com/watch"):
            with self.assertRaises(SystemExit, msg=link):
                easter_egg.check({"video": link})

    def test_links_that_are_not_https_fail(self):
        for link in ("http://www.youtube.com/watch?v=abc", "javascript:alert(1)", "www.youtube.com/watch?v=abc",
                     "//www.youtube.com/watch?v=abc"):
            with self.assertRaises(SystemExit, msg=link):
                easter_egg.check({"video": link})

    def test_a_missing_or_broken_link_fails(self):
        for cfg in ({}, {"video": ""}, {"video": None}, {"video": 5}, {"video": "https://youtu.be/a b"}, [], "x"):
            with self.assertRaises(SystemExit, msg=repr(cfg)):
                easter_egg.check(cfg)


if __name__ == "__main__":
    unittest.main()
