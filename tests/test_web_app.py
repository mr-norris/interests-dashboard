"""Checks that the home screen app's pieces agree: the manifest, its icons, and the tags in index.html (issue #52).

Run from the repository root:  python3 -m unittest discover tests
"""

import json
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "assets" / "manifest.webmanifest"


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG"
    return struct.unpack(">II", data[16:24])


class WebApp(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(MANIFEST.read_text())
        self.html = (ROOT / "index.html").read_text()

    def test_the_page_links_the_manifest_and_the_iphone_icon(self):
        self.assertIn('<link rel="manifest" href="assets/manifest.webmanifest">', self.html)
        icon = re.search(r'<link rel="apple-touch-icon" href="([^"]+)">', self.html)
        self.assertTrue(icon)
        self.assertEqual(png_size(ROOT / icon.group(1)), (180, 180))

    def test_it_opens_full_screen_at_the_page_itself(self):
        self.assertEqual(self.manifest["display"], "standalone")
        # The manifest sits in assets/, so "../" is the page's own folder wherever the site is hosted.
        self.assertEqual((self.manifest["start_url"], self.manifest["scope"]), ("../", "../"))

    def test_the_name_fits_under_an_icon(self):
        self.assertLessEqual(len(self.manifest["short_name"]), 12)

    def test_every_icon_exists_at_the_size_it_claims(self):
        sizes, purposes = set(), set()
        for icon in self.manifest["icons"]:
            w, h = png_size(MANIFEST.parent / icon["src"])
            self.assertEqual(icon["sizes"], f"{w}x{h}", icon["src"])
            sizes.add(w)
            purposes.add(icon["purpose"])
        self.assertTrue({192, 512} <= sizes)  # what Chrome needs before it offers to install
        self.assertEqual(purposes, {"any", "maskable"})

    def test_nothing_points_at_another_site(self):
        text = MANIFEST.read_text()
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)


if __name__ == "__main__":
    unittest.main()
