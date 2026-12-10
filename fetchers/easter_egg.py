"""Easter egg: the video the page opens when the Konami code is entered.

No outside service is called, and nothing is read from YouTube. The owner's link is in config/easter-egg.json;
this job checks it and writes data/easter_egg.json for the page, which opens the link in a new window only when
the code is entered (assets/app.js). The page shows nothing about it.

Run when a config file changes (config.yml). It is not part of the daily run and the health check doesn't watch
it: the data changes only when the link does.
"""

from __future__ import annotations

import sys
from urllib.parse import urlsplit

from common import load_config, run

HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}


def check(cfg) -> str:
    """The link, or a clear message when the file is wrong."""
    if not isinstance(cfg, dict):
        raise SystemExit("config/easter-egg.json must be an object with a 'video' link")
    video = cfg.get("video")
    if not isinstance(video, str) or not video.strip():
        raise SystemExit("config/easter-egg.json: 'video' must be a link to a YouTube video")
    video = video.strip()
    if any(c.isspace() for c in video):
        raise SystemExit("config/easter-egg.json: 'video' has a space in it")
    try:
        parts = urlsplit(video)
        host, port = (parts.hostname or "").lower(), parts.port
    except ValueError:
        raise SystemExit("config/easter-egg.json: 'video' is not a link")
    if parts.scheme != "https":
        raise SystemExit("config/easter-egg.json: 'video' must start with https://")
    if host not in HOSTS or port is not None or parts.username or parts.password:
        raise SystemExit("config/easter-egg.json: 'video' must be a YouTube link (youtube.com or youtu.be)")
    return video


def fetch() -> dict:
    return {"video": check(load_config("easter-egg.json"))}


if __name__ == "__main__":
    sys.exit(run("easter_egg", fetch))
