# Interests Dashboard

A personal dashboard page: compact conditions tiles at the top, then sections for the things I follow. The full plan, decisions and build order are in [CLAUDE.md](CLAUDE.md).

## How it works

- **The page** (`index.html`, `assets/`) is plain HTML, CSS and JavaScript. It reads the JSON files in `data/`. The one outside service it calls is TradingView, for the S&P 500 tile, loaded after everything else.
- **Fetchers** (`fetchers/*.py`, Python standard library only) each get data from one source and write `data/<source>.json` with a `fetched_at` time. If a fetch fails, the previous data is kept and the error is recorded, and the page shows the last good data with its age.
- **GitHub Actions** runs the fetchers on a schedule, commits the updated data files, and publishes the site to GitHub Pages.
- **Settings** you're likely to change live in `config/`, not in code.

## What's built

| Piece | Fetcher | Config | Schedule |
|---|---|---|---|
| Los Angeles weather tile | `weather.py` (Open-Meteo, NWS alerts) | `config/weather.json` | Hourly |
| Sports (Jayhawks, Chiefs, Dodgers) | `sports.py` (ESPN) | `config/teams.json` | Hourly |
| Marine zone forecast and alerts (shared) | `marine_zone.py` (NWS, zone PZZ655) | `config/marine.json` | Hourly |
| San Pedro sailing tile | `sailing.py` (NDBC, Open-Meteo, CO-OPS tides) | `config/marine.json` | Hourly |
| County Line surf tile | `surfing.py` (Open-Meteo Marine, NDBC, CO-OPS tides) | `config/marine.json` | Hourly |
| Word of the day (English and Mexican Spanish) | `word_of_day.py` (Wiktionary; Spanish list in the repo) | `config/word-of-day.json`, `config/palabras-mx.json` | Daily |
| S&P 500 tile (SPY ETF) | none: TradingView widgets load in the browser | `assets/app.js` (`SPX`) | Live, delayed |
| Album releases | `albums.py` (MusicBrainz; manual additions) | `config/album-artists.json`, `config/manual-releases.json` | Daily |

## Running it locally

```bash
cd fetchers && for f in weather marine_zone sailing surfing sports word_of_day albums; do python3 $f.py; done && cd ..
```

```bash
python3 -m http.server 8765
```

Then open http://localhost:8765. Opening `index.html` directly from disk won't work, because browsers block reading the data files from a `file://` page.

## Workflows

- `hourly.yml`: runs at 17 minutes past each hour, or by hand from the Actions tab.
- `daily.yml`: runs at 08:23 UTC (just after midnight in Los Angeles), or by hand.
- `deploy.yml`: publishes the site. It runs on pushes to `main`, by hand, and at the end of each fetch run.

GitHub turns off scheduled workflows in a public repo after 60 days with no activity. If the data stops updating, check the Actions tab and re-enable the workflow.

## Credits

Weather and marine forecasts by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Alerts and the marine zone forecast from the National Weather Service. Buoy observations from NOAA NDBC; tide predictions from NOAA CO-OPS. English word of the day from Wiktionary (CC BY-SA 4.0). SPY quote and chart by TradingView. Schedules from ESPN. Release data from MusicBrainz.
