The dashboard's daily health check found problems that have lasted two or more daily runs:

- **The High Low's calendar**: couldn't be read: ValueError: not the events feed: HTTP 202, text/html, 273 bytes, starts '<html><head><link rel="icon" href="data:;"><meta http-equiv='; showing the last good shows (since 2026-12-02, 2 runs)

Each source keeps showing its last good data meanwhile. This issue updates itself daily and closes on its own when everything recovers. See `data/health.json` for every check.

cc @mr-norris
