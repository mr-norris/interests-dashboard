"""Draws the home screen icons for the installable web app (issue #52) into assets/icons/.

The icon is four rounded tiles in a square, like the page's sections, on the page's blue (the owner's choice,
December 23, 2026). Standard library only, like the fetchers: the shapes are drawn pixel by pixel and written as
PNG by hand, so nothing needs installing. Run it again after changing a color or a size:

    python3 tools/make_icons.py

Files written (all listed in assets/manifest.webmanifest or index.html):
  icon-192.png, icon-512.png     rounded corners on a clear background, for Android and desktop installs
  icon-maskable-512.png          full square with the tiles inside the middle, for Android's shaped icons
  apple-touch-icon.png (180)     full square with no clear pixels; an iPhone rounds the corners itself
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "icons"

BLUE = (0x2F, 0x5D, 0x8A)    # --accent in assets/style.css (light)
PALE = (0xF5, 0xF6, 0xF8)    # --bg (light)
SKY = (0x8D, 0xB8, 0xE6)     # --accent (dark)


def coverage(x: float, y: float, cx: float, cy: float, half: float, radius: float) -> float:
    """How much of the pixel centred on (x, y) a rounded square covers: 0 to 1, soft at the edge."""
    qx, qy = abs(x - cx) - (half - radius), abs(y - cy) - (half - radius)
    outside = (max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2) ** 0.5
    distance = outside + min(max(qx, qy), 0.0) - radius
    return min(1.0, max(0.0, 0.5 - distance))


def draw(size: int, grid: float, corner: float) -> bytes:
    """A size x size icon. `grid` is the tiles' square as a share of the width; `corner` is the background's
    corner radius as a share of the width (0 for a full square)."""
    side = size * grid                 # the square the four tiles sit in
    gap = side * 0.12
    tile = (side - gap) / 2
    offset = (tile + gap) / 2
    mid = size / 2
    tiles = [(mid - offset, mid - offset, PALE), (mid + offset, mid - offset, SKY),
             (mid - offset, mid + offset, PALE), (mid + offset, mid + offset, PALE)]
    rows = []
    for py in range(size):
        row = bytearray([0])           # PNG filter type for the row: none
        for px in range(size):
            x, y = px + 0.5, py + 0.5
            alpha = coverage(x, y, mid, mid, mid, size * corner) if corner else 1.0
            r, g, b = BLUE
            for cx, cy, color in tiles:
                c = coverage(x, y, cx, cy, tile / 2, tile * 0.24)
                if c:
                    r, g, b = (round(old + (new - old) * c) for old, new in zip((r, g, b), color))
            row += bytes((r, g, b, round(alpha * 255)))
        rows.append(bytes(row))
    return png(size, b"".join(rows))


def png(size: int, raw: bytes) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # 8 bits a channel, red green blue alpha
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


ICONS = {
    "icon-192.png": (192, 0.56, 0.22),
    "icon-512.png": (512, 0.56, 0.22),
    # Android may crop a maskable icon to a circle 80% of its width: the tiles stay well inside that.
    "icon-maskable-512.png": (512, 0.46, 0),
    "apple-touch-icon.png": (180, 0.56, 0),
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (size, grid, corner) in ICONS.items():
        (OUT / name).write_bytes(draw(size, grid, corner))
        print(f"wrote assets/icons/{name} ({size} px)")
