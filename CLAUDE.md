# Interests Dashboard

A personal dashboard for its owner's interests: one page he reopens to see current information for each interest. He is based in Los Angeles, and most sections are LA-specific. It's his browser homepage, and he also opens it on a phone.

"The owner" means the person the dashboard is for. This file sits in a public repository, so it does not name him.

## How to use this file

- **This file is the current state**: what's on the page, how it runs, and the rules. Read it before proposing or changing anything.
- **[HISTORY.md](HISTORY.md) is the record** of how it got here: research, restaurant sweeps, source and terms checks, first-run results, and decisions that were later changed. Read the relevant part before reopening a decision or re-researching a source.
- **Keeping them apart:** when something changes, rewrite the statement here in place (don't add a dated note beside the old one), and add a dated entry at the top of HISTORY.md saying what changed and why. A date belongs here only when it's a fact someone will act on (an expiry, a trial's end).
- [MUSE.md](MUSE.md) is the guide for the owner's other agent (see "Muse"). [README.md](README.md) is the short technical overview, with account and key instructions.

## Rules that don't bend

1. **Everything published is public.** The site, the repository, config, data, commit messages, pull requests and issues can be read by anyone. Never write the owner's name, email, employer, home location (or distances from it), calendar or plans, or anything about his own Instagram activity. API `User-Agent` headers use a generic contact (`UA_CONTACT` secret, else the repo URL).
2. **The page never fetches third-party sites.** It reads only the JSON files in `data/`. Opening it makes no outside requests: no widgets, no web fonts (system fonts only), no image hosts.
3. **APIs and feeds first, page reads last.** Ask the owner before adding any source or reading any site's pages. State whether it has an API or feed, its limits, its cost, and what its robots.txt and terms say about automated access.
4. **Never get around a block.** If a site's firewall or bot check refuses the job's requests, stop and fall back to a link. Don't change the client to slip past it.
5. **Nothing may cost money, and no card goes on file** without the owner doing it himself. Don't add a service that needs payment details.
6. **Secrets stay out of the repo.** Keys and tokens are GitHub Actions secrets or live in the owner's own accounts. He creates accounts and tokens and pastes them himself.
7. **Never scrape Instagram or other social pages, and never use ticket resale marketplaces** as a source.
8. **The owner's choices live in `config/`, not code.** Config files are hand-edited (sometimes from a phone, in GitHub's web editor): keep them simple, validate them at the start of each run, and fail with a clear message while keeping the last good data.
9. **Don't guess when a name is ambiguous** (artists, venues). Report it and let the owner add a hint or an ID.

## The page

Top to bottom (the owner set this layout; below 700 px wide each row stacks, left one first):

| Position | Heading on the page | What it is |
|---|---|---|
| Top row, two compact tiles | Downtown LA weather; Word of the day | Glanceable; each expands for detail |
| Under the tiles | Neighborhood buttons (no heading) | One button per Eastside neighborhood; narrows the four sections below it (see "Neighborhood filter") |
| Row 1, left | **Restaurants** | Three Eastside date-night picks a week (code and data call it `date_night`) |
| Row 1, right | **Before/After Dinner** | Evening drop-in options for the next seven nights (code calls it `tonight`) |
| Row 2, left (under Restaurants) | **Quick Bites** | Three casual Eastside counter spots a week, with a food search box (code and data call it `quick_bites`) |
| Row 2, right (under Before/After Dinner) | **Drinks** | Three Eastside bar picks a week, with four type buttons (code and data call it `drinks`) |
| Row 3, left | **Movies** | The next week at four repertory cinemas (code calls it `repertory`) |
| Row 3, right | **Comedy** | The next week of comedy |
| Row 4, left | **My Picks** | Every upcoming show by a tracked artist (the "Live music" section below covers this and the next) |
| Row 4, right | **Live Music** | Other concerts at the owner's venues this week (headed "Who else is playing this week" until December 8, 2026) |
| Footer | Credits | Required source credits, plus a courtesy credit to 19hz.info |

- **Nothing heads the page:** no title and no date (the owner's choice: every laptop shows the date). The page's heading, "Interests Dashboard", is in the markup for screen readers only. A line at the very top ("Data check: …") appears only when the daily health check finds a problem.
- Lists show three rows with the rest behind an expander ("N more this week"), except Before/After Dinner, which is fitted to the height of the Restaurants cards beside it.
- **As little supporting text as possible** (the owner's rule): the page is for seeing what's on this week and soon, so it carries no "Updated" times, no "Week of" or "Next 7 days" labels, no lines explaining how picks or Refresh work, no counts of the lists, and no lines of links to sources' own calendars. Text under a list appears only when it says something the rows can't: a failed update (with its last good data and when that was read), a weather reading over three hours old, nothing matching a filter, or Refresh coming round again. The credits that sources' terms require stay. **Don't add a stamp, label or explanatory line to a section without the owner asking.**
- **An open page keeps itself current** (it's a homepage, so it can sit open for hours): every five minutes while the tab is visible, and when the tab is shown again, it re-reads its own `data/weather.json` and redraws the weather tile when the file has changed. A tab shown again on a later day reloads. It still never calls an outside site.
- **Easter egg** (`easter_egg.py`, `config/easter-egg.json`): entering the Konami code on the page (up, up, down, down, left, right, left, right, B, A) opens the owner's YouTube video in a new window. The page shows nothing about it. The link is `video` in the config file, which must be an https link to youtube.com or youtu.be; **it is a stand-in (YouTube's front page) until the owner puts his video there.** The job only checks the link and writes `data/easter_egg.json`; it runs in `config.yml` alone (not the daily run) and the health check doesn't watch it. The page reads that file at load and opens the window straight from the last key press, so nothing is asked of YouTube before then (rule 2 holds). Keys typed into a field (the food search) don't count. **Keyboard only: there is no way to trigger it on a phone.** The link, like everything here, is public.
- **Neighborhood filter** (issue #27): twelve buttons in alphabetical order, plus "Clear" while any is pressed: one per neighborhood in `config/eastside.json`, except that **Cypress Park and Glassell Park share one, "Cypress & Glassell Park"** (the owner's choice; neighborhoods with the same `filter_button` label in that file share a button). The combined button changes the filter only: cards, the weekly picks and all matching still use each neighborhood's own name. Pressing one or more narrows **every section that lists places or events** to those neighborhoods (the owner's rule): Restaurants, Before/After Dinner, Quick Bites, Drinks, Movies, Comedy and Live music; several pressed means any of them. **A section added later must follow the buttons too.** Only the weather and word tiles are outside the filter, because nothing in them has a neighborhood. The choice is never stored: every visit starts with everything showing (the owner's choice). A section with nothing there keeps its heading and says so ("No screenings in Highland Park this week"); it is never hidden.
  - **Floating bar:** once the button row has scrolled off the top, the neighborhoods chosen this visit float in one line at the top of the window, with "Clear", so a choice can be turned off and back on from anywhere on the page. A button turned off in the floating bar stays there, unpressed; one turned off in the row itself leaves it, and "Clear" (in either place) empties it. With nothing chosen there is no bar. A press in the bar holds the section at the top of the window where it was while the sections above change height. Only the chosen buttons float, not all eleven (the owner's choice). Only the neighborhood buttons float; each section's own buttons (Art/Comedy/Music/Misc., the bar types) stay in their section. Like the choice, the bar is never stored.
  - **Restaurants:** three places drawn at random from every active candidate in the pressed neighborhoods (no new/proven mix), and Refresh draws three more without repeats until all have been shown, then says so and starts again. Fewer than three shows what there is. Clearing brings back the week's picks. The weekly pick and its history are untouched.
  - **Before/After Dinner:** the neighborhood buttons and its own Art, Comedy, Music and Misc. buttons apply together, and the counts on those follow the neighborhoods. "On view now" is narrowed too. **Art outside the Eastside shows only when no neighborhood is pressed.**
  - **Drinks:** three bars from the pressed neighborhoods, drawn in the browser; its type buttons narrow further.
  - **Quick Bites:** three places from the pressed neighborhoods, drawn in the browser; its search narrows further.
  - **Movies and Comedy:** only venues in the pressed neighborhoods. With these buttons that is Vidiots (Eagle Rock) and the Cinematheque's Los Feliz 3 (Los Feliz) for Movies, and for Comedy The Elysian (Frogtown), The Upstairs (Downtown LA), Lyric Hyperion (Silver Lake), Nico's and Club Tee Gee (Atwater Village), plus comedy nights at music venues there. The owner chose not to add buttons for Hollywood, Fairfax or Pasadena, so those sections are often empty under the filter. **Los Feliz** got a button later, at the owner's request: today it shows only Los Feliz 3's screenings, because no restaurant, quick bite, bar, comedy club, venue or gallery on the lists is there yet. **South Pasadena** got one too, at the owner's request (a city of its own, not an LA neighborhood): today it shows only what's at Sid The Cat Auditorium, its one venue on the lists (concerts under Live Music and My Picks, and the comedy nights Muse enters, under Comedy).
  - **Live music:** both lists, My Picks and Live Music, show only shows at venues in the pressed neighborhoods. **A show at a venue that isn't in `config/music-venues.json` has no neighborhood, so it drops out under any button**, unless it was entered by hand with a `neighborhood` of its own (the Moroccan Lounge show has one). That covers JamBase and 19hz shows by tracked artists at rooms off the venue list, and everything abroad.
  - **How it works:** the page only compares names. `eastside_hood` in `fetchers/common.py` (covered by `tests/test_eastside_hood.py`) turns a venue's `neighborhood` into the button's name, counting a sub-area or a bracketed name as its neighborhood ("Downtown LA (Fashion District)", "Elysian Valley (Frogtown)"), and the jobs write it as `hood`: on each venue in `data/live_music.json` and `data/comedy.json`, each cinema and each screening in `data/repertory.json` (`add_hoods` in `repertory.py`, covered by `tests/test_repertory_hoods.py`: a screening takes its cinema's `neighborhood`, or, at a cinema with several theaters, its theater's from `theater_neighborhoods` in `config/repertory.json`), and each art row in `data/art.json`. The page looks a show's venue up by name, after the show's own `hood` when it has one (`showHood` in `assets/app.js`). The button list is `neighborhoods` in `data/date_night.json`: each button's label and the neighborhoods it covers, built by `eastside_buttons` in `fetchers/common.py`. A venue elsewhere has no `hood`.
- Keep it fast and short: one small page, no framework, detail behind expanders, and it must work at desktop and phone widths.

## How it runs

**Stack:** plain HTML, CSS and JavaScript (`index.html`, `assets/app.js`, `assets/style.css`) reading `data/*.json`; Python fetchers (`fetchers/*.py`, standard library only) run by GitHub Actions; hosted on GitHub Pages at `https://mr-norris.github.io/interests-dashboard/` from the public repo `mr-norris/interests-dashboard`.

**Fetchers.** One module per source. `common.run(source, fetch)` writes `data/<source>.json` as `{source, fetched_at, last_attempt_at, error, data}`. On failure it keeps the previous data and records the error, so one broken source never blanks the page. Readers that cover several sites (comedy clubs, cinemas, venue calendars) track each site separately and keep that site's last good rows.

**Workflows** (`.github/workflows/`):

- `hourly.yml`: weather.
- `daily.yml`, in this order: word of the day, comedy venue list, comedy shows, repertory film, art, Eater LA feed, date night, drinks, quick bites, JamBase, venue pages, 19hz.info, live music, health check. Each step is `continue-on-error`. After the data commit, a last step runs `fetchers/cleanup.py` (see "Weekly cleanup").
- `deploy.yml`: publishes `index.html`, `assets/` and `data/`. It also runs `eventbrite_shows.py`, whose output is never committed (Eventbrite's terms bar storing past events; the file is in `.gitignore`). It runs on pushes to `main`, by hand, and at the end of each fetch run.
- **Weekly cleanup** (`fetchers/cleanup.py`, `config/cleanup.json`): on Mondays the daily run removes from `config/music-shows.json` the one-off shows dated more than 14 days ago, and from `config/galleries.json` the events whose last day (`ends`, or `date` without one) was more than 14 days ago. Weekly nights, galleries, and exhibitions with no `ends` are never removed; ones that look finished are listed in the job output. It cuts entries out of the text so hand formatting survives, checks the result before writing, and pushes its own commit ("Remove past shows and art events from the hand-kept lists") without forcing: if someone changed the same lines meanwhile, it drops the commit and tries again the next Monday. This is the only job that writes to `config/`. Removed entries stay in the git history.
- `tests.yml`: runs `python -m unittest discover tests` on pushes that touch `fetchers/`, `tests/` or `config/show-kinds.json`. A failure doesn't block data updates.
- `config.yml`: when a push to `main` changes a file in `config/` (a merged pull request from Muse, or an edit in GitHub's web editor), it re-runs the seven steps that make no outside requests (comedy links, art, date night, drinks, quick bites, live music, the easter egg's link), commits the data ("Update data after a config change") and calls `deploy.yml`, so the change is on the page in a few minutes instead of after the next daily run. Fetched sources still update once a day, so a newly tracked artist's shows arrive with the next daily run. A config file that fails its check keeps that section's last good data and turns the run red, which emails whoever pushed. It has its own concurrency group (`config-rebuild`) and always rebuilds from the latest `main`. `deploy.yml` skips pushes that change only `config/`, so the site isn't published twice.
- `config-check.yml`: on a pull request that changes `config/`, `fetchers/pr_summary.py` (run from `main`'s copy, never the pull request's) posts one comment, updated in place: the entries added, removed and changed per file, whether each changed file passes its job's check against the config `main` would hold after the merge, and what's worth a second look (removed entries, files outside `config/`, an email address, wording about how something was found, a new gallery with no address or neighborhood, a new art event that ends up with no neighborhood; it points to the place and never quotes it). The run is red when a file isn't valid JSON or fails its check. It's a quick scan, not a substitute for reading the diff. Muse must wait for it to pass before merging its own batch (see "Muse"). Covered by `tests/test_pr_summary.py`.

**What starts the runs.** GitHub skips most of its own scheduled runs, so an outside scheduler starts them and GitHub's schedule is the backup:

- **cron-job.org** (the owner's account; free, no card) calls `POST https://api.github.com/repos/mr-norris/interests-dashboard/actions/workflows/<hourly.yml|daily.yml>/dispatches` with body `{"ref":"main"}`: hourly at the top of the hour, daily at 12:23 AM Los Angeles time. GitHub answers 204.
- It uses a fine-grained GitHub token named `dashboard-scheduler`, limited to this repo with Actions read and write. It lives only in cron-job.org. **It expires December 31, 2027**; a new one must be pasted into both jobs' `Authorization: Bearer` header by then. If the outside runs stop (cron-job.org emails on failure when that's switched on), the backup takes over.
- **Backup:** GitHub's cron at :47 each hour and 11:23 UTC daily. Each workflow starts with a `gate` job that, for scheduled runs only, runs `fetchers/fresh.py` and skips the run when the data is fresh (`data/weather.json` under 75 minutes old; `data/health.json` under 25 hours old, so a backup run goes ahead only when a night's outside run was missed; GitHub often fires the backup many hours late, and a shorter limit let one through beside the nightly run). Runs started from outside or by hand always go ahead. This keeps the two from doubling up and from spending JamBase calls twice.

**Things that have bitten before:**

- Each fetch workflow commits `data/*.json` to `main` ("Update hourly data"), then calls `deploy.yml` itself with `secrets: inherit`, because pushes made with a workflow's `GITHUB_TOKEN` don't trigger other workflows and a called workflow gets no secrets otherwise.
- All fetch workflows share the `data-commit` concurrency group so their commits never race. A local `git push` is often rejected because of those commits: `git pull --rebase`, then push.
- A deploy sometimes fails on a transient Pages error; `deploy.yml` waits 30 seconds and retries once. If that fails too, start a **new** run (`gh workflow run deploy.yml`). Don't use "Re-run failed jobs": it finds two uploads and fails.
- Pages lets browsers cache files for 10 minutes; the deploy stamps the CSS and JS links with a hash (`?v=…`).
- GitHub switches off schedules in a public repo after 60 days without activity. That only affects the backup.
- `main` is protected by a ruleset ("Protect main"): no force pushes, no deletion, no bypasses. It doesn't require pull requests, because the workflows commit data straight to `main`.
- When checking for the other agent's pull requests, list them with `--state all`; merged ones don't show in the default list.

**Health check** (`fetchers/health.py`, last step of the daily run):

- **fail:** a source's last update errored, or its data is too old (weather 6 hours; daily sources 36; Eventbrite 6, checked on the published file).
- **warn:** a page reader or feed finds under a third of its usual count (median of its last seven runs, when that's at least 6), which is how a site redesign shows up; also when JamBase nears its 600-call stop.
- Any problem puts one line at the top of the page. A problem lasting two daily runs opens a GitHub issue labeled `data-health` (it @mentions the owner so GitHub emails him); the workflow updates it daily and closes it on recovery.

**Secrets:** `JAMBASE_API_KEY`, `EVENTBRITE_TOKEN` (the account's Private Token, not its API Key), `UA_CONTACT` (optional). `.env.example` lists them for local runs.

**Local preview:** `.claude/launch.json` has `dashboard` (`python3 -m http.server 8765`). The preview caches scripts and data, so force a reload after editing.

## Tiles

### Downtown LA weather (`weather.py`, `config/weather.json`, hourly)

- Collapsed: current temperature, conditions label with a small inline icon, today's high and low, and any active alert (never hidden); the reading's time shows only when it is over three hours old. Expanded (`<details>`): seven days with conditions, high and low, chance of rain. Expanding fetches nothing.
- Sources: Open-Meteo forecast API (free, no key; credit required, CC BY 4.0) and National Weather Service alerts (`api.weather.gov`, needs a descriptive `User-Agent`).
- Fixed public point for Downtown LA (about 34.05, -118.24), never the owner's location. Labeled "Downtown LA". Fahrenheit and mph, Los Angeles time. Flag a reading older than three hours.

### Word of the day (`word_of_day.py`, `config/word-of-day.json`, `config/palabras-mx.json`, daily)

- One English and one Mexican Spanish word: word, part of speech, one-line meaning; the Spanish word also has an English gloss and, expanded, an example sentence.
- **English:** Wiktionary's Word of the Day feed (CC BY-SA 4.0, credited on the page). Merriam-Webster is ruled out by its terms.
- **Spanish:** no feed exists, so the list is `config/palabras-mx.json`: 269 entries (everyday, colloquial, vulgar) **drafted by an AI and not yet checked**. No slurs; vulgar words are marked and a config switch excludes them. Each word links to DEM and RAE lookups (link formats unconfirmed; both sites block automated checks).
- The day's word comes from the date in Los Angeles time: each pass through the list is shuffled with a fixed seed, with no repeats within a pass. The job writes yesterday through seven days ahead, so a late run still shows the right word.

## Sections

### Restaurants (`date_night.py`, `config/date-night-candidates.json`, daily; picks on Mondays)

- **Three picks a week**, Monday to Sunday in Los Angeles time, stored with the week in `data/date_night.json`; later runs that week keep them. No repeats until every active candidate has been picked once. Each week aims for a new and a proven place and three different neighborhoods, and avoids last week's picks.
- **Candidates:** 115 entries, 114 active (`paused: true` skips one without deleting it). All are in the Eastside (below), priced `$$` or more (never `$`), tagged `new` or `proven`, and each has a `checked` note with its source and date. Downtown LA 44, Silver Lake 21, Echo Park 11, Highland Park 9, Eagle Rock 9, Atwater Village 7, Frogtown 4, Glassell Park 3, Historic Filipinotown 3, Lincoln Heights 3, Cypress Park 1. A place can be a restaurant candidate and a pop-in venue at once (Justine's Wine Bar is both).
- **No distance weighting and no home location**, anywhere.
- **Card:** name, "New" badge, neighborhood, cuisine, price, note, then how to book first: a `booking` link, or "Walk-ins only" (`reservations: "walk-in"`), or a Call link (`reservations: "phone"`, `phone`); then Map (a plain Google Maps search link, no key) and Website. Resy and OpenTable have no API: link out only. A dead booking link is a sign to re-check that entry.
- **Refresh button** under the cards swaps in three other active candidates, chosen in the browser with the same aims, without repeating one already shown that week. "Back to this week's picks" returns. It reads `data/date_night_pool.json` (every active candidate's card fields) on first press and remembers what's shown in that browser (`restaurants-others`). The weekly pick and its history are untouched.
- **"Not on your list yet":** Eastside opening and review stories from the Eater LA feed that name no candidate are listed under the cards, for the owner to add by hand. A suggestion never becomes a candidate without him.
- No Google Places (it needs a card), so hours, ratings and price are whatever the candidates file holds.
- The research behind the list (sweeps, closures found, weak entries worth a re-check) is in HISTORY.md, section 2.

### Drinks (`drinks.py`, `config/drinks.json`, daily; picks on Mondays)

- **Three bar picks a week**, Monday to Sunday in Los Angeles time, in the right column of row 2, under Before/After Dinner and beside Quick Bites, with its three cards stacked (issue #28). Stored with the week in `data/drinks.json`; later runs that week keep them. No repeats until every active bar has been picked once. Each week aims for three neighborhoods and three types, and avoids last week's picks. No outside request, no distance weighting, no home location.
- **The list:** 77 bars, all in the Eastside (`config/eastside.json`): Downtown LA 18, Silver Lake 9, Echo Park 9, Highland Park 9, Lincoln Heights 7, Glassell Park 5, Atwater Village 5, Historic Filipinotown 5, Eagle Rock 4, Cypress Park 3, Frogtown 3. Each has a `type`, one of `wine`, `cocktails`, `beer`, `bars`, or a list with the best fit first: 24 are wine bars, 29 cocktails, 19 beer, 21 bars (a bar with two types counts in both). `paused: true` skips one. A bar is added only with the owner's OK; Muse is not asked to add to this file.
- **The list was researched by an agent and approved whole by the owner; it has not been re-checked entry by entry.** Every bar on the approved list was confirmed open at its address from a map listing on December 7, 2026; 44 also by a guide or their own site, 30 by the map listing alone, 2 unresolved. Each entry's `checked` note says which, with its caveats. Known weak spots are listed in HISTORY.md. Homage Brewing was added later by the owner and checked on its own site.
- **Overlap is intended:** 14 of the bars are also pop-in venues and 14 are also restaurant candidates (Justine's Wine Bar is all three).
- **Filters:** four buttons above the cards in alphabetical order (the owner's choice), **Bars, Beer, Cocktails, Wine** (no counts). A button shows the bars whose `type` includes it, so **Bars is not everything**: it is the 21 neighborhood bars, dives and pubs typed `bars`, and a wine bar or cocktail bar without that type is left out. On a card the wine type still reads "Wine bar". None pressed shows the week's picks. Pressing one or more shows three bars of those types drawn in the browser from the whole list (`data/drinks_pool.json`, read on first press), and Refresh swaps in three others without repeats until all have been shown. With nothing pressed, Refresh works as it does for Restaurants, with "Back to this week's picks". The type choice is remembered in the browser (`drinks-filters`), and so is what's on screen that week (`drinks-others`). The neighborhood buttons narrow the section too, and are not remembered.
- **Card:** name, neighborhood, type, optional price, note, then a Reserve link when there's a `booking`, Map (a plain Google Maps search link) and Website. No hours, ratings or "New" badge: no source gave opening years. 14 bars have no Website link (none on their listing, a social page only, or a site that didn't answer on https).
- The file is checked at the start of each run (`check` in `drinks.py`, covered by `tests/test_drinks.py`) and by the pull-request summary.

### Quick Bites (`quick_bites.py`, `config/quick-bites.json`, daily; picks on Mondays)

- **Three casual counter spots a week**, Monday to Sunday in Los Angeles time, in the left column of row 2, under Restaurants and beside Drinks. It works as Drinks does and shares its code: the list check and the weekly pick are `check_list` and `week_of_picks` in `drinks.py`, and the page draws both sections with `renderPicks` in `assets/app.js`. Stored with the week in `data/quick_bites.json`; no repeats until every active place has been picked once; each week aims for three neighborhoods and three kinds of food, and avoids last week's picks. No outside request, no distance weighting, no home location.
- **What belongs** (the owner's choices): casual order-at-the-counter and walk-in places priced `$` or `$$`, in the Eastside (`config/eastside.json`), open at any time of day (lunch counters and daytime spots count). Stands and trucks count when they have a fixed spot. This is the list for places Restaurants leaves out (it holds only `$$` and up).
- **The list:** 67 places: Downtown LA 18, Silver Lake 12, Echo Park 10, Lincoln Heights 7, Glassell Park 5, Cypress Park 5, Historic Filipinotown 4, Frogtown 3, Eagle Rock 3. **Highland Park and Atwater Village have none yet** (issue #35). By kind (a place with two counts in both): tacos 18, sandwiches 11, burgers 11, noodles 10, pizza 8, other 16. A place is added only with the owner's OK; Muse is not asked to add to this file. Unlike the Drinks list, this file may be empty or shorter than three (the section shows what there is, or "No places on the list yet.").
- **The list was researched by an agent and approved whole by the owner; it has not been re-checked entry by entry.** Every place was confirmed open at its address on a map listing on December 8, 2026; 34 also by a guide or their own site, 32 by the map listing alone, and one (Alejandra's Quesadilla Cart) has two addresses in print. Prices, counter versus table service and hours come partly from general knowledge. Each entry's `checked` note says how it was confirmed, with its caveats. **Issue #35 holds the rest of the shortlist:** 25 researched places not yet map-checked, about 25 names never looked up, and the weak spots among the 67.
- **Each place** has a `type`, one of `tacos`, `burgers`, `pizza`, `sandwiches`, `noodles`, `other`, or a list with the best fit first; a `price` of `$` or `$$`; and optionally `cuisine` (a short label for the card, such as "Dumplings"), `note`, `website`, `area`, `checked`, `paused`.
- **Search, not buttons** (the owner's choice): a search box above the cards for kinds of food, offering Tacos, Burgers, Pizza, Sandwiches and Noodles as suggestions. Every word typed must appear in a place's kinds of food, its `cuisine` label, name, note or neighborhood; plurals are evened out ("burger" finds Burgers). A search shows three matching places drawn in the browser from the whole list (`data/quick_bites_pool.json`, read on first use), and Refresh swaps in three others without repeats until all have been shown. With the box empty, the week's picks show and Refresh works as it does for Restaurants, with "Back to this week's picks". The search is not remembered; what Refresh has on screen that week is (`quick-bites-others`). The neighborhood buttons narrow the section too.
- **Card:** name, neighborhood, the `cuisine` label (or its kinds of food), price, note, then Map (a plain Google Maps search link) and Website. No hours or ratings.
- The file is checked at the start of each run (`check` in `quick_bites.py`, covered by `tests/test_quick_bites.py`) and by the pull-request summary.

### Before/After Dinner (no fetch of its own; `art.py`, `config/galleries.json`, daily)

- **One time-ordered list of evening drop-in options for the next seven nights**, grouped under Tonight, Tomorrow and day headings, with only the time on each row: shows at pop-in venues, plus art openings, talks and events.
- **Pop-in venues** are those marked `pop_in: true` in `config/music-venues.json`: Nico's, Club Tee Gee, Justine's Wine Bar, Solarc Brewing, Zebulon, Permanent Records Roadhouse, Footsie's, 1642, The Continental Club, The High Low, The Goldfish, Verdugo Bar, Bigfoot Lodge, The Airliner, The Love Song Bar, The Short Stop, The Stowaway, and six museums (below). The page filters the same merged data Live music uses, so one set of jobs fills both.
- **Art** comes from `config/galleries.json` (45 galleries and venues, 43 events), which Muse adds to by pull request; `art.py` validates it and makes no outside calls. Events that ended over two weeks ago are removed by the weekly cleanup, so the event count falls as well as rises. Rows are labeled "Art opening" and so on. An exhibition appears once, on its opening day. **Evening only:** art events starting before 4 PM stay off; an event with no time sorts at 6 PM and shows no time. Galleries take an optional `favorite` flag that only the owner sets.
- **Art neighborhoods:** each row shows its gallery and neighborhood. 41 of the 45 galleries have a neighborhood and 39 an address, looked up once by hand on each gallery's own site (never by a job, and with no geocoding service). The names are the page's: a sub-area counts as its Eastside neighborhood as in `config/eastside.json` (Chinatown and the Arts District are Downtown LA; `art.py` rewrites those names if someone enters them), and galleries elsewhere get their ordinary name (Hollywood, Melrose Hill, Fairfax). Those outside the Eastside are conventional labels, not surveyed boundaries. **Art is not limited to the Eastside:** galleries in Hollywood, Fairfax, Mid-Wilshire, Beverly Grove, Culver City and elsewhere stay in the list (the owner's choice); they show whenever no neighborhood button is pressed. An event's own `neighborhood` overrides its gallery's: it is set on every event at a gallery with two Los Angeles spaces (Hauser & Wirth: Downtown LA and West Hollywood; François Ghebaly: Downtown LA and Beverly Hills). Four galleries have none because their sites give no Los Angeles street address (ALLGORITHIM, Danziger Gallery, Fellowship Gallery, Various Small Fires); their events need one of their own. `art.py` lists galleries and upcoming events with no neighborhood in the job output, and the pull-request summary flags new ones.
- **Museum music nights** (issue #17; music only, at the owner's request): LACMA, the Natural History Museum, the Getty Center, the Hammer, the Skirball and The Broad are venues with `tag: "Museum"`, which labels their rows. In this list a tagged venue's shows appear only from 4 PM; daytime concerts stay in Live music. None of the six has a calendar feed and their series are seasonal (Jazz at LACMA: free Fridays, May to October; Latin Sounds: free Saturdays in summer; NHM First Fridays: ticketed, roughly February to May; Getty Off the 405 and Skirball Sunset Concerts: summer; The Broad's "A venue in the ether": free first Thursdays, 6 to 8 PM, January to April 2027, three music nights entered), so nights come from JamBase when it lists them and otherwise from season dates entered in `config/music-shows.json` once the museum announces them. No museum page is read by a job.
- **Filters:** four buttons above the list, **Art, Comedy, Music, Misc.**, each with this week's count. None pressed shows everything; pressing one or more shows only those. Misc. is karaoke, trivia, bingo, other events, and venue-calendar rows not confirmed as music. The choice is remembered in the browser (`tonight-filters`).
- **On view now:** an expander shown only while Art is pressed, listing exhibitions and past openings that opened before today and haven't reached their `ends` date, closing soonest first. Entries with no `ends` are left out.
- **Length:** only as many rows as fit beside the Restaurants cards (at least three; refit on resize), the rest behind "N more this week".
- Not built: grouping a night's non-favorite openings by neighborhood into one row.

### Movies (`repertory.py`, `config/repertory.json`, `config/film-directors.json`, daily)

Every screening in the next week (`window_days` 7), three shown and the rest behind an expander.

| Cinema | Source | Terms | Requests a day |
|---|---|---|---|
| New Beverly Cinema | Its schedule page (plain HTML) | none found | 1 |
| Vidiots | Its ticketing system's public listings feed | nothing on automated access | 1 |
| American Cinematheque (Aero, Egyptian, Los Feliz 3) | The feed its own calendar page loads | **forbid crawling and scraping; the owner chose to read it anyway** | 2 |
| Academy Museum | Its calendar page, then each screening's page | **call automated access unauthorized; the owner chose to read it anyway** | about 13 |

- Rows mark film prints (35mm, 70mm, 16mm, nitrate), in-person guests and Q&As, and sold-out shows.
- Left out: members-only Cinematheque screenings, and its Directors Village, Culver and virtual events.
- `config/film-directors.json` holds five directors (Herzog, Morris, Osorno, Tarantino, Fincher) and their films. The job still records matches as `directors` in the data, but the page no longer shows the star or names. Titles other films share carry `year` and `needs_year`.

### Comedy (`comedy_shows.py`, `comedy.py`, `eventbrite_shows.py`, `config/comedy-venues.json`)

One list of the next week (`window_days` 7), three shown and the rest behind an expander. There is no line of links to clubs' own calendars.

| Club | Source |
|---|---|
| The Comedy Store | `comedy_shows.py` reads its week pages (`/calendar/by-week/<Monday>`); links go to each show's ticket page |
| The Ice House | `comedy_shows.py` reads Tockify's iCal feed. **Tockify's robots.txt disallows `/api/`; the owner chose to use it anyway.** Bar and patio events are left out |
| Hollywood Improv, The Upstairs, Dynasty Typewriter, The Elysian | `comedy_shows.py` reads each club's calendar page (The Elysian's calendar subdomain; its livestreams are left out) |
| Laugh Factory, Lyric Hyperion | Eventbrite organizers, marked `section: "comedy"` |
| Nico's, Peacock at Club Tee Gee | Eventbrite, through the music venues' organizers |
| Comedy nights at music venues | From `data/live_music.json` (kind `comedy`), skipped when already listed |
| Largo at the Coronet, Sid The Cat Auditorium | **Not read, and no longer linked** (the "Calendars:" line of links is off the page). Largo's site answers the job with 403, which isn't worked around; Sid The Cat's site has no feed and its robots.txt disallows AI crawlers by name, so reading it needs the owner's OK. Their concerts come through Live music when JamBase lists them; their comedy nights are entered by Muse in `config/music-shows.json` with `kind: "comedy"` (two weeks ahead) and show in this list |
| Don't Tell Comedy | **Not listed, and no longer linked.** The owner approved reading its LA page, but its firewall answers the job with 403, and that isn't worked around. Listing its shows needs written permission from Don't Tell; if that comes, keep only Eastside shows |

- One request per club per day; only name, date, time, room, lineup and link are kept.
- **Comedy appears only in the comedy sections:** here, and under Before/After Dinner's Comedy filter. Never in the Live Music list. (A tracked act marked comedy, as Foos Gone Wild is, also shows in My Picks.)
- No tracked comedians and no general "other LA comedy" list.

### Live music (`jambase.py`, `venue_pages.py`, `nineteen_hz.py`, `live_music.py`, `eventbrite_shows.py`)

**Two lists, shown as two sections side by side with their own headings** (there is no "Live music" heading on the page; this guide still uses the name for both together). Three rows each with the rest behind an expander, and the JamBase credit under both:

- **My Picks:** every upcoming show by a tracked artist, however far ahead, each shown once.
- **Live Music** (the right-hand list): other concerts at the owner's venues in the next seven days (`window_days` 7 in `config/music-venues.json`). Concerts only: no comedy, karaoke or trivia. (Bingo still shows; the owner didn't ask for it to go.)

**The owner's lists:**

- `config/music-venues.json`: 43 venues (37 rooms and bars, 6 museums). Not Eastside-only. Fields include `pop_in`, `tag`, `jambase_id` (one ID, or a list when JamBase has two entries for the same room, as for Bigfoot Lodge), `jambase_search`, `eventbrite`, `calendar_url` (kept for reference; venue link cards are off the page).
- `config/live-artists.json`: 85 entries (the job stops if an artist is on the list twice). Fields: `also` (other billed names), `hint`, `mbid`, `jambase_id`, `match_title`, `title_only`, `any_location`, `allow_festivals`, `kind`, `eventbrite_organizers`, `eventbrite_title_words`, `note`.
- `config/music-shows.json`: hand-entered shows, one-off (`date`) or weekly (`weekly`, entered once), with optional cover, doors, performers, link, skip dates, `kind` (`comedy` for a comedy night) and `neighborhood` (only for a show at a venue off the venue list, so the neighborhood buttons can find it). A hand-entered show wins over any other source on the same night at the same venue. Muse adds to this file; the weekly cleanup removes one-off shows two weeks after their date.

**Rules for what counts:**

- **Area:** greater Los Angeles and Long Beach, kept in `config/la-county.json`. Left out on purpose: the Pomona Valley, Antelope Valley, Santa Clarita Valley and Avalon, plus Orange County, Ventura County and the Inland Empire.
- **No festivals**, including small one-day local ones.
- **Despacio is the one exception to both:** shown anywhere in the world and inside festivals ("Despacio at [festival]"), through `any_location` and `allow_festivals`. Shows abroad are given in local time.
- **Matching:** an artist's name and `also` names as whole words in a show's title or lineup. **Tribute acts and tribute nights don't count.** A tracked artist counts wherever they appear on a bill.
- Andrew Callaghan (with Channel 5 as an `also` name) is a tracked act with `kind: "event"`: his live shows are variety nights, not concerts, so `match_title` also searches JamBase by his name. "Channel 5" is matched only in titles and lineups, never looked up on its own (MusicBrainz has two unrelated acts by that name). Muse also watches his and Channel 5's Instagram for LA dates JamBase misses (MUSE.md, job 2); both handles are still to be verified.
- Foos Gone Wild is a tracked act with `kind: "comedy"`: primarily a variety and comedy act, though they have made music (the owner's description). Its nights show in My Picks, labeled "Comedy", and, inside the week, in the Comedy section too (the owner's choice); at a pop-in venue they fall under Before/After Dinner's Comedy button.
- Game Changer Wrestling and Lucha VaVOOM are tracked acts with `kind: "wrestling"`, greater LA only, labeled "Wrestling". GCW comes from its own Eventbrite organizer (titles naming GCW only).

**JamBase** (`jambase.py`, `config/jambase.json`, daily, before `live_music.py`):

- **It must never cost money.** The job fails closed: it asks `GET /v3/quota` first and makes no other call if that fails or can't be read; it stops for the billing period at **600 calls** and at 80 a run; it counts every request before sending; one retry at most; a 429 ends the run. The count is no longer on the page (the owner's choice); it is in `data/jambase.json` (`usage`) and the job output, and the health check warns when it nears the stop.
- **Plan: Developer** (the owner switched and put the new key in the `JAMBASE_API_KEY` secret himself). $0 a month with 1,000 calls included, then $0.05 a call with no cap on JamBase's side, as checked on November 29, 2026; JamBase's quota answer calls the limit "soft". **The 600-call stop is what keeps the bill at zero, so it must stay.** The billing period runs a month from the 11th (the first: December 11, 2026 to January 11, 2027), and the job reads the period's dates from JamBase on every run, so the count starts again by itself. If JamBase ever refuses the key or the quota can't be read, the job makes no calls and the page says the JamBase update failed; hand-entered shows, venue calendars, 19hz.info and Eventbrite keep working.
- What it fetches: tracked artists' California concerts six months ahead (filtered to the area), `any_location` artists worldwide, `match_title` entries by title, and the owner's venues for the next week. Once a week it sweeps the venues from two weeks out to six months for shows billed under another name. About 10 calls on a normal day (four batches of tracked artists, 25 to a batch, one worldwide, three title searches, two batches of venues), a few more on the weekly sweep, and one or two, once, for each artist or venue newly added to the lists: roughly 335 a month. Each run's calls are broken down by purpose in the job output and under `calls_by_purpose` in `data/jambase.json`.
- IDs are resolved once and cached in `data/jambase_ids.json` (artists through MusicBrainz, `fetchers/musicbrainz.py`; venues by exact or close name within the area). Unresolved names are reported, not guessed.
- **Display terms:** "Concert data by JamBase" linked to jambase.com under the section, and each JamBase show linked to its primary ticket link exactly as the API gives it (its JamBase page when there is none), all with `rel="nofollow"`.

**Venue calendars** (`venue_pages.py`, daily, used instead of JamBase for these venues): Permanent Records Roadhouse's calendar page and The High Low's public events feed. Add a venue to `READERS` only after the owner approves it.

**19hz.info** (`nineteen_hz.py`, daily, before `live_music.py`): club nights by tracked artists and at the owner's venues, for the DJ sets JamBase misses, including nights listed only on Resident Advisor.

- One request a day reads its Southern California listing page (`eventlisting_LosAngeles.php`), a hand-kept table of a few hundred electronic music events, with a shorter table of recurring nights under it. It has no API or feed, no robots.txt, and no stated terms on automated access.
- **Two kinds of show are kept** (title, date, time, venue, city, price, ticket link): those billing a tracked artist, and any night at a venue in `config/music-venues.json`. Everything else on the page is counted for the health check and dropped.
- **Nights at the owner's venues** go in the Live Music list (and Before/After Dinner, at a pop-in venue) inside the seven-day window. A venue counts only when its name on the listing equals the config name, ignoring case, punctuation and a leading "The", and the city is in the area; a longer name that only contains one is listed in the job output and under `unsure_venues`, not guessed. No festivals or multi-day events. A tribute night is still a night at the venue.
- **A name counts only as its own billed act:** at the start or end of the title or next to a separator (comma, colon, "b2b", "w/", "with", "and"), with only filler such as "all night long" or "(DJ set)" in between. "Boris Brejcha" is not Boris. Titles that contain a tracked name but fail this are listed in the job output and under `near_misses` in `data/nineteen_hz.json`. The rule is `billed` in `nineteen_hz.py`, covered by `tests/test_nineteen_hz.py`. The other sources still match names as plain whole words.
- The usual rules apply: the area in `config/la-county.json` (its San Diego and Orange County rows are dropped), `any_location` artists anywhere on the page, no multi-day events or titles saying "festival" unless the artist has `allow_festivals`, and a tribute night never counts as a tracked artist's show.
- In `live_music.py`, a tracked artist's 19hz show is skipped when one of its artists already has a row that day from another source. A night at one of the owner's venues is skipped when a row already at that venue that night shares a billed name with it (19hz's "Hostile: Space Wizard, Hydraulix" is JamBase's "Space Wizard"), or when the venue's shows come from its own calendar page; a different bill the same night is kept, so a venue can show two rows for one night (the owner wants both listed; The Echo often has two shows a night). Either kind is skipped when a hand-entered show is at that venue that night. The same-bill check is `billed_alike`, covered by `tests/test_live_music_19hz.py`. A venue in `config/music-venues.json` gets its name from there; any other shows as "Venue, City".
- **Recurring nights** (issue #51): under the dated table the page has a second one, "Recurring", of weekly and monthly club nights (24 rows when first read), each with a day label ("Wednesdays", "1st Thursdays") in place of a date; none is repeated as a dated row. The job reads it in the same request, turns each row into its nights inside the seven-day window (as a hand-entered weekly night is), and keeps them by the same two rules. With today's lists that is one weekly night and four monthly ones: Scenario at The Love Song Bar (Wednesdays), Machine Club at Club Tee Gee and Funky Records at The Short Stop (first Thursdays), First Saturdays w/Moonflower at The Stowaway (first Saturdays) and Vibration Centre at Old Towne Pub (second Sundays). The Love Song Bar, The Short Stop and The Stowaway were added to the venue list for these nights and have no other source yet; they are marked `pop_in`, so their nights are in Before/After Dinner as well as Live Music. A weekly night is marked "weekly" on its row as a hand-entered one is; a monthly night has no mark. A label the job can't read ("Every other Tuesday") is listed in the job output and under `recurring_unread`, not guessed, and a night the dated table already lists is left to the dated row. **A recurring row has no end date:** a night that has stopped keeps showing until 19hz takes the row down, and holiday weeks aren't marked. The rows are counted apart (`recurring_rows`), so the health check still watches the dated table alone. The rules are `day_rule`, `rule_dates` and `recurring_nights` in `nineteen_hz.py`, covered by `tests/test_nineteen_hz.py`.
- If 19hz ever refuses the job's requests, rule 4 applies.

**Eventbrite** (`eventbrite_shows.py`, at each deploy, never committed): Nico's and Club Tee Gee (comedy and music; anything else, such as a wine tasting, is left out), the two comedy clubs above, and GCW. Its terms require each listing's title and a direct link, bar using Eventbrite's name or logo, and bar storing past events.

**Links go straight to the ticket seller** wherever the source provides one. Still one click away: Hollywood Improv and Dynasty Typewriter.

### What kind of night a show is

- **Decided in one place:** `classify_show` in `fetchers/common.py`, covered by `tests/test_show_kinds.py`. Every show in the data carries a `kind`: music (the default), comedy, karaoke, trivia, bingo, wrestling or event. The page only reads `kind`; it never looks at titles.
- **Order:** a hand correction in `config/show-kinds.json` (title words, optional venue); then a specific kind from the source (a club, Eventbrite's category, DICE, a tracked act's own kind); then the words karaoke, trivia or bingo in the title; then "comedy" in the title when the source says nothing; otherwise music.
- **Where each kind shows** is three small sets in `assets/app.js`: `NOT_CONCERTS` (left out of Live music), `MISC_KINDS` (Before/After Dinner's Misc.), `KIND_LABELS` (the label on a row, left off when the title already says it).
- **Cross-check:** a venue-calendar row that is music only by default, at a venue JamBase covers, that JamBase doesn't list that night under any shared name, is marked `unconfirmed` and sits under Misc. The job output lists these. A `music` entry in `config/show-kinds.json` confirms a real concert.
- **DICE event types:** for a venue-calendar row with no kind whose ticket link goes to DICE, `venue_pages.py` reads that event's DICE page once and keeps only the kind (at most 8 reads a day). **DICE's terms forbid crawling and its robots.txt blocks AI crawlers by name; the owner chose to read it anyway.** Claude doesn't open DICE pages itself. If DICE answers 403, don't work around it.

### Eater LA feed (`restaurants.py`, `config/restaurants.json`, daily; not shown as a section)

- The feed holds only about four days of stories, so the job runs daily and keeps a running list for 60 days: headline, date, kind and link only, never article text.
- Its only use on the page is "not on your list yet" under Restaurants. `renderRestaurants` stays in `app.js` in case the section returns.
- Eastside matching uses only the headline and the story's address, as whole words; bare "Downtown" doesn't count.

## The Eastside (`config/eastside.json`)

Thirteen neighborhoods, used by Restaurants, Quick Bites, Drinks, the Eater LA matching, the art neighborhood names and the neighborhood filter's buttons: Silver Lake, Echo Park, Highland Park, Eagle Rock, Glassell Park, Cypress Park, Atwater Village, Historic Filipinotown, Frogtown, Lincoln Heights, Los Feliz, South Pasadena, and Downtown LA.

- Downtown includes the Arts District, Little Tokyo, Chinatown, Victor Heights, the Historic Core, the Fashion District, South Park, Bunker Hill and the Financial District.
- Frogtown is also matched as Elysian Valley.
- **Los Feliz** was added when the owner asked for it as a filter button. Being in this file also means the Restaurants, Quick Bites and Drinks lists now accept Los Feliz places (none is on them yet; each still needs the owner's OK), and Eater LA stories naming Los Feliz count as Eastside in "Not on your list yet". Places on Hyperion Ave already listed as Silver Lake stay as they are.
- **South Pasadena** (a separate city, not part of LA) was added the same way, at the owner's request. The three lists now accept South Pasadena places (none is on them yet), and Eater LA stories naming South Pasadena count. Bare "Pasadena" doesn't match, so Pasadena itself (The Ice House, Healing Force of the Universe) stays outside the filter.
- An optional `filter_button` on a neighborhood is its label in the page's neighborhood filter; Cypress Park and Glassell Park share "Cypress & Glassell Park".
- Matching uses names and common variants ("DTLA", "Silverlake", "HiFi", "Elysian Valley").

## Muse

Muse is another agent the owner runs outside this project. It watches Instagram and adds what the automatic sources can't see, **by pull request**: weekly nights, one-off shows and comedy nights at Largo and Sid The Cat Auditorium to `config/music-shows.json`, galleries and openings to `config/galleries.json`. The dashboard itself never reads Instagram.

- Its instructions are [MUSE.md](MUSE.md), which it's told to read from `main` at the start of every run. Keep that file current when sources change. Its schedule is set on its own side; the guide records it as weekly, on Wednesdays (one run for galleries and openings, one for the other gaps). The guide also defines a **light run** for short-notice nights (the Instagram-only pop-in bars, Largo and Sid The Cat, tonight and the next three nights), which the guide records as scheduled for Friday mornings.
- `config/instagram-watchlist.json` marks each of 66 accounts `watch`, `skip` or `hold`, with `covered_by`.
- Muse must **add to the lists, not replace them**, and must not edit `CLAUDE.md`, `HISTORY.md`, `README.md` or code.
- **Muse merges its own config pull requests** (the owner's choice), under the conditions in MUSE.md: the `summary` check has passed, the summary comment flags nothing and shows no removals, only `config/music-shows.json`, `config/galleries.json` and `config/instagram-watchlist.json` change, and Muse has read the change back for personal details. Everything else it leaves open for the owner: removals, venue suggestions, and any edit to `MUSE.md`, which it may make only when the owner asks. Review those for personal details and removed entries before merging. Nothing on GitHub enforces the conditions; they rest on Muse following its guide, and `main` can't be force-pushed, so a personal detail that gets merged stays in the public history. Past entries disappearing on `main` between its runs is the weekly cleanup, not Muse.

## Sources ruled out

| Source | Why |
|---|---|
| Merriam-Webster | Terms forbid republishing and automated gathering |
| Instagram and other social pages | Terms; unstructured. Muse covers this outside the project |
| Resident Advisor | No public API; only its internal endpoint, which is scraping. 19hz.info's listing carries many RA-listed nights |
| Ticket resale marketplaces | Incomplete and priced at resale |
| Google Places | Needs a card on file |
| Yelp API | Paid after a trial |
| Resy, OpenTable | No public API; link out |
| Bandsintown, Songkick | Keys not available to hobby projects |
| See Tickets / Eventim US (Largo's ticket listing) | Its terms bar automated access without written permission; the owner chose Muse instead. Largo's own site is behind a bot check |
| Ticketmaster Discovery API | Sign-up needs a company email; JamBase carries its listings |
| Rate Your Music, Cagematch, Letterboxd, Surfline | No public API; link out at most |
| TradingView widgets, FRED's S&P 500 | View-time third-party loading; republishing limits |
| Artist websites | Every one is different; a manual reference only |

## Removed, with the commit that still has the code

- **Sports** (issue #53; off the page since December 9, 2026). **Its code is kept in the repository, not only in a commit**, to bring back or use on another page: the page code in `assets/sports.js` and styles in `assets/sports.css` (published with `assets/` but loaded by no page), the job `fetchers/sports.py`, and `config/teams.json` (Kansas Jayhawks men's basketball, Kansas City Chiefs, Los Angeles Dodgers). Nothing fetches it: the step is out of `hourly.yml`, the health check no longer watches it, `data/sports.json` is deleted, and the ESPN credit is off the footer. The comment at the top of `assets/sports.js` lists the steps to put it back; the job's step and the health check's entry must return in the same commit. If it comes back, its rules stand: the next game only, with the full schedule behind an expander; no live scores, because the data is hourly (the owner chose not to fetch faster during games); ESPN's public site API has no key and no published terms, which the owner accepted. The last commit with Sports on the page: `88e7119`.
- Sailing (San Pedro) and surfing (County Line) tiles: `6e26978`.
- S&P 500 tile: `99c03ee`.
- Album releases section: `a6cb8bb`. `fetchers/musicbrainz.py` stays because JamBase uses it.
- Comedy's first version (links only, Eventbrite show list, tracked comedians): `9c9e141`.
- New restaurants as its own section: taken off the page; the fetcher still runs (see above).

## Open questions and backlog

- **Largo, Sid The Cat Auditorium and Don't Tell Comedy (issue #37):** none has an automatic source and the page no longer links to them. Largo's and Sid The Cat's comedy nights come only from hand entry; listing Don't Tell Comedy's shows needs its written permission. The issue holds the choices still to make for each.
- **Films (issue #11):** new releases by tracked directors and studios through TMDB. Not built; needs a free TMDB key and the studio list. TMDB requires its logo and a credit notice. The plan is in HISTORY.md, section 6.
- **Two venues to check (issue #57):** whether **Healing Force of the Universe** has moved from Pasadena to G-Son Studios in Atwater Village (if so, update its address and neighborhood, and clear its entry in `data/jambase_ids.json` if JamBase lists the new room separately), and **Scribble** in Highland Park, which is on no list yet, as a possible venue. For both, the issue asks what the programming is like. Not checked yet; nothing changes without the owner's OK.
- **Word of the day:** the Spanish list is still unchecked.
- **Neighborhoods light on places (issues #38 to #45):** one issue each for Cypress Park (#38), Glassell Park (#39), Frogtown (#40), Historic Filipinotown (#41), Eagle Rock (#42), Atwater Village (#43), Highland Park (#44) and Lincoln Heights (#45), to find more for Restaurants, Before/After Dinner, Quick Bites and Drinks. Each holds its counts and what is on the lists there. Los Feliz, with nothing yet, is issue #36. **Echo Park (#46) and Silver Lake (#47)** are well covered otherwise but have almost nothing for Before/After Dinner (one pop-in venue, The Short Stop in Echo Park, with one monthly night; one gallery between them); their issues are for that section alone. Every place still needs the owner's OK on a shortlist.
- **Neighborhoods not covered (issue #54):** a record, for the owner to revisit, of Eastside-adjacent neighborhoods outside the thirteen: East Hollywood and Westlake (each with two places already on the lists that drop out under any button), Boyle Heights, Mount Washington, El Sereno and Pasadena, plus smaller ones, and whether Downtown LA should be split. The geography is from general knowledge. Nothing added.
- **Boyle Heights (issue #55):** nothing on any list, and not yet one of the page's neighborhoods; it needs an entry in `config/eastside.json` (the owner's call) before places can be added. The issue holds unchecked names to look up first.
- **19hz.info's recurring nights (issue #51):** built for the owner's venues, and the owner added The Love Song Bar, The Short Stop and The Stowaway for it. Still open in the issue: the 10 other in-area venues whose nights the Recurring table lists (among them Eagle LA in Silver Lake), each needing the owner's OK. The Stowaway's status is not settled (one undated list marks it closed).
- **A Talks button for Before/After Dinner (issue #56):** a fifth filter button, for lectures and talks. Not built. There is no `talk` kind for shows yet (gallery talks show under Art as "Art talk"), and nothing in the data today reads as a talk, so the button needs sources: Lectures on Tap (#14), the Philosophical Society (#13), museum talks and others, each needing the owner's OK. The issue holds the choices: the button's name, what counts as a talk, and where gallery talks go.
- **Phone app (issue #52):** open the dashboard from a phone's home screen. Not built. The page has no web app manifest, icon or service worker; the issue sets out an installable web app (free, recommended first) against a wrapped or native app (both need a paid developer account), and the choices for the owner.
- **Quick Bites list (issue #35):** approved whole from an agent's shortlist. Still to check and bring to the owner: 25 researched places with no map check (all of Highland Park and Atwater Village, Chinatown, most of Eagle Rock) and about 25 names never looked up. Worth a re-check among the 67: Alejandra's Quesadilla Cart (two addresses), Afuri Ramen (table service, can pass $25), Silverlake Ramen and El Huarachito (seated), and four places known only from a map listing.
- **Drinks list:** approved whole from an agent's shortlist. Worth a re-check: Bar Sawa (an omakase counter booked by reservation), The 1917 at San Antonio Winery (closes by late afternoon), Jōdo Saké Bar (two addresses in print), Plush Cellar (two accounts that don't agree), Bar Besito (may now be called Bar Siesta), and whether the restaurant picks listed as bars seat guests for drinks alone.
- **Planned once, never built** (plans in HISTORY.md): wrestling news headlines (section 4), the City of LA "newly registered" restaurants list (section 3), tracked comedians (section 4).
- **Museum music (issue #17):** the venues and label are built. The Broad's three 2027 music nights are entered (the first, January 7, shows a week ahead); the others show nothing until JamBase lists a night or a season's dates are entered. The Broad's February 4 night (a sound meditation) was left out as not clearly a concert. Enter Jazz at LACMA, Latin Sounds, First Fridays and the summer series when each 2027 season is announced (Muse is asked to watch for them).
- **Other open issues:** #18 calendar and Partiful (needs private hosting), #14 Lectures on Tap, #13 Philosophical Society, #12 Adventure club, #11 films, #10 hike of the week, #3 videos.
- **Code:** `assets/app.js` is one file of about 1,450 lines, close to the point where it should be split (roughly 1,500, or when the site gets a second page); the split is not done yet. `assets/sports.js` relies on helpers in `app.js`, so a second page that shows Sports is the moment to split. Tests cover only the show-kind rule, the 19hz reader and its merge check, the weekly cleanup, the pull-request summary, the art neighborhood rule, the neighborhood filter's naming rule, the Drinks list check and weekly pick, the Quick Bites list check, the venue JamBase ID check, the check for an artist listed twice, and the easter egg's link check.

## Working agreements

- Ask before adding a data source or reading a new site (rule 3).
- Build one piece end to end (fetch, store, display) before starting the next, and verify it in the preview and on the live site before calling it done.
- Tell the owner plainly when something is AI-drafted, unverified, or only partly covered by its sources.
- Commit messages say what changed, with no personal details. Edit hand-kept JSON textually so its formatting survives.
- After a change that alters what a section shows or how it runs, update this file in place, add the dated entry to HISTORY.md, and update README.md and MUSE.md when they're affected.
