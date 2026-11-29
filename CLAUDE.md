# Interests Dashboard

A personal dashboard for its owner's interests: one page he reopens to see current information for each interest. He is based in Los Angeles, and most sections are LA-specific.

"The owner" in this file means the person the dashboard is for. The file sits in a public repository, so it does not name him. This file records the decisions made so far and the questions still open. Read it before proposing architecture or writing code.

## Status

Building, one piece at a time (see Working agreements for the order). Source details were researched in November 2026, so confirm endpoints, station IDs, limits, and pricing before relying on them.

Built so far (November 28, 2026):

- Scaffold: page shell (`index.html`, `assets/`), shared fetch helper (`fetchers/common.py`), Pages deploy workflow, hourly fetch workflow.
- **Los Angeles weather tile**, end to end (`fetchers/weather.py`, `config/weather.json`, `data/weather.json`).
- **Sports section**, moved from view-time ESPN calls to the hourly fetch (`fetchers/sports.py`, `config/teams.json`, `data/sports.json`). See "Sports section" below.
- **Marine zone PZZ655**, fetched once for both marine tiles (`fetchers/marine_zone.py`, `data/marine_zone.json`).
- **Sailing conditions in San Pedro**, end to end (`fetchers/sailing.py`, `data/sailing.json`).
- **Surfing conditions at County Line**, end to end (`fetchers/surfing.py`, `data/surfing.json`).
- Stations, points, and thresholds for both marine tiles live in `config/marine.json`. Shared NOAA parsing is in `fetchers/noaa.py`.
- **Word of the day**, end to end (`fetchers/word_of_day.py`, `config/word-of-day.json`, `config/palabras-mx.json`, `data/word_of_day.json`), run by the daily workflow (`.github/workflows/daily.yml`). See "Word of the day" below for the source change.

- **S&P 500 tile**, using TradingView widgets for SPY (code in `assets/app.js`, no fetcher). See "S&P 500" below for what was checked and the gaps.

- **Album release dates**, end to end (`fetchers/albums.py`, `fetchers/musicbrainz.py`, `config/album-artists.json`, `config/manual-releases.json`, `data/albums.json`, generated IDs in `data/album_artist_ids.json`), in the daily workflow. See "How it's built" under section 1.

Next: live music by tracked artist (reuses `fetchers/musicbrainz.py`; separate `config/live-artists.json`).

**Station checks, November 28, 2026** (see the marine tile sections for details):

- Angels Gate (AGXC1 / CO-OPS 9410647) is listed but has reported nothing since November 19, 2026. All the Port of LA and Long Beach harbor stations (PFXC1, PRJC1, PSXC1, PFDC1) stopped at the same time, so it looks like a harbor-wide outage. The sailing tile shows a dash with "offline since" until it returns. No other nearby station has wind; Santa Monica (ICAC1) does but is 25 miles away, so it was not substituted.
- Buoy 46217 (Anacapa Passage) is no longer active at NDBC. The surf tile uses **46268, Topanga Nearshore** (CDIP 103, 34.022, -118.578) in its place, alongside 46025, which works.
- Confirmed: 46222 and 46253 (San Pedro), 46025, tide stations 9410660 (Los Angeles) and 9410840 (Santa Monica), the PZZ655 forecast text and alerts, and Open-Meteo Marine data at the County Line point (it snaps to 34.042, -118.958).

## Page layout

**Top of the page: five compact tiles**

- **Los Angeles weather**: current conditions, expandable to a seven-day forecast
- **S&P 500**: a small chart or status area
- **Word of the day**: one English word and one Mexican Spanish word
- **Sailing conditions in San Pedro**
- **Surfing conditions at County Line**

These are glanceable. Each shows a handful of numbers or words and, where it applies, the time of the reading. Put the weather tile first. The order of the rest is a default the owner can change.

Five tiles is a lot for the top of a phone screen. Lay them out as a compact grid that wraps (for example two across on a phone and five across on a desktop), keep each tile to a few lines, and put detail behind an expand control, so the six sections below are still reachable without long scrolling.

**Below: the sports section, then the six sections**

0. **Sports**: the Kansas Jayhawks men's basketball, Kansas City Chiefs, and Los Angeles Dodgers, side by side. See "Sports section" below.

1. **Album release dates** for artists and albums the owner follows
2. **Date night restaurant of the week**: one pick per week
3. **New restaurants on the Eastside of LA**
4. **Comedy and wrestling in LA**: upcoming comedy at six venues the owner chose, plus one weekly show, with comedians he follows highlighted, and announced Game Changer Wrestling shows in Los Angeles
5. **Live music**: shows at venues and wine bars the owner follows, plus LA shows by artists he tracks. No festivals.
6. **New films and documentaries**: upcoming and recent releases from directors and production studios the owner follows

## Decisions already made

1. **Custom code, not prebuilt widgets.** The dashboard is a single custom page with its own layout, so sections can be mixed freely.
2. **APIs first, scraping last.** Use an API or a published feed (RSS, iCal, open data) wherever one exists. Scrape only when there is no alternative, and never as the primary source.
3. **Gather data separately from displaying it.** A scheduled job fetches from each source and writes normalized data to a local store. The page only reads that store. It must never fetch third-party sites at view time. The one exception is the S&P 500 tile: the owner chose an embedded TradingView widget, which loads from TradingView when the page opens. Do not treat that as permission for any other view-time call.
4. **Static content stays static.** Anything that rarely changes (favorite albums, reference links) is written into the page or a config file, not fetched.

## Architecture rules

- One fetcher module per source, each writing the same normalized shape (for example `data/<source>.json`) with a `fetched_at` timestamp.
- If a fetch fails, keep the previous data and record the error. The page shows the last good data with its age, so one broken source never blanks the dashboard.
- Run fetchers on a schedule, at a rate that fits the data:
  - Weather, sailing, and surfing conditions: hourly
  - Album releases, comedy, live music, wrestling, films, and the English word of the day: daily
  - S&P 500: no scheduled fetch, because the embedded widget supplies its own data
  - Restaurant sections: weekly
- Do not fetch on page load.
- Keep API keys, tokens, and the owner's home location out of the repo and out of anything published. Store them as GitHub Actions secrets, with a `.env.example` for local runs. See Hosting below.
- Put the owner's choices in config files, not code: the two artist lists, the comedian list, the director and studio lists, Eastside neighborhoods, comedy venues, date-night candidates, weather stations and coordinates.
- Hosting is decided (GitHub Pages, see below). **Stack confirmed by the owner on November 28, 2026:** plain HTML, CSS, and JavaScript reading JSON files from `data/`, with Python fetch scripts (standard library only) run by GitHub Actions.
- The page uses system fonts only. Do not add web fonts from a font host. The only third-party requests when the page opens are the S&P 500 tile's TradingView widgets, which the owner chose (decision 3).

## Hosting: GitHub Pages

The owner will host the dashboard on GitHub Pages for now and set it as his browser's homepage.

**What that means for the build**

- GitHub Pages serves static files only. There is no server, which fits the rule that the page only reads stored data.
- Run the fetchers in **GitHub Actions** on a schedule. Each run writes the data files and publishes the site.
- The page must make no calls that need a key. Every keyed API (Ticketmaster, TMDB, and JamBase if used) is called only from Actions, with keys held as repository secrets.
- It loads every time the owner opens his browser, so keep it fast: one small page, no heavy framework, data read from local JSON, nothing that blocks rendering.
- It will be opened on a desktop browser as the homepage and also on a phone. Make the layout work at both widths.

**Everything published is public**

- The owner has confirmed a public site is fine, on the condition that it carries no personally identifying information beyond his interests. Assume the repository is public too.
- A GitHub Pages site is public to anyone with the URL. On a free GitHub account the repository must also be public. Private publishing needs an organization on GitHub Enterprise Cloud.
- Treat every file in the repo and every data file the page reads as public. That includes config files, the date-night candidate list, and the fetch history.
- **Never publish the owner's home location or anything that reveals it.** Distances from home to several restaurants are enough to work out where home is. See section 2 for how distance is handled.
- Do not put personal details in the page title, the data, or commit messages. That includes the owner's name, email address, and employer. Use a generic contact in API `User-Agent` headers, or read it from a secret.

