The dashboard's daily health check found problems that have lasted two or more daily runs:

- **19hz.info listing**: last update failed: ValueError: only 0 events found on the page; its layout may have changed (since 2026-12-16, 2 runs)
- **The Comedy Store's calendar**: couldn't be read: ValueError: no shows found on the page; its layout may have changed; showing the last good shows (since 2026-12-16, 2 runs)
- **The Upstairs Comedy Club's calendar**: couldn't be read: ValueError: no shows found on the page; its layout may have changed; showing the last good shows (since 2026-12-16, 2 runs)
- **Permanent Records Roadhouse's calendar**: couldn't be read: ValueError: no shows found on the page; its layout may have changed; showing the last good shows (since 2026-12-16, 2 runs)
- **The High Low's calendar**: couldn't be read: ValueError: not the events feed: HTTP 202, text/html, 271 bytes, starts '<html><head><link rel="icon" href="data:;"><meta http-equiv='; showing the last good shows (since 2026-12-16, 2 runs)

Each source keeps showing its last good data meanwhile. This issue updates itself daily and closes on its own when everything recovers. See `data/health.json` for every check.

cc @mr-norris
