The dashboard's daily health check found problems that have lasted two or more daily runs:

- **American Cinematheque's calendar**: couldn't be read: RuntimeError: GET https://www.americancinematheque.com/wp-json/wp/v2/algolia_get_events failed: HTTP Error 500: Internal Server Error; showing the last good shows (since 2027-01-01, 2 runs)

Each source keeps showing its last good data meanwhile. This issue updates itself daily and closes on its own when everything recovers. See `data/health.json` for every check.

cc @mr-norris