**Scheduled runs in GitHub Actions**

- Actions minutes are free for standard runners in public repositories.
- Scheduled runs can start late or be skipped when GitHub is busy, especially at the top of the hour. Schedule at an odd minute (for example `17 * * * *`), and never assume a run happened. The page already shows each reading's age, which covers this.
- In a public repository, schedules are switched off after 60 days without repository activity. Tell the owner this, and confirm whether commits made by the workflow itself count as activity before relying on them.
- The shortest schedule interval is five minutes. Hourly is the fastest this project needs.
- Use separate workflows for the hourly, daily, and weekly fetchers so one failure does not block the others.
- **Persistence, confirmed by the owner:** each fetch workflow commits the updated `data/*.json` files to `main`, then calls the deploy workflow. The last good data is therefore always in the repo. The cost is many small automated commits ("Update hourly data").
- GitHub Pages lets browsers cache files for 10 minutes. The deploy step stamps the CSS and JS links in `index.html` with a hash of `assets/` (`?v=…`), so a new page never loads an old script or stylesheet.
- Pushes made with a workflow's `GITHUB_TOKEN` do not trigger other workflows, so each fetch workflow calls `deploy.yml` itself. All fetch workflows share the `data-commit` concurrency group so their commits never race.
- On the 60-day rule: the hourly workflow commits every hour, and those commits are widely reported to count as repository activity, but GitHub's documentation does not say so explicitly. If the schedules ever stop, re-enable them on the Actions tab.

**Terms to check before publishing third-party data on a public page**

- Open-Meteo requires credit on the page.
- Ticketmaster and JamBase have display terms.
- TMDB requires its logo and a credit notice. See section 6.

## Top-of-page tiles

The weather, sailing, and surfing tiles use free public weather data. No scraping is needed. The S&P 500 and word of the day tiles have their own subsections at the end of this part.

**Shared rules for the sailing and surfing tiles**

The Los Angeles weather tile has its own rules in its subsection below.

- Show raw numbers, not a verdict. Never label conditions "good" or "bad" unless the owner has given thresholds for that tile.
- **Sailing: measurements only.** The owner is new to sailing and wants to read the numbers and judge for himself. Do not add a rating, a color-coded verdict, or advice to the sailing tile. An active National Weather Service alert is an official warning, not a verdict, so still show it prominently.
- **Surfing: measurements only.** The owner chose the same approach for County Line. Show swell height, period, and direction, plus wind and tide, with no rating or "worth the drive" verdict.
- Optional idea, not approved: show the standard Beaufort description next to the wind speed (for example "12 kn, moderate breeze") as a plain reference label. Ask the owner before adding it.
- Show the observation time on each tile. Conditions go stale quickly, so flag any reading older than three hours.
- Units: wind in knots, wave and swell height in feet, period in seconds, direction as a compass point. NOAA data files are metric and in UTC, so convert both.
- Buoys and stations go offline for maintenance. Treat missing values as normal and show a dash, not an error.
- The National Weather Service API (`api.weather.gov`) requires a descriptive `User-Agent` header.
- One NWS marine zone covers both marine locations: **PZZ655**, "Inner waters from Point Mugu to San Mateo Point". Fetch it once and use it for the sailing and surfing tiles.
  - Zone forecast text: `https://tgftp.nws.noaa.gov/data/forecasts/marine/coastal/pz/pzz655.txt`
  - Active alerts such as Small Craft Advisories: `https://api.weather.gov/alerts/active?zone=PZZ655`
  - The forecast is free text with sub-areas (it names the San Pedro Channel separately). Show the current period's text as is. Do not try to parse numbers out of it.

### Los Angeles weather

A general weather tile for Los Angeles, first in the top row.

**How it behaves**

- **Collapsed (default):** current temperature, a short conditions label with an icon, today's high and low, and the time of the reading. One line or two at most.
- **Expanded:** a seven-day forecast, one row per day, with day name, conditions, high and low, and chance of rain.
- The owner taps or clicks the tile to expand and collapse it. Use the browser's built-in disclosure element (`<details>` and `<summary>`) so it works without a framework and with a keyboard.
- All seven days are already in the stored data, so expanding must not trigger a fetch.
- Remembering whether the tile was left open is optional. If added, store it in the browser only, and make sure the page still works when storage is unavailable.

**Data**

| Data | Source | Notes |
|---|---|---|
| Current conditions and seven-day forecast | Open-Meteo forecast API | Already used for wind in the marine tiles, so one more request to the same service. Free for non-commercial use, no key. Request current temperature, weather code, and wind, plus daily high, low, weather code, and precipitation probability for seven days. Confirm the parameter names in its docs. |
| Weather alerts | National Weather Service, `https://api.weather.gov/alerts/active` filtered to the Los Angeles point or zone | Heat advisories, wind warnings, red flag warnings, flood watches. Show an active alert on the collapsed tile so it is never hidden. |

- A second option for the forecast is the National Weather Service forecast API, which is public domain and gives plain-language text for each period. Use it if Open-Meteo's terms or reliability become a problem.
- Map Open-Meteo's numeric weather codes to a short label and a small icon. Keep the icon set tiny, and inline or local, with no icon font or external image host.

**Rules**

- **Location:** use a fixed public point for Downtown Los Angeles (about `34.05, -118.24`), kept in config. Never use the owner's home location for this tile, because the site is public.
- Los Angeles weather varies a lot between the coast, the basin, and the valleys. Label the tile "Downtown LA" so the reading is not mistaken for the whole city.
- **Units:** Fahrenheit, and miles per hour for wind. This differs from the marine tiles, which use knots.
- **Refresh:** hourly, with the other conditions tiles. "Current" therefore means the last hourly reading, which can be more than an hour old when a scheduled run is late. Show the reading time, and flag it when it is older than three hours.
- Convert times to Los Angeles local time, including the day boundaries in the seven-day list.
- Credit Open-Meteo on the page, as the surf tile already requires.

### Sailing conditions in San Pedro

Show: wind speed, gusts, and direction now; wind forecast for the rest of the day; wave height; next high and low tide; any active marine alert.

| Data | Source | Notes |
|---|---|---|
| Wind now | NOAA station **AGXC1**, Angels Gate (CO-OPS station `9410647`) | At the harbor entrance. Wind speed, gusts, direction, pressure, air temperature. Available from NDBC (`https://www.ndbc.noaa.gov/data/realtime2/AGXC1.txt`) or the CO-OPS API (`https://tidesandcurrents.noaa.gov/api/`). |
| Waves now | NDBC buoy **46222**, San Pedro (CDIP 092) | Wave height, period, direction, water temperature. `https://www.ndbc.noaa.gov/data/realtime2/46222.txt`. Buoy 46253 (San Pedro South) is a backup. |
| Wind forecast | Open-Meteo forecast API, hourly wind speed, gusts, direction | Free for non-commercial use, no key. Request knots. Confirm the parameter names in its docs. |
| Tides | NOAA CO-OPS tide predictions, Los Angeles station `9410660` | Confirmed November 28, 2026. Predictions can be fetched for a week at a time. |
| Forecast text and alerts | NWS zone PZZ655 | See shared rules. |

### Surfing conditions at County Line

County Line is the beach break at the Los Angeles and Ventura county line on Pacific Coast Highway, at about `34.0517, -118.9600`.

Show: swell height, period, and direction; local wind speed and direction; next high and low tide; sunrise and sunset; water temperature if available.

