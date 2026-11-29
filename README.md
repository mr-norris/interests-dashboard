# Interests Dashboard

A personal dashboard page: compact conditions tiles at the top, then sections for the things I follow. The full plan, decisions and build order are in [CLAUDE.md](CLAUDE.md).

## How it works

- **The page** (`index.html`, `assets/`) is plain HTML, CSS and JavaScript. It only reads the JSON files in `data/`. Opening it never calls an outside service.
- **Fetchers** (`fetchers/*.py`, Python standard library only) each get data from one source and write `data/<source>.json` with a `fetched_at` time. If a fetch fails, the previous data is kept and the error is recorded, and the page shows the last good data with its age.
- **GitHub Actions** runs the fetchers on a schedule, commits the updated data files, and publishes the site to GitHub Pages.
- **Settings** you're likely to change live in `config/`, not in code.

## What's built

| Piece | Fetcher | Config | Schedule |
|---|---|---|---|
| Los Angeles weather tile | `weather.py` (Open-Meteo, NWS alerts) | `config/weather.json` | Hourly |
| Sports (Jayhawks, Chiefs, Dodgers) | `sports.py` (ESPN) | `config/teams.json` | Hourly |
| Word of the day (English and Mexican Spanish) | `word_of_day.py` (Wiktionary; Spanish list in the repo) | `config/word-of-day.json`, `config/palabras-mx.json` | Daily |
| Album releases | `albums.py` (MusicBrainz; manual additions) | `config/album-artists.json`, `config/manual-releases.json` | Daily |
| Comedy (links to venue calendars) | `comedy.py` (no outside calls) | `config/comedy-venues.json` | Daily |
| New restaurants (Eastside highlighted) | `restaurants.py` (Eater LA feed) | `config/restaurants.json`, `config/eastside.json` | Daily |
| Date night (three Eastside picks a week) | `date_night.py` (no outside calls) | `config/date-night-candidates.json`, `config/eastside.json` | Daily run, picks on Mondays |
| Live music (venue links, hand-entered nights) | `live_music.py` (no outside calls) | `config/music-venues.json`, `config/music-shows.json`, `config/live-artists.json` | Daily |

## Running it locally

```bash
cd fetchers && for f in weather sports word_of_day comedy restaurants date_night live_music albums; do python3 $f.py; done && cd ..
```

```bash
python3 -m http.server 8765
```

Then open http://localhost:8765. Opening `index.html` directly from disk won't work, because browsers block reading the data files from a `file://` page.

## Workflows

- `hourly.yml`: runs at 17 minutes past each hour, or by hand from the Actions tab.
- `daily.yml`: runs at 08:23 UTC (just after midnight in Los Angeles), or by hand.
- `deploy.yml`: publishes the site. If a deploy fails on a temporary GitHub error, start a new run from the Actions tab (Run workflow) rather than re-running the failed one. It runs on pushes to `main`, by hand, and at the end of each fetch run.

GitHub turns off scheduled workflows in a public repo after 60 days with no activity. If the data stops updating, check the Actions tab and re-enable the workflow.

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Alerts from the National Weather Service. English word of the day from Wiktionary (CC BY-SA 4.0). Schedules from ESPN. Release data from MusicBrainz. Restaurant headlines from Eater LA.
