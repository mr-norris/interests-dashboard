# Interests Dashboard

A personal dashboard page: compact conditions tiles at the top (not on a phone), then sections for the things I follow. What's on the page, how it runs and the rules are in [CLAUDE.md](CLAUDE.md); the research and the decisions behind them are in [HISTORY.md](HISTORY.md).

## How it works

- **The page** (`index.html`, `assets/`) is plain HTML, CSS and JavaScript. It only reads the JSON files in `data/`. Opening it never calls an outside service. It can be added to a phone's home screen (Share, then Add to Home Screen on an iPhone; Install app in Chrome on Android) and then opens full screen from its own icon; the manifest is `assets/manifest.webmanifest` and `tools/make_icons.py` draws the icons.
- **Fetchers** (`fetchers/*.py`, Python standard library only) each get data from one source and write `data/<source>.json` with a `fetched_at` time. If a fetch fails, the previous data is kept and the error is recorded, and the page shows the last good data with its age.
- **GitHub Actions** runs the fetchers, commits the updated data files, and publishes the site to GitHub Pages. An outside scheduler (cron-job.org) starts the runs on time; GitHub's own schedule is the backup (see Workflows).
- **Settings** you're likely to change live in `config/`, not in code.

## What's built

| Piece (name on the page) | Fetcher | Config | Schedule |
|---|---|---|---|
| Los Angeles weather tile | `weather.py` (Open-Meteo, NWS alerts) | `config/weather.json` | Hourly |
| Word of the day (English and Mexican Spanish) | `word_of_day.py` (Wiktionary; Spanish list in the repo) | `config/word-of-day.json`, `config/palabras-mx.json` | Daily |
| **Neighborhood filter**: twelve Eastside buttons (Cypress Park and Glassell Park share one) above the sections that narrow every section listing places or events (Restaurants, Before/After Dinner, Quick Bites, Drinks, Movies, Comedy and Live music; not the tiles or Sports); never remembered between visits | None of its own: `live_music.py`, `comedy.py`, `repertory.py` and `art.py` write each venue's neighborhood as `hood`, and `date_night.py` writes the button list | `config/eastside.json` | With the daily run |
| **Restaurants**: three Eastside picks a week, with a Refresh button for three others | `date_night.py` (no outside calls; also writes the full candidate pool the button reads) | `config/date-night-candidates.json`, `config/eastside.json` | Daily run, picks on Mondays |
| **Quick Bites**: three casual Eastside counter spots a week (`$` to `$$`), with a food search box and Refresh | `quick_bites.py` (no outside calls; also writes the full list the search reads) | `config/quick-bites.json`, `config/eastside.json` | Daily run, picks on Mondays |
| **Drinks**: three Eastside bar picks a week, with Bars, Beer, Cocktails and Wine buttons and Refresh | `drinks.py` (no outside calls; also writes the full list the buttons read) | `config/drinks.json`, `config/eastside.json` | Daily run, picks on Mondays |
| **Before/After Dinner**: evening drop-in options for the next seven nights (pop-in bars' shows, comedy, art openings, museum music nights, talks), with Art, Comedy, Music, Talks and Misc. filter buttons and an "On view now" list of open exhibitions | No fetch of its own: the page filters the live-music and Eventbrite data to venues marked `pop_in`; `art.py` (no outside calls) builds the art list | `config/music-venues.json` (`pop_in`), `config/galleries.json` (Muse adds to it) | Daily |
| **Movies**: the next week (or the dates chosen in the date menu: this weekend, next week or the next 30 days) at New Beverly, the American Cinematheque, Vidiots, the Academy Museum, Brain Dead Studios, the Vista and the Alex Theatre | `repertory.py` (each cinema's own schedule; film prints, guests and sold-out shows marked) | `config/repertory.json`, `config/film-directors.json` | Daily |
| **Comedy**: one list of the next week, or of the dates chosen in the date menu | `comedy_shows.py` (reads six clubs' own calendars: The Comedy Store, The Ice House, Hollywood Improv, The Upstairs, Dynasty Typewriter, The Elysian), Eventbrite comedy via `eventbrite_shows.py`, `comedy.py` (the venue list), and Largo at the Coronet's shows from `venue_pages.py` through the merged shows | `config/comedy-venues.json` | Daily (Eventbrite at each deploy) |
| **My Picks** and **Live Music** (side by side): your favorites' LA shows in the next six months (plus art shows by the watched artists in `config/galleries.json`, from `art.py`), and the other concerts at your venues this week, or on the dates chosen in the date menu | `jambase.py` (JamBase Data), then `live_music.py` (merges hand-entered nights and venue calendars, and sets each show's kind) | `config/live-artists.json`, `config/music-venues.json`, `config/music-shows.json`, `config/show-kinds.json` (hand corrections to a show's kind; the kind itself is decided in one place, `classify_show` in `fetchers/common.py`), `config/jambase.json`, `config/la-county.json` | Daily |
| Live music: club nights and DJ sets that JamBase misses, by your favorites and at your venues | `nineteen_hz.py` (19hz.info's Southern California listing, one request; keeps shows billing an artist on your list and nights at a venue on your list, including the weekly and monthly nights in its Recurring table) | `config/live-artists.json`, `config/music-venues.json`, `config/la-county.json` | Daily |
| Live music: Permanent Records Roadhouse's and The High Low's own calendars (trivia, karaoke, comedy, free nights), and Largo at the Coronet's ticket listing (comedy unless JamBase lists a concert that night) | `venue_pages.py` (used instead of JamBase for those venues; also reads a show's DICE page once to learn whether it's comedy or music, and each Largo show's ticket page once for its time) | `config/music-venues.json` (`default_kind`) | Daily |
| Talks: The Adventurers' Club's Thursday programs (Open Nights) | `adventurers_club.py` (the club's own calendar file, one request), then `live_music.py` | `config/adventurers-club.json` | Daily |
| Talks: Skylight Books' in-store author events | `skylight_books.py` (the store's RSVP listing on Humanitix, one request), then `live_music.py` | `config/skylight-books.json` | Daily |
| Live music and Comedy: small venues on Eventbrite, and Game Changer Wrestling's LA shows. Talks: Lectures on Tap and the Philosophical Research Society | `eventbrite_shows.py` (Eventbrite) | `config/music-venues.json` (`eventbrite`), `config/live-artists.json` (`eventbrite_organizers`), `config/talks.json` | Every deploy (never committed; see below) |
| Restaurant headlines (not shown as a section; Restaurants uses them for "not on your list yet"). Each story about a place that isn't on the lists opens a `new-place` issue. A closing story that names a place on the Restaurants, Drinks or Quick Bites lists opens a `place-check` issue asking for a re-check | `restaurants.py` (the Eater LA, L.A. TACO, Time Out and Food Journal Magazine feeds), `place_flags.py` (opens the issues; no outside calls) | `config/restaurants.json`, `config/eastside.json`, the three lists | Daily |
| Data check line at the top of the page | `health.py` (no outside calls) | — | Daily, last |
| Nothing shown on the page: an easter egg. Entering the Konami code opens a YouTube video in a new window | `easter_egg.py` (no outside calls; checks the link) | `config/easter-egg.json` | When the config file changes |
| Nothing on the page: removes one-off shows and art events that ended over two weeks ago from the two hand-kept lists | `cleanup.py` (no outside calls; `--dry-run` shows what would go) | `config/cleanup.json` | Mondays, after the daily data commit |

## Data accounts and keys

Two sources need a key. Each key is a GitHub Actions secret, never a file in the repo. To replace one, run the `gh secret set` line again and paste the new value.

**JamBase Data** (concert listings for your artists and venues)
- Account: [data.jambase.com/account](https://data.jambase.com/account). Usage: [data.jambase.com/account/usage](https://data.jambase.com/account/usage). Plans: [data.jambase.com/pricing](https://data.jambase.com/pricing).
- Docs: [API docs](https://data.jambase.com/docs), [rate limits and quota](https://data.jambase.com/api/docs/rate-limits), [attribution rules](https://data.jambase.com/api/docs/attribution), [FAQ](https://data.jambase.com/faq).
- Key: the API Key on the account's API Key tab, saved with `gh secret set JAMBASE_API_KEY --repo mr-norris/interests-dashboard`.
- Plan: Developer, since December 11, 2026 (the owner switched from the 14-day trial himself). It is $0 a month and bills calls over 1,000 a month at $0.05 each, so `jambase.py` checks the account's usage first and stops at 600 calls a billing period (`config/jambase.json`). It uses about 10 calls a day, plus one or two once for each newly added artist or venue. The count is in `data/jambase.json` and the job output, not on the page.
- Display terms: "Concert data by JamBase" linked to jambase.com, and each JamBase show linked to its ticket link exactly as JamBase gives it (its JamBase page when there is none), both with `rel="nofollow"`.

**Eventbrite** (Nico's and Club Tee Gee comedy and music, Game Changer Wrestling's LA shows, two talk series)
- Key: the **Private Token** from [eventbrite.com/platform/api-keys](https://www.eventbrite.com/platform/api-keys) (Account Settings → Developer Links → API Keys), saved with `gh secret set EVENTBRITE_TOKEN --repo mr-norris/interests-dashboard`. The page's other values (API Key, Client Secret, Public Token) are rejected.
- Docs: [API reference](https://www.eventbrite.com/platform/api), [API terms of use](https://www.eventbrite.com/help/en-us/articles/833731/eventbrite-api-terms-of-use/).
- Free, about 1,000 calls an hour per token; this uses a few per deploy.
- Terms: no storing content about past events, so `eventbrite_shows.py` runs in the deploy step and its file is never committed. Each listing shows its title and links to its Eventbrite page, and the page doesn't use Eventbrite's name or logo.
- Organizers followed: Baby Battista @ Nico's (77451581323), Peacock at Club Tee Gee (19355816876), Laugh Factory Hollywood (18525142576), Lyric Hyperion (58553675543), Game Changer Wrestling (16962477962).

**Muse** (the owner's Instagram agent) covers what JamBase and Eventbrite can't see. Its guide is [MUSE.md](MUSE.md), and its account list is `config/instagram-watchlist.json`.

## Running it locally

```bash
cd fetchers && for f in weather word_of_day comedy comedy_shows art restaurants date_night drinks quick_bites jambase venue_pages nineteen_hz adventurers_club skylight_books live_music repertory eventbrite_shows health; do python3 $f.py; done && cd ..
```

```bash
python3 -m http.server 8765
```

Checks (no outside calls):

```bash
python3 -m unittest discover tests
```

`jambase.py` and `eventbrite_shows.py` skip themselves unless `JAMBASE_API_KEY` and `EVENTBRITE_TOKEN` are set in your shell (see `.env.example`).

Then open http://localhost:8765. Opening `index.html` directly from disk won't work, because browsers block reading the data files from a `file://` page.

## Workflows

- `hourly.yml`: weather. (Sports is off the page; `fetchers/sports.py`, `assets/sports.js` and `assets/sports.css` are kept, and `sports.js` says how to put it back.)
- `daily.yml`: everything else, then the health check. Two small jobs follow: one keeps the `data-health` issue, the other opens a `new-place` issue for each new place in the restaurant headlines and a `place-check` issue when a closing story names a listed place.
- `tests.yml`: runs the checks in `tests/` when the fetchers change. A failure doesn't block updates; GitHub emails you.
- `config.yml`: when a file in `config/` changes on `main`, re-runs the steps that need no outside request (comedy links, art, date night, drinks, quick bites, live music, the easter egg's link) and publishes, so a merged pull request or a hand edit shows on the page within minutes. A config file that fails its check keeps the last good data and turns the run red.
- `config-check.yml`: on a pull request that changes `config/`, posts a comment listing the entries it adds, removes and changes and whether the files pass their checks, with removed entries and anything that looks like a personal detail called out.
- `deploy.yml`: publishes the site. If a deploy fails on a temporary GitHub error, start a new run from the Actions tab (Run workflow) rather than re-running the failed one. It runs on pushes to `main`, by hand, and at the end of each fetch run.

**What starts the runs.** GitHub skips many of its own scheduled runs (the hourly job was running about three times a day), so an outside scheduler starts them:

- **cron-job.org** (free) calls GitHub's API at the top of every hour for `hourly.yml` and at 12:23 AM Los Angeles time for `daily.yml`: `POST https://api.github.com/repos/mr-norris/interests-dashboard/actions/workflows/<file>/dispatches` with the body `{"ref":"main"}`. GitHub answers 204.
- The call uses a fine-grained GitHub token named `dashboard-scheduler`, limited to this repository with Actions read and write only. It lives in the cron-job.org account, nowhere in this repo, and **expires March 25, 2027**. To replace it: open it under GitHub's fine-grained tokens, choose Regenerate token (the old one stops working at once), and paste the new one into the `Authorization: Bearer …` header of both jobs; or [create a new one](https://github.com/settings/personal-access-tokens/new) the same way. A test run of each job in cron-job.org should get 204.
- **GitHub's own schedule is the backup**: 47 minutes past each hour, and 11:23 UTC for the daily run. Each workflow starts with a `gate` job that runs `fetchers/fresh.py` and skips a scheduled run when the data is already fresh (weather under 75 minutes old; the health check under 25 hours old), so the two never double up.
- Runs started from outside or by hand (Actions tab → Run workflow) always go ahead.

**Health check:** after the daily run, `health.py` checks every source for errors, stale data and sudden drops (a sign a venue's page was redesigned). Problems show as one line at the top of the page; anything lasting two daily runs opens a `data-health` issue that GitHub emails you about, and the workflow closes it when things recover.

GitHub turns off scheduled workflows in a public repo after 60 days with no activity. That only affects the backup; if the data stops updating, check cron-job.org's job history first, then the Actions tab.

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Alerts from the National Weather Service. English word of the day from Wiktionary (CC BY-SA 4.0). Restaurant headlines from Eater LA, L.A. TACO, Time Out and Food Journal Magazine. Screening times from each cinema's own schedule, and comedy listings from each club's own calendar. Concert data by [JamBase](https://www.jambase.com). Small-venue and wrestling listings from each organizer's Eventbrite page.