| Data | Source | Notes |
|---|---|---|
| Swell forecast | Open-Meteo Marine API, `https://marine-api.open-meteo.com/v1/marine` | Free for non-commercial use, no key. Hourly `swell_wave_height`, `swell_wave_period`, `swell_wave_direction`, plus `wave_height` and `wind_wave_height`. Points on the coast can return nulls, so use a point just offshore of the break and confirm it returns data. Credit Open-Meteo on the page (CC BY 4.0). |
| Swell observed | NDBC buoys **46268** Topanga Nearshore (CDIP 103) and **46025** Santa Monica Basin | 46217 (Anacapa Passage) was the first choice but is no longer active (checked November 28, 2026); 46268 replaced it. Each is roughly 20 to 30 miles from the break. Use as a reality check on the forecast. |
| Wind | Open-Meteo forecast API at the break's coordinates | Wind direction matters as much as speed for surf. Show both. |
| Tides | NOAA CO-OPS tide predictions, Santa Monica station `9410840` | Confirmed November 28, 2026. |
| Sunrise and sunset | Open-Meteo daily values | |
| Forecast text and alerts | NWS zone PZZ655 | See shared rules. |

**How the tiles are built (November 28, 2026)**

- Sailing, collapsed: wind now from Angels Gate (a dash and "offline since" when the station is down), waves from buoy 46222 (46253 if 46222 has no recent reading), the next tide, the reading time, and any active PZZ655 alert. Expanded: the station wind, the Open-Meteo wind forecast for the rest of the day, buoy detail with water temperature, the next four tides, and the zone forecast's headlines and current period as written.
- Surfing, collapsed: this hour's forecast swell (height, period, direction) and wind at the break, the next tide, water temperature, and any alert. Expanded: today and the next two days at 7 AM, 10 AM, 1 PM and 4 PM, with sunrise, sunset and that day's tides, then the two buoys and the zone forecast.
- A reading older than `stale_after_hours` (3) gets an age flag. One older than `offline_after_hours` (24) is treated as a station outage and shown as a dash. Both are in `config/marine.json`.
- Wind is written direction first ("SW 8 kn, gusts 12") so the direction isn't read as belonging to the gusts.

Limits to be upfront about on the tile:

- Offshore swell height is not the same as wave height at the break. Label the number "swell", not "surf height".
- Surfline has no official public API. Its undocumented endpoints and scraping services are off limits. A static link to County Line's Surfline page is fine.
- One surf guide lists the spot's best conditions as a west swell with offshore wind from the north-northeast. Treat that as background for a later rating feature, not as a rule to code now.

### S&P 500

The owner wants a chart or small area near the top showing the status of the S&P 500.

**The constraint: index values are licensed.** The obvious free source, the Federal Reserve's FRED service, publishes the daily close but carries a notice that reproducing the S&P 500 data is prohibited without S&P's written permission. Do not republish FRED's S&P 500 series on this public page. Free market-data APIs each have their own rules on display and redistribution, and many allow personal use only.

**Decision: the owner chose Option A, the embedded TradingView widget.** Build that. Option B is kept below as the fallback if the widget cannot show the S&P 500, stops being free, or proves too slow.

- **Option A, an embedded TradingView widget (chosen).** TradingView offers free embeddable widgets, such as its Mini Chart and Symbol Overview, that it hosts itself and supplies with data. They carry TradingView branding, and stock data in them is delayed.
  - For: the data provider handles the licensing, the chart moves during the trading day, and no key or account is needed.
  - Against: it breaks decision 3, because the widget loads from TradingView every time the page opens. That adds a third-party script, exposes the visit to TradingView, and can slow the page.
  - If chosen: load it after the rest of the page has rendered, reserve its space so the layout does not jump, and show a plain link if it fails to load or is blocked.
  - Check TradingView's list of markets available in widgets for the S&P 500 index itself. If the index is not offered, use an S&P 500 ETF such as SPY and label it as the ETF.
- **Option B, stored end-of-day data (fallback only).** Fetch daily prices in the scheduled job and draw a small chart on the page from stored data.
  - For: fast, private, and consistent with every other tile.
  - Against: it updates once a day after the close, and the source's terms must explicitly allow showing the data on a public page.
  - Use an S&P 500 ETF (SPY or VOO) as a stand-in for the index, label it as the ETF, and confirm the provider's display terms before building. A free key is likely needed. Confirm no payment details are required.

**As built (November 28, 2026)**

- **The S&P 500 index is not available in TradingView's free widgets.** Their "Available markets" pages list NASDAQ, NYSE, and NYSE Arca stocks (delayed, via Cboe One) but no S&P Dow Jones Indices data; the only "S&P 500" symbols offered are broker CFDs, which are not the index. So the tile shows **SPY (`AMEX:SPY`)**, labeled "S&P 500 (SPY ETF)".
- Two classic embeds from `s3.tradingview.com/external-embedding/`: the **Single Ticker** widget (`embed-widget-single-quote.js`) for price and the day's change in dollars and percent, and the **Mini Chart** (`embed-widget-mini-symbol-overview.js`, `chartOnly: true`, `dateRange: "1M"`) for the month. TradingView's newer web-component versions require a TradingView account to copy the embed code, so they are not used.
- The Symbol Overview widget was tried and dropped: at tile width it truncates, and its change figure covers the chart's date range (the month), not the day.
- Loading: after the window `load` event and an idle callback, into a box with reserved height (190 px). If either embed's script fails, or two iframes haven't appeared within 12 seconds, the box is replaced by a plain "SPY on TradingView" link.
- The widget theme follows `prefers-color-scheme` at load. The iframes get `color-scheme: light` so the browser doesn't paint an opaque white box behind them in dark mode.
- On screens under 1000 px wide the tile spans the full row so the quote is readable; the tile grid uses dense packing so the word tile moves up beside the weather.
- **Gaps against "Either way" below**, because the data is inside TradingView's cross-origin frames and can't be restyled: the dollar change has no "+" sign (the percent does), there is no arrow (direction is shown by sign and color), and there is no "as of" time (the widget shows its own delayed-data marker, and the tile says "delayed"). Option B would close these gaps if they matter.

**Either way**

- Show the latest value, the day's change in points and percent, a small chart (one month by default), and an "as of" time with a "delayed" or "end of day" label.
- Show direction with a sign and an arrow as well as color, so it reads without relying on color.
- Display only. No commentary, signals, or advice.
- Markets are closed on weekends and US holidays. Show the last close with its date rather than an empty tile.

### Word of the day (English and Mexican Spanish)

The owner wants a word of the day in English and in Mexican Spanish near the top.

**Reading of the request (confirmed by the owner on November 28, 2026):** two words each day, one English and one Mexican Spanish, on one tile. Each shows the word, its part of speech, and a one-line meaning. The Spanish word also shows an English gloss. Expanding the tile shows an example sentence for each.

**English word**

- **Merriam-Webster is ruled out.** Its terms of use (last updated October 23, 2024, checked November 28, 2026) allow display only "for your personal, non-commercial use", say you "may not publish, distribute, retransmit" its content, and forbid "data mining, robots… or similar data gathering" without written consent. A public page fetched by a scheduled job does both.
- **Source in use: Wiktionary's Word of the Day** feed (`https://en.wiktionary.org/w/api.php?action=featuredfeed&feed=wotd&feedformat=rss`), freely licensed (CC BY-SA 4.0). Credit Wiktionary and the license on the page.
- The feed carries the last ten days plus tomorrow. Each item's title names its day ("Word of the day for November 28"); the HTML has `WOTD-rss-title` for the word, an `<i>` after it for the part of speech, and `WOTD-rss-description` with the senses as list items.
- The tile shows the word, part of speech, and first sense; expanded, up to three senses and a link to the entry. No example sentence for English: Wiktionary's quotations are long and vary in format.

**Mexican Spanish word**

