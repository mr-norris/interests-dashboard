# Interests Dashboard

A single-page dashboard of things I follow. Each section is a heading with a few lines underneath.

## Sections

- **Kansas Jayhawks Men's Basketball**, **Kansas City Chiefs**, **Los Angeles Dodgers**: overall record, next 3 games (day, date, time in Pacific), and an expander with the full schedule. Data comes live from ESPN's public site API each time the page loads or **Refresh** is clicked.

## Running it

Open `index.html` in a browser. Or serve the folder locally:

```bash
python3 -m http.server 8765
```

then visit http://localhost:8765.

## Adding a team

Add an entry to the `TEAMS` array near the top of the script in `index.html`. `path` is the ESPN sport/league (e.g. `basketball/nba`) and `id` is ESPN's team id or abbreviation.
