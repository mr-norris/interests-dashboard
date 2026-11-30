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
| Comedy: one list of the next two weeks | `comedy_shows.py` (reads four clubs' own calendar pages), Eventbrite comedy via `eventbrite_shows.py`, `comedy.py` (venue links) | `config/comedy-venues.json` | Daily (Eventbrite at each deploy) |
| New restaurants (Eastside highlighted) | `restaurants.py` (Eater LA feed) | `config/restaurants.json`, `config/eastside.json` | Daily |
| Date night (three Eastside picks a week) | `date_night.py` (no outside calls) | `config/date-night-candidates.json`, `config/eastside.json` | Daily run, picks on Mondays |
| Live music: your artists' LA shows and two weeks at your venues | `jambase.py` (JamBase Data), then `live_music.py` (merges hand-entered nights) | `config/live-artists.json`, `config/music-venues.json`, `config/music-shows.json`, `config/jambase.json`, `config/la-county.json` | Daily |
| Live music: Permanent Records Roadhouse's own calendar (trivia, comedy, free nights) | `venue_pages.py` (reads its calendar page; used instead of JamBase there) | — | Daily |
| Out tonight: tonight's shows at pop-in venues, and art galleries and openings | No fetch of its own: the page filters the live-music data to venues marked `pop_in`; `art.py` (no outside calls) builds the art list | `config/music-venues.json` (`pop_in`), `config/galleries.json` (Muse adds to it) | Daily |
| Live music: comedy and music at small venues, and Game Changer Wrestling's LA shows | `eventbrite_shows.py` (Eventbrite) | `config/music-venues.json` (`eventbrite`), `config/live-artists.json` (`eventbrite_organizers`) | Every deploy (never committed; see below) |
| Repertory film: the next week at New Beverly, the American Cinematheque, Vidiots and the Academy Museum | `repertory.py` (each cinema's own schedule; your directors' films, film prints and guests marked) | `config/repertory.json`, `config/film-directors.json` | Daily |

## Data accounts and keys

Two sources need a key. Each key is a GitHub Actions secret, never a file in the repo. To replace one, run the `gh secret set` line again and paste the new value.

**JamBase Data** (concert listings for your artists and venues)
- Account: [data.jambase.com/account](https://data.jambase.com/account). Usage: [data.jambase.com/account/usage](https://data.jambase.com/account/usage). Plans: [data.jambase.com/pricing](https://data.jambase.com/pricing).
- Docs: [API docs](https://data.jambase.com/docs), [rate limits and quota](https://data.jambase.com/api/docs/rate-limits), [attribution rules](https://data.jambase.com/api/docs/attribution), [FAQ](https://data.jambase.com/faq).
- Key: the API Key on the account's API Key tab, saved with `gh secret set JAMBASE_API_KEY --repo mr-norris/interests-dashboard`.
- Plan: the 14-day free trial (no card, stops at 1,000 calls) ends December 13, 2026. The free Developer plan needs a card on file and bills calls over 1,000 a month at $0.05 each, so `jambase.py` checks the account's usage first and stops at 600 calls a billing period (`config/jambase.json`). It uses about 7 calls a day. The page shows the count under Live music ("99 of 600 calls used").
- Display terms: "Concert data by JamBase" linked to jambase.com, and each JamBase show linked to its JamBase page, both with `rel="nofollow"`.

**Eventbrite** (Nico's and Club Tee Gee comedy and music, Game Changer Wrestling's LA shows)
- Key: the **Private Token** from [eventbrite.com/platform/api-keys](https://www.eventbrite.com/platform/api-keys) (Account Settings → Developer Links → API Keys), saved with `gh secret set EVENTBRITE_TOKEN --repo mr-norris/interests-dashboard`. The page's other values (API Key, Client Secret, Public Token) are rejected.
- Docs: [API reference](https://www.eventbrite.com/platform/api), [API terms of use](https://www.eventbrite.com/help/en-us/articles/833731/eventbrite-api-terms-of-use/).
- Free, about 1,000 calls an hour per token; this uses a few per deploy.
- Terms: no storing content about past events, so `eventbrite_shows.py` runs in the deploy step and its file is never committed. Each listing shows its title and links to its Eventbrite page, and the page doesn't use Eventbrite's name or logo.
- Organizers followed: Baby Battista @ Nico's (77451581323), Peacock at Club Tee Gee (19355816876), Laugh Factory Hollywood (18525142576), Lyric Hyperion (58553675543), Game Changer Wrestling (16962477962).

**Muse** (the owner's Instagram agent) covers what JamBase and Eventbrite can't see. Its guide is [MUSE.md](MUSE.md), and its account list is `config/instagram-watchlist.json`.

## Running it locally

```bash
cd fetchers && for f in weather sports word_of_day comedy comedy_shows art restaurants date_night jambase venue_pages live_music repertory eventbrite_shows; do python3 $f.py; done && cd ..
```

```bash
python3 -m http.server 8765
```

`jambase.py` and `eventbrite_shows.py` skip themselves unless `JAMBASE_API_KEY` and `EVENTBRITE_TOKEN` are set in your shell (see `.env.example`).

Then open http://localhost:8765. Opening `index.html` directly from disk won't work, because browsers block reading the data files from a `file://` page.

## Workflows

- `hourly.yml`: runs at 17 minutes past each hour, or by hand from the Actions tab.
- `daily.yml`: runs at 08:23 UTC (just after midnight in Los Angeles), or by hand.
- `deploy.yml`: publishes the site. If a deploy fails on a temporary GitHub error, start a new run from the Actions tab (Run workflow) rather than re-running the failed one. It runs on pushes to `main`, by hand, and at the end of each fetch run.

**Health check:** after the daily run, `health.py` checks every source for errors, stale data and sudden drops (a sign a venue's page was redesigned). Problems show as one line under the page title; anything lasting two daily runs opens a `data-health` issue that GitHub emails you about, and the workflow closes it when things recover.

GitHub turns off scheduled workflows in a public repo after 60 days with no activity. If the data stops updating, check the Actions tab and re-enable the workflow.

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Alerts from the National Weather Service. English word of the day from Wiktionary (CC BY-SA 4.0). Schedules from ESPN. Restaurant headlines from Eater LA. Concert data by [JamBase](https://www.jambase.com). Small-venue and wrestling listings from each organizer's Eventbrite page.