- No feed for a Mexican Spanish word of the day was found. The Real Academia Española shows a "palabra del día" on its dictionary site, but no feed was found for it, and it covers general Spanish, not Mexican usage.
- The word list lives in **`config/palabras-mx.json`** (config, not data, because the owner edits it). It started with 269 AI-drafted entries (139 everyday, 110 colloquial, 20 vulgar), none checked yet. An optional `lookup` field gives the dictionary headword for phrases.
- DEM (`dem.colmex.mx`) and RAE (`dle.rae.es`) both put automated visitors behind a bot check, so link formats could not be confirmed automatically. The tile links to `https://dem.colmex.mx/Ver/<word>` and `https://dle.rae.es/<word>`. Check one by hand.
- Selection: each pass through the list is shuffled with a fixed seed (`palabras-mx-<pass number>`), counting days from `rotation_start` in `config/word-of-day.json`. No word repeats within a pass. Editing the list changes the order from that day on, which can cause an early repeat. The daily job writes yesterday through seven days ahead, so the tile is right even if a run is late.
- Original plan wording for reference: build a word list that lives in the repo (for example `data/palabras-mx.json`). Each entry: the word or phrase, part of speech, a short meaning in Spanish, an English gloss, an example sentence in Mexican Spanish, and a register note (everyday, colloquial, or vulgar).
- Pick the day's word from the date, in Los Angeles time, so it is the same all day and needs no fetch. Do not repeat a word until the list is used up.
- Draft a starting list of a few hundred entries that mixes Mexican-specific words with everyday vocabulary as used in Mexico. **This list is drafted by an AI and can contain errors.** Tell the owner so, make the file easy for him to correct, and check entries against the Diccionario del Español de México (`dem.colmex.mx`) where possible.
- Link each word to a dictionary lookup so the owner can verify it. Do not scrape dictionary sites to fill the list.
- Leave out slurs. Mark vulgar words clearly and add a config switch to exclude them.

## The Eastside definition (shared by sections 2 and 3)

The owner defines the Eastside as these eight neighborhoods. Keep them in one config file (for example `config/eastside.json`) that both restaurant sections read.

| Neighborhood | Starting ZIP codes |
|---|---|
| Silver Lake | 90026, 90039 |
| Echo Park | 90026 |
| Highland Park | 90042 |
| Eagle Rock | 90041 |
| Glassell Park | 90065 |
| Cypress Park | 90065 |
| Atwater Village | 90039 |
| Downtown LA | 90012, 90013, 90014, 90015, 90017, 90021, 90071 |

The ZIP codes are a starting list from general knowledge, not a verified mapping. Confirm them before use.

- ZIP codes do not follow neighborhood lines. Several of these ZIPs also cover areas the owner did not list (for example Chinatown, Westlake, Mount Washington, Elysian Valley), and the edges of Silver Lake fall into 90027 and 90029.
- Use ZIPs as a coarse first filter. If the results are too loose, refine by geocoding each address and testing it against neighborhood boundary polygons. The City of LA publishes boundary data on its open-data and GeoHub portals. Confirm which dataset matches these neighborhood names.
- The owner confirmed that Downtown sub-areas count as Downtown LA. Treat the Arts District, Little Tokyo, Chinatown, the Historic Core, the Fashion District, South Park, Bunker Hill, and the Financial District as Downtown.
- For matching article text, use the neighborhood names plus common variants ("DTLA", "Silverlake") and the Downtown sub-area names above.

## Data sources by section

### 1. Album release dates

**Tracked artists: two hand-edited files in the repo.** The owner wants album releases and live shows kept separate, so there are two lists that he edits himself:

- `config/album-artists.json` (example name): artists whose album releases he follows. Section 1 reads this.
- `config/live-artists.json` (example name): artists whose LA shows he wants to see. Section 5 reads this.

An artist can appear in one list or both. Never merge the lists or copy entries between them. The rules below apply to both files.

**Starting album list (33 artists, from the owner)**

| Artist | Note for matching |
|---|---|
| Freddie Gibbs | |
| The Alchemist | The owner wrote "Alchemist". The hip-hop producer. |
| Madlib | |
| Viagra Boys | |
| Ween | |
| Dean Ween | Also releases as The Dean Ween Group. Include both. |
| Waylon Jennings | Died in 2002. Only posthumous and archival releases will appear. |
| Willie Nelson | |
| Bob Dylan | Frequent archival sets (the Bootleg Series). |
| Grateful Dead | Disbanded. Very frequent archival live releases. |
| Sturgill Simpson | Releases recent albums as Johnny Blue Skies. |
| Johnny Blue Skies | Sturgill Simpson's alias. Keep as its own entry, as the owner listed it. |
| Earthless | |
| Natural Child | The Nashville band. |
| OutKast | Inactive. Reissues and anniversary editions only. |
| Prince | Died in 2016. Very common name, so confirm the match. Posthumous vault releases. |
| Harvey Sutherland | The Australian producer. |
| Boris | The Japanese band. Common name, so confirm the match. |
| Bill Frisell | Prolific, including many collaborations. |
| Kaytranada | |
| Death Grips | Added later by the owner, for both lists. |
| Sleaford Mods | Added later by the owner, for both lists. The English duo. |
| Danny Brown | |
| El-P | Also half of Run the Jewels. Solo releases are rare now. |
| Run the Jewels | |
| Juicy J | Prolific, including many mixtapes. |
| Project Pat | |
| DJ Paul | |
| Moistboyz | A Dean Ween side project. Little recent activity, so expect mostly archival releases. |
| Lil Wayne | Prolific, including mixtapes. |
| Denzel Curry | |
| Tyler, the Creator | The owner wrote "Tyler the Creator". |
| Kendrick Lamar | |

Collaborations matter for this list. Freddie Gibbs, The Alchemist, and Madlib often release joint albums credited to two artists, so match on any credited artist and show a joint album once.

**What counts as a release**

Several of these artists put out far more archival and live material than new studio albums, so the section needs a rule.

- **Confirmed by the owner:** include live albums and archival sets in the album list. Label each release by type so a new studio album still stands out.
- The remaining points are defaults the owner has seen but not explicitly confirmed:
- Include albums and EPs with MusicBrainz status "Official". Leave out singles, bootlegs, and promotional releases.
- Include compilations, labeled by type.
- Include mixtapes, labeled as such. Several artists on this list release them often, and MusicBrainz records them as a release type of their own.
- Leave out plain reissues and remasters of an album already released, unless it is a new release group in MusicBrainz (for example an expanded box set).
- Show upcoming releases plus anything released in the last 60 days. Keep the number of days in config.
- Add an optional per-artist setting in the file to limit an artist to studio albums only, in case one artist floods the list.

- Keep the file simple enough to edit in GitHub's web editor from a phone: one entry per artist, with the name required and everything else optional.
- Do not make the owner look up IDs. Resolve each name to a MusicBrainz ID in the fetch job and store the result in a separate generated file, so the hand-edited file stays clean.
- When a name matches more than one artist, do not guess. List the ambiguous names in the job output and let the owner add a disambiguating ID or note to that entry.
- Validate the file at the start of each run and fail with a clear message if it is malformed, keeping the last good data.

**How it's built (November 28, 2026)**

- `config/album-artists.json` holds the 33 artists. Optional fields: `also` (other names, e.g. The Dean Ween Group), `hint`, `mbid`, `studio_only`, `note`. `lookback_days` (60) is at the top of the file.
- **Resolving names without guessing** (`fetchers/musicbrainz.py`): an artist search, then only exact name matches (compared on letters and digits, so "El‐P" matches "El-P"). One match resolves. With several, the entry's `hint` must leave exactly one; hint words are matched against MusicBrainz's description, type, country, area and life-span years. Otherwise the name is reported and not tracked. Hints were taken from the owner's notes above: The Alchemist ("hip hop producer"), Natural Child ("Nashville"), Prince ("2016"), Harvey Sutherland ("Australia"), Boris ("Japanese"). Results are cached in `data/album_artist_ids.json`; only unresolved names are retried.
- **Not yet matched (first run):** Danny Brown (a US rapper, a US R&B singer, a band member and an engineer share the name), Juicy J (the rapper and a "4/22 Compilation Alias"), DJ Paul (the Three 6 Mafia DJ and three others). Each needs a `hint` or `mbid` from the owner. The page lists them under the section.
- **Finding releases:** one release-group search per artist, `arid:<mbid> AND firstreleasedate:[<today − 60 days> TO 2100-12-31]`. The search matches any credited artist, so joint albums are found from either side and de-duplicated by release-group ID. A partial date ("2026") is kept if the latest day it could mean is inside the window; the page shows it as given.
- **Kept:** primary type Album or EP; at least one release with status Official (drops bootleg-only, promo-only, withdrawn and cancelled groups); secondary types labeled ("Live album", "Compilation", "Mixtape", "Live compilation"…), and Interview, Audiobook, Audio drama, Spokenword and Field recording dropped. Studio albums (no secondary type) are highlighted on the page.
- **Manual entries** in `config/manual-releases.json` win over MusicBrainz. When MusicBrainz has the same title by the same artist, the job says so, so the entry can be removed.
- **Page:** two lists, Upcoming and Last 60 days. An artist with four or more non-studio releases in a list (Grateful Dead's archival series, for example) collapses into one expandable row, so studio albums stay visible without dropping any releases.
- **Run time:** the first run took about five minutes because MusicBrainz was slow to answer; later runs skip name resolution. The daily workflow gives the step 20 minutes.

**Use MusicBrainz as the primary source.**

- API root: `https://musicbrainz.org/ws/2/` (add `fmt=json` for JSON)
- No API key needed.
- Hard limit of 1 request per second per IP. Throttle every call and back off on HTTP 503.
- Send a meaningful `User-Agent` header on every request, for example `InterestsDashboard/0.1 ( contact-email )`.
- Look albums up as **release groups** and read `first-release-date`. That gives the original release date rather than a reissue's.
- Dates can be partial (`YYYY` or `YYYY-MM`). Store them as strings and display them at the precision given. Do not pad them into full dates.
- Cache results. Release dates for existing albums do not change, so look each album up once and re-check only upcoming or incomplete entries.
- The data is community-edited. New announcements can lag by a few days, and obscure releases may have only a year.

**Manual overrides for upcoming albums.** Keep a small hand-edited file (for example `data/manual-releases.json`) for albums announced but not yet in MusicBrainz. Manual entries take priority over fetched data until MusicBrainz catches up.

### 2. Date night restaurant of the week

This is a selection feature more than a data feed. No source publishes "date night pick of the week", so the dashboard has to choose.

**The owner's criteria**

- The pick must be in one of the eight Eastside neighborhoods above.
- Distance matters. Prefer places closer to the owner's home location. Straight-line distance from coordinates is enough to start. Do not add a routing API without asking.
- The site is public, so handle distance privately. Read the home location from a GitHub Actions secret, use it only inside the weekly selection job, and never write it, any computed distance, or a distance-ordered list to the repo or the published data. The page shows the pick's neighborhood, not how far it is.
- New and proven restaurants are both welcome. Aim for a mix over time rather than only one kind.
- Price: two dollar signs and up (`$$`, `$$$`, `$$$$`). Never pick a `$` place.
- Cuisine: no limits.

**Starting candidates**

The owner named two restaurants to seed the list. Both are inside his Eastside.

| Restaurant | Address | Neighborhood | Price | Tag |
|---|---|---|---|---|
| Bavel | 500 Mateo St, 90013 | Downtown LA (Arts District) | `$$$` | proven |
| Wife and the Somm | 3416 Verdugo Rd, 90065 | Glassell Park | `$$` | proven |

Addresses and prices come from public listings checked in November 2026. The "proven" tags are an assumption because both have been open for years, so let the owner change them. Both take reservations through OpenTable, so add their booking links.

With only two candidates the weekly pick will alternate between them. Say so on the page or in the job output until the list grows, rather than hiding it.

**How it works**

- **Candidate pool:** a hand-kept config file of restaurants the owner wants to try (for example `config/date-night-candidates.json`), plus new openings from section 3 added as suggestions for the owner to approve. Tag each candidate `new` or `proven`.
- **Selection:** pick one per week and store the pick with its week, so the page shows the same restaurant all week. Do not re-pick on page load. Weight toward closer candidates, alternate between new and proven where the pool allows, and do not repeat a restaurant until the pool is exhausted. Keep a history file.
- **No Google Places.** The owner declined to set up a Google Cloud account with a payment card, so there is no automatic lookup of hours, price level, or rating. The pick shows only what the candidates file holds.
  - Each candidate entry: name, neighborhood, street address, price tier (`$$` to `$$$$`), the `new` or `proven` tag, and optional fields the owner can fill in by hand (website or booking link, cuisine, a short note).
  - Price tier is entered by hand because nothing looks it up. A suggestion from section 3 cannot become a candidate until the owner approves it and gives it a price tier.
  - Map link: build a Google Maps search link from the name and address. That is a plain URL and needs no key or account.
  - Coordinates for the distance weighting: geocode each candidate's address once in the job with a free service that needs no account, and cache the result in a generated file. The US Census Geocoder is the first one to try. Nominatim (OpenStreetMap) is the fallback, within its one-request-per-second policy. Confirm the terms of whichever is used.
  - If an address will not geocode, fall back to the center of its neighborhood and note it in the job output.
  - Do not add any service that needs payment details on file without asking the owner first.
- **Reservations:** Resy and OpenTable have no public API. Link out to the booking page. Do not try to fetch availability.

### 3. New restaurants on the Eastside of LA

Filter everything in this section to the eight neighborhoods above.

Two complementary sources:

- **Editorial RSS feeds (primary).** Food publications cover openings worth knowing about. Parse the feeds, keep items about openings, and match them against the Eastside neighborhood names. Show headline, source, date, and link.
  - Eater LA has published a feed at `https://la.eater.com/rss/index.xml`. Confirm it is still live.
  - Check whether The Infatuation, LAist, and the LA Times food section offer feeds. If a publication has no feed, do not scrape its pages. Link to its openings guide as a static reference instead.
  - Neighborhood matching on article text is fuzzy. Expect misses, and show unmatched opening stories in a collapsed "other LA openings" list rather than dropping them.
- **City of Los Angeles open data (secondary).** The "Listing of Active Businesses" dataset on `data.lacity.org` (dataset ID `6rrh-rzua`) is a free Socrata API with business name, address, ZIP, NAICS code, council district, and location start date.
  - Endpoint: `https://data.lacity.org/resource/6rrh-rzua.json` with SoQL filters. Confirm column names from the dataset metadata before writing queries.
  - Filter to NAICS codes starting with `722` (food services and drinking places), the Eastside ZIP codes, and a recent start date.
  - Limits to design around: the data refreshes about monthly; a registration date is not an opening date and can lead it by months; results include food businesses that are not sit-down restaurants; and some rows have missing or bad dates.
  - All eight neighborhoods are inside the City of LA, so the dataset covers them.
  - Label this list "newly registered" on the page, not "now open".

### 4. Comedy and wrestling in LA

The owner wants shows at these six venues, plus one weekly show at a seventh. Keep them in a config file (for example `config/comedy-venues.json`).

| Venue | Address | Ticketing lead (unverified) |
|---|---|---|
| The Comedy Store | 8433 Sunset Blvd, West Hollywood | Sells through its own site calendar |
| Hollywood Improv | 8162 Melrose Ave | Sells through improv.com; listings have also appeared on TicketWeb |
| Laugh Factory (Hollywood) | 8001 Sunset Blvd | Has an Eventbrite organizer page |
| Dynasty Typewriter at The Hayworth | 2511 Wilshire Blvd | Not identified |
| The Elysian Theater | 1944 Riverside Dr | Sells through its own site |
| Lyric Hyperion | 2106 Hyperion Ave | Own site (lyrichyperion.com); some shows on Eventbrite |
| Club Tee Gee (one show only) | 3210 Glendale Blvd, Atwater Village | The owner wants only the weekly Thursday comedy show here, "Peacock: A Comedy Show". It has been listed on Eventbrite, with doors at 7:30pm and the show at 8pm. |

Club Tee Gee is a music venue covered in section 5. In this section, include only its Thursday comedy show and ignore its other events. If no feed exists for the show, enter it once as a repeating weekly entry with a link to its ticket page, and show the lineup only when a source provides it.

**This is the hardest section.** These are independent clubs that mostly sell through their own sites. None was confirmed to appear in the Ticketmaster Discovery API, so do not assume one API covers them. The ticketing leads above come from search results, not from inspecting the sites.

**Step 1: audit each venue before writing any fetcher.** For each one, check in this order and record the result in the venues config:

1. An official calendar feed (iCal or RSS) on the venue's own site
2. A ticketing-platform API that lists the venue's events (for example Eventbrite's API by organizer or venue, where its terms allow)
3. Whether the venue's events appear in the Ticketmaster Discovery API (search by venue name; TicketWeb is a Ticketmaster company, so test the Improv there)
4. Structured event data embedded in the calendar page (schema.org `Event` JSON-LD)

**Step 2: build fetchers only for venues with option 1, 2, or 3.** Option 4 means fetching the venue's page, which counts as scraping. Report what the audit found and ask the owner before using it, and check the site's robots.txt and terms first.

**Step 3: fall back to a link.** For any venue with nothing usable, show a card with a link to its calendar. A partly automated section is acceptable.

Other notes:

- Do not use resale marketplaces (SeatGeek, Vivid Seats, and similar) as a data source. Their listings are incomplete for these venues and show resale prices.
- Ticketmaster Discovery API details, if the audit finds it useful: free key from `developer.ticketmaster.com`, base URL `https://app.ticketmaster.com/discovery/v2/`, default quota 5,000 calls per day at 5 requests per second, paging cap of `size × page` under 1,000. Read its terms on caching and display before storing results.
- Do not add a general "other LA comedy" list. The owner has not asked for one, and he wants the page kept short. It remains an option if he asks later.

**Tracked comedians**

The owner wants to follow specific comedians, the way he follows specific artists.

- **Starting list: empty.** The owner will add comedians himself later. Create the file with a short commented example of the format, and make the comedy section work normally with no names in it.
- **List:** one hand-edited file in the repo (for example `config/comedians.json`), names only, following the same rules as the artist files in section 1: easy to edit in GitHub's web editor, validated at the start of each run, and no guessing when a name is ambiguous.
- **Highlight at his venues:** when a tracked comedian appears in the lineup of a show at one of the owner's venues, mark that show in the two-week list. This depends on the venue source providing performer names. Where a source gives only a show title, match on the title and do not claim a lineup.
- **Their other shows:** show a tracked comedian's headline shows anywhere in Greater LA (Los Angeles County, as defined in section 5) as soon as they are announced, in a short list of their own, exempt from the two-week window. Ticketmaster's Discovery API, searched by performer, is the first source to try, since touring comedians often play theaters it sells.
- **Matching:** compare normalized names exactly. Do not use loose matching that could confuse two performers with similar names.
- **Limits to tell the owner about:** club lineups are often posted only days ahead and change late, drop-in sets are unannounced, and many sources list a show by title without the full lineup. Expect this to catch fewer shows than the artist list does.
- Normalize every event to: title, performers, venue, start time, price range if given, ticket link, source.
- **Window: the next two weeks.** The owner wants the list to show only shows in the next 14 days. Keep the number of days in config, and apply it when building the page data so the fetchers can still store more.

**Game Changer Wrestling in Los Angeles**

The owner asked for wrestling to live inside this section, not as a section of its own. Show it as a second list under the comedy list, with its own subheading on the page.

The owner wants announcements of Game Changer Wrestling (GCW) shows in Los Angeles. GCW is an independent wrestling promotion based in New Jersey that tours widely and runs Los Angeles shows several times a year, usually at the Ukrainian Culture Center, 4315 Melrose Ave.

Show two things: a list of announced upcoming LA dates, and recent headlines about those shows (new dates, on-sale times, announced matches).

**Rules for this section**

- Show an LA date as soon as it is announced, however far ahead. The two-week window used for the comedy list and for live music does not apply to wrestling. This is a default that fits "announcements", not something the owner stated.
- "Los Angeles" means Greater LA, defined as Los Angeles County in section 5.
- GCW runs dozens of shows a year across the US and abroad. Filter strictly to LA and drop the rest.
- For each date show: event name, date and time, venue, ticket link, on-sale date if known, and where it streams if the source says.

**Sources to try, in order**

1. **Ticketing.** Which platform GCW currently uses for Los Angeles tickets was not confirmed. An earlier LA show was sold through Eventbrite. Find the current ticket link from GCW's own event pages, then check whether that platform has a feed or API. Also test the Ticketmaster Discovery API by venue and keyword, in case the shows appear there. Quota and base URL are in the comedy notes above.
   - The venue's own site (`ukrainianculturecenterla.com`) has an events calendar. Check whether it lists GCW shows and offers a calendar export.
2. **TheSportsDB.** It lists GCW as a league (ID `4611`) with upcoming events and has a free API tier. Check that its events carry a city or venue, since the LA filter depends on that. It is community-maintained, so expect gaps and delays.
3. **SoCal Uncensored** (`socaluncensored.com`). A Southern California wrestling site that posts event listings for GCW's LA shows. Check for an RSS feed or calendar export. Do not fetch its pages if it has neither.
4. **Wrestling news feeds.** Sites such as PWInsider, F4W Online, and POST Wrestling report GCW announcements and may offer RSS, including per-tag feeds. Filter items to those mentioning both GCW and Los Angeles, and show headline, source, date, and link only.
5. **Hand-edited backstop.** Support the same manual shows file used in section 5, since GCW announces first on its own social accounts, which are off limits for scraping.

**Limits to tell the owner about**

- GCW announces dates and matches on social media before anything reaches a ticketing feed or a news site, so the dashboard will usually trail the announcement by hours or days.
- Cards change often and matches are added up to show day. Show match announcements as news headlines, not as a confirmed card.
- Cagematch, the main wrestling event database, has no public API. Do not scrape it. A static link to GCW's page there is fine.

**Not included**

- LA Fights, GCW's California sister promotion. The owner says it appears dormant and does not want it.
- GCW shows outside Los Angeles County.
- Other wrestling promotions, unless the owner asks.

### 5. Live music

One date-sorted list of upcoming shows, built from three parts. Label each show with why it appears (venue, wine bar, or tracked artist).

**Part A: venues the owner follows**

| Venue | Address | Ticketing lead (unverified) |
|---|---|---|
| Lodge Room | 104 N Avenue 56, Highland Park | At least one show listed Ticketmaster as the official seller, so test the Ticketmaster Discovery API by venue first |
| Gold-Diggers | 5632 Santa Monica Blvd, East Hollywood | Sells through DICE |

Run the same venue audit as section 4 (official feed, then ticketing-platform API, then Ticketmaster, then embedded event data) and follow the same rules: build a fetcher only where a feed or API exists, ask the owner before fetching a venue's page, and fall back to a link card.

**Part B: wine bars and small rooms with live music**

The owner named four small venues. Two are wine bars, one is a neighborhood bar, and one is a brewery. Keep them in the same venues config as Part A.

| Venue | Address | Neighborhood | What was found (unverified) |
|---|---|---|---|
| Nico's | 3111 Glendale Blvd #2, 90039 | Atwater Village | Wine shop and bar with a small theater. Programs stand-up, live music, film, and storytelling through the week, so filter to music. |
| Club Tee Gee | 3210 Glendale Blvd, 90039 | Atwater Village | Bar and music venue. Its shows appear on concert-listing services including JamBase, so test the JamBase API by venue. Its weekly Thursday comedy show is tracked in section 4, so leave comedy out of this section. |
| Justine's Wine Bar | 2029 Blake Ave #102, 90039 | Frogtown (Elysian Valley) | Wine bar with vegan Italian food. No music schedule was found, so confirm with the owner what he wants tracked here. |
| Solarc Brewing | 3505 Eagle Rock Blvd, 90065 | Glassell Park | Brewery and natural wine bar with live improvised music most nights. Events appear on third-party listing sites. Check its own site (solarcbrewing.com) for a calendar or feed. |

Notes for these four:

- Expect little or no machine-readable data. Small bars rarely sell tickets, and many announce music only on Instagram, which is off limits for scraping.
- Audit each one anyway. A bar that uses a ticketing or reservations platform may expose events.
- For the rest, show a link card, and support a hand-edited file (for example `data/manual-shows.json`) so the owner can add nights he hears about. Recurring nights ("jazz every Thursday") can be entered once as a repeating entry.

**Part C: shows by artists the owner tracks**

Upcoming shows by specific artists, at any venue in Greater Los Angeles.

- **Area:** the owner chose Greater LA, giving Pasadena, Long Beach, and Inglewood as examples. Treat that as Los Angeles County. Leave out Orange County, Ventura County, the Inland Empire, and anything farther.
- Ticketmaster's Los Angeles market is larger than the county, so filter its results by venue city or coordinates after fetching. Keep the area definition in config so the owner can widen it later.
- One entry, Despacio, is exempt from the area rule. See the notes under "No festivals".

- **Artist list:** the live-shows file described in section 1 (for example `config/live-artists.json`), which is separate from the album list. Resolve its names to MusicBrainz IDs the same way and use the IDs to match artists across sources.

**Starting live-shows list (45 entries, from the owner)**

The owner asked for the album list minus acts that no longer perform, plus four additions.

| Artist | Note for matching |
|---|---|
| Freddie Gibbs | |
| The Alchemist | The hip-hop producer. Often appears as a DJ or guest, so match headline billing only. |
| Madlib | Often billed for DJ sets. |
| Viagra Boys | |
| Ween | |
| Dean Ween | Usually tours as The Dean Ween Group. Include both names. |
| Willie Nelson | Often headlines touring festival-style bills. Apply the no-festivals rule, and flag these rather than guessing. |
| Bob Dylan | |
| Sturgill Simpson | Has toured under both names. Show a date once. |
| Johnny Blue Skies | Sturgill Simpson's alias. |
| Earthless | |
| Natural Child | The Nashville band. |
| Harvey Sutherland | The Australian producer. |
| Boris | The Japanese band. Common name, so confirm the match. |
| Bill Frisell | Plays in many line-ups (trios, duos, guest spots). Include shows billed under his name. |
| Kaytranada | |
| King Gizzard & the Lizard Wizard | Added for live shows only. |
| Fuzz | Added for live shows only. The California rock trio. Very common word, so confirm the match by ID. |
| Soulwax | Added for live shows only. Its members also perform as 2manydjs and as part of Despacio, which the owner tracks as separate entries below. |
| Surprise Chef | Added for live shows only. The Australian instrumental band. |
| OutKast | Inactive. The owner wants it tracked in case of a reunion, so expect no results for now. |
| Dead & Company | Added at the owner's request as the Grateful Dead's related touring act. |
| 2manydjs | The Soulwax members' DJ act. Mostly club nights, which are often sold through platforms Ticketmaster does not cover, so expect gaps. |
| Despacio | A club night and sound system run by James Murphy and 2manydjs, not a conventional artist. Sources may list it as an event title with no artist entry, so match on event title as well as performer. It often appears inside festivals. The owner made Despacio the one exception to the no-festivals rule, so show a Despacio appearance even when it is part of a festival, as "Despacio at [festival name]". Do not show the rest of that festival. The owner also wants Despacio shown wherever it plays, anywhere in the world, so the Greater LA area rule does not apply to this entry. Show the city and country with each date. |
| Death Grips | Added for live shows. Activity has been uncertain, so expect few or no results. |
| Sleaford Mods | Added for live shows. The English duo. |
| Thundercat | |
| Daniel Donato | Tours as Daniel Donato's Cosmic Country. Include both names. |
| Grateful Shred | The Los Angeles Grateful Dead tribute band. |
| LA Dead Night | Not an artist. A recurring Grateful Dead night, currently at Old Towne Pub, 22 E Holly St, Pasadena. Match on event title and venue. No feed was found, so expect to enter it by hand as a repeating entry, and include the pub in the venue audit. It may change venues, so do not tie it to the pub permanently. |
| Tommy Wright III | |
| Danny Brown | |
| Juicy J | |
| Three 6 Mafia | The owner wrote "Three Six Mafia". |
| Project Pat | |
| El-P | Usually performs as Run the Jewels. |
| Run the Jewels | |
| Blake Mills | Often appears as a guest or collaborator. Include shows billed under his name. |
| Duane Betts | Also tours with band names built on his own, such as Duane Betts & Palmetto Motel. |
| Lukas Nelson | Earlier billed as Lukas Nelson & Promise of the Real. Include both names. |
| Grahame Lesh | Often billed as Grahame Lesh & Friends. |
| Four Tet | Mostly DJ and club sets, often sold through platforms Ticketmaster does not cover, so expect gaps. |
| Theo Parrish | Mostly DJ and club sets. Expect gaps. |
| Floating Points | DJ sets and live shows. Expect gaps for club nights. |
| Pentagram | The American doom metal band. Several unrelated bands share the name, so confirm the match by ID. |

That makes 45 entries. Left out on purpose because they no longer perform: Waylon Jennings, Prince, and Grateful Dead.

An artist with no upcoming shows simply shows nothing. Do not display "no shows found" rows for each one.
- **Ticketmaster Discovery API (free, start here).** Search events by artist (attraction) within the Los Angeles market. It covers shows Ticketmaster sells, so small-room shows on other platforms will be missing. Quota and base URL are in section 4.
- **JamBase Data API (broader, may cost money).** It combines Ticketmaster with dozens of other ticketing and venue sources, supports lookups by external IDs such as MusicBrainz, and has an `eventType=concert` filter. It offers a trial and paid plans. Check current pricing and ask the owner before subscribing.
- **Not available:** the Bandsintown API is limited to artists and their representatives, and Songkick is reported to have stopped issuing keys for hobby projects.

**No festivals**

The owner does not want festivals such as Coachella or Stagecoach in this list.

- With JamBase, request `eventType=concert`.
- With Ticketmaster, drop events classified as festivals, and drop anything matching a blocklist kept in config. Start the blocklist with Coachella and Stagecoach.
- Classification is not always reliable. Also flag multi-day events and events with very large lineups for the blocklist rather than showing them.
- Default, not confirmed by the owner: small one-day local festivals are excluded too.
- **One exception: Despacio.** The owner wants Despacio shown even when it appears at a festival. Apply the exception to Despacio only, never to other tracked artists on the same bill.
- **Despacio is also exempt from the area rule.** The owner wants every Despacio date shown, wherever in the world it is and whether or not it is part of a festival. Build both exemptions as per-artist settings in the live-shows file (for example `any_location` and `allow_festivals`), set only on Despacio, so the general rules stay intact for everyone else.
- Worldwide Despacio dates will be the hardest thing on this page to catch automatically. Its events are rare, often sold through platforms with no public feed, and may be listed by event title only. Search every available source without the location filter for this one entry, check whether Despacio has an official site or feed with dates, and rely on the hand-edited shows file as the backstop. Tell the owner plainly if no source covers it.

**Other notes**

- **Window: the next two weeks.** The owner wants this list to show only shows in the next 14 days, the same as comedy. Keep the number of days in config, separately from the comedy setting.
- **Exception for tracked artists (Part C).** The two-week window applies to Parts A and B only. Show a tracked artist's Greater LA show as soon as it is announced, however far ahead, in its own short list above or beside the two-week list. The owner chose this so he sees shows before they sell out.
  - Sort that list by show date and mark shows newly added since the last run, so a fresh announcement stands out.
  - A show inside the two-week window that is also by a tracked artist appears once, in the tracked-artist list.
  - Show on-sale status or date if the source provides it. Do not guess it.
- The same show can arrive from more than one source. De-duplicate on date, venue, and headliner.
- Normalize every show to: headliner, support acts, venue, neighborhood, start time, price range if given, ticket link, source, and reason shown.
- Do not use resale marketplaces, for the same reasons as section 4.

### 6. New films and documentaries

The owner wants to track new films and documentaries by following directors and production studios. Letterboxd was considered first and ruled out as a data source: its API is available by request only, and Letterboxd itself points developers who need general film data to TMDB.

**Source: TMDB (The Movie Database) API**

- Free for non-commercial use with attribution. A personal dashboard with no ads or revenue qualifies. The owner needs a free TMDB account to get a key. Confirm that no payment details are required before asking him to sign up.
- Store the key as a GitHub Actions secret and call TMDB only from the fetch job.
- Rate limits are generous (on the order of 40 requests per second per IP). A daily run for a few dozen names is far below that. Back off on HTTP 429 anyway.
- **Attribution is required on the page:** an approved TMDB logo in a credits area and the notice "This product uses the TMDB API but is not endorsed or certified by TMDB." Read the current API terms before publishing.

**Lists: two hand-edited files in the repo**

- `config/film-directors.json` (example name): directors the owner follows.
- `config/film-studios.json` (example name): production studios the owner follows.
- Both follow the rules for the artist files in section 1: names only, easy to edit in GitHub's web editor, validated at the start of each run, and no guessing when a name is ambiguous.
- Resolve each name to a TMDB person ID or company ID in the fetch job and cache the result in a generated file.
- The studio list starts empty until the owner supplies names. The section must work with either list empty.

**Starting director list (5, from the owner)**

| Director | Note for matching |
|---|---|
| Werner Herzog | Prolific in both documentaries and narrative features. |
| Errol Morris | Mostly documentaries, including series. Series are left out unless the owner asks. |
| Diego Osorno | The Mexican journalist and documentary director, usually credited as Diego Enrique Osorno. Confirm the match. His films may have only a Mexican release listed, so show that date and label the country when no US date exists. |
| Quentin Tarantino | |
| David Fincher | Also directs series, which are left out unless the owner asks. |

**How to fetch**

- **Directors:** get each person's movie credits and keep the entries where their crew job is Director. Ask the owner before widening this to producer or writer credits.
- **Studios:** use the discover endpoint filtered by company ID and release date.
- **Release dates:** use TMDB's per-country release dates for the United States, which distinguish premiere, limited theatrical, theatrical, digital, physical, and TV releases. Show the type next to the date. A festival premiere is not a general release.
- **Documentaries:** TMDB marks them with the Documentary genre (ID `99`). Label them on the page so the owner can tell them from narrative features.
- A film that matches both a tracked director and a tracked studio appears once, showing both reasons.

**What to show (defaults, not confirmed by the owner)**

- Upcoming films with an announced US release date, plus films released in the last 60 days. Keep the number of days in config.
- Films announced with no date yet, in a separate short "announced" list, since directors' next projects are often known long before a date is set.
- Feature films and feature documentaries. Leave out shorts, music videos, and TV episodes unless the owner asks.
- For each film: title, director, studio, release date and type, a documentary label where it applies, and a link out.
- No poster images by default, to keep the page fast. If posters are added later, use TMDB's image service with the required credit.

**Limits to tell the owner about**

- TMDB's company data covers production companies. It does not reliably record distributors. A studio that only distributes a film, without producing it, may not be credited, so those films can be missed. This matters for companies known mainly as distributors. Offer the hand-edited backstop below for those.
- TMDB is community-edited. Release dates for small films and documentaries are often missing, late, or wrong, and limited releases may list only a festival date.
- Unannounced and early-stage projects are often absent or incomplete.

**Other notes**

- Support a hand-edited file (for example `data/manual-films.json`) for films the owner hears about before TMDB has them.
- Link each film to its Letterboxd page as a convenience. Letterboxd has supported links built from a TMDB ID (`https://letterboxd.com/tmdb/<id>`). Confirm that still works. This is a plain link and uses no Letterboxd data.
- If the owner has a Letterboxd account, his own diary has had a public RSS feed. Showing his recent watches is a possible later addition. Do not build it without asking.

## Sources ruled out

- **Rate Your Music.** No public API (still unreleased as of August 2026) and the site blocks automated visitors. Do not scrape it.
- **Instagram and other social pages.** Automated collection breaks Instagram's terms and can get the account restricted. The data is also unstructured (captions and images). Do not build a scraper for it.
- **Artist websites.** Every site is laid out differently, so they are too fragile to fetch automatically. Use them only as a manual reference for the overrides file.
- **Yelp API.** Paid only after a 30-day trial, with plans starting around $229 per month. Too expensive for a personal dashboard.
- **Resy and OpenTable.** No public API. Link out only.
- **Google Places API.** Needs a Google Cloud account with a payment card on file, which the owner declined.
- **Ticket resale marketplaces.** Incomplete and priced at resale. See section 4.
- **Surfline.** No official public API. Link out only.
- **Bandsintown API.** Access is limited to artists and their representatives.
- **Songkick API.** Reported to no longer issue keys for hobby projects.
- **Cagematch.** No public API. Link out only.
- **Letterboxd API.** Available by request only, and not intended for general film data. Do not scrape the site. Link out only.

## Sports section

The owner had a sports section before this plan was written and chose to keep it (November 28, 2026). It sits below the top tiles and above the six sections.

- Teams: Kansas Jayhawks men's basketball, Kansas City Chiefs, Los Angeles Dodgers. Kept in `config/teams.json`.
- Each team shows its overall record (and standing), the next three games with day, date, and time in Los Angeles time, and an expander with the full schedule including results.
- Teams are laid out side by side, wrapping to one column on narrow screens. The owner asked for this layout.
- **Source:** ESPN's public site API (`site.api.espn.com/apis/site/v2/sports/<sport>/<league>/teams/<id>/schedule`, plus `?seasontype=3` for the postseason). No key. It is undocumented and has no published terms, which the owner accepted. If it breaks, look for an official league feed rather than scraping.
- **Fetched hourly** in the hourly workflow. The page no longer calls ESPN. Live scores are not shown, because hourly data would make them misleading; a game in progress shows "In progress".
- ESPN gives games without a set time a placeholder of midnight Eastern with `timeValid: false`. Show the date in Eastern and "Time TBD".
- In the offseason the default schedule returns next season's games, and the record is last season's final record. Label it that way.

## Possible later addition: announcement watcher

The owner is considering Meta's Muse agent to watch a handful of artists' Instagram accounts for album announcements. This is untested. If it is used, it runs outside this codebase and only feeds the manual overrides file. Do not add code that depends on it.

## Open questions for the owner

The owner answered the main questions on November 28, 2026. These are open. New questions that come up during the build go here.

- **Films:** which production studios go in the starting list?

## Defaults set without asking the owner

These were chosen to keep things moving. Each is easy to change, so build them as config settings and mention them to the owner when the relevant section is first shown.

- **Surf tile:** shows today plus the next two days.
- **Album releases:** no singles, no plain reissues, and a look-back of 60 days.
- **Festivals:** small one-day local festivals are excluded along with the big ones.
- **Justine's Wine Bar:** starts as a link card with hand-entered nights, because no music schedule was found.
- **Comedy:** no general "other LA comedy" list.
- **Stack:** plain HTML, CSS, and JavaScript for the page, with Python fetch scripts. Confirmed by the owner on November 28, 2026.
- **Beaufort wind labels:** off.
- **Films:** upcoming releases plus the last 60 days, US release dates, director credits only, no posters.
- **Top tiles:** order is weather, S&P 500, word of the day, sailing, surfing.
- **Album releases:** mixtapes are included and labeled.
- **Word of the day:** vulgar Mexican Spanish words are included but marked, with a switch to turn them off.

## Working agreements

- Ask before adding a new data source. State whether it has an API or feed, its rate limits, its cost, and its terms on automated access.
- Build one piece end to end (fetch, store, display) before starting the next. Suggested order: the three conditions tiles, starting with Los Angeles weather (free APIs, no keys, quick to verify), the word of the day tile, the S&P 500 widget, album release dates, live music by tracked artist (same lookup code, separate artist file), new restaurants, date night (depends on new restaurants), then one venue audit covering both the comedy clubs and the live music venues, the wrestling list inside section 4 (it reuses the Ticketmaster and news-feed code built earlier), and the films section once the owner has a TMDB key and has supplied names.
- Design for both a desktop browser (it is the owner's homepage) and a phone screen.
