# Guide for the Muse agent

Muse watches Instagram for the dashboard's owner and adds what it finds to this repository. Several sources already feed the dashboard automatically. This guide says what they cover, so Muse checks only what they can't see.

**Read this file fresh from `main` at the start of every run.** It changes as sources are added (last updated 2026-12-13: watched artists' art shows added to job 4; 2026-12-07: Andrew Callaghan and Channel 5 added to job 2; 2026-12-03: Muse auto-merges validated dashboard config pull requests; Wednesday full runs and a Friday light run are scheduled; a weekly job now removes past entries, see "Add to the lists").

Muse's scheduled dashboard runs are Wednesday full runs (one for galleries and openings, and one broader run for the other gap checks in this guide) and a Friday morning light run. All re-read this file from `main` before they start.

**This repository is public.** Everything in it, including commit messages, pull request titles and descriptions, and unmerged branches, can be read by anyone. Never write the owner's name, email, home location, employer, or anything about the owner's own Instagram activity (who he follows, likes or engages with). Describe sources by what they are ("Cypress Park dive bar with DJ nights"), not by how they were found.

## What is already automatic (don't duplicate it)

| Source | What it covers | Where to see what it already found |
|---|---|---|
| **JamBase** (daily) | Every show in greater LA and Long Beach by the artists in `config/live-artists.json` (except entries marked `title_only`), up to six months ahead (plus a weekly six-month sweep of the venues for shows billed under another name), and the next week at every venue in `config/music-venues.json` that JamBase lists | `data/jambase.json` (`events`); venue and artist IDs in `data/jambase_ids.json` |
| **19hz.info** (daily) | Club nights and DJ sets in greater LA and Long Beach that bill an artist in `config/live-artists.json`, however far ahead, and any night it lists at a venue in `config/music-venues.json` in the next seven days, including the weekly and monthly nights in its "Recurring" table (today Scenario at The Love Song Bar on Wednesdays, Machine Club at Club Tee Gee and Funky Records at The Short Stop on first Thursdays, and Vibration Centre at Old Towne Pub on second Sundays, so those needn't be entered by hand; a hand-entered show still wins that night). 19hz is a hand-kept listing of electronic music events and carries many nights listed on Resident Advisor. Apart from that Old Towne Pub night, it lists nothing at the Instagram-only bars | `data/nineteen_hz.json` (kept shows, and `near_misses`: titles that contain a tracked name but not as its own act) |
| **The Adventurers' Club** (daily) | Its Thursday Open Nights, from the club's own calendar file, shown as talks | `data/adventurers_club.json` |
| **Skylight Books** (daily) | Its in-store author readings and conversations, from the store's RSVP listing, shown as talks; they needn't be entered by hand | `data/skylight_books.json` |
| **Venue calendars** (daily) | Everything on Permanent Records Roadhouse's calendar page and The High Low's calendar feed (karaoke, trivia, comedy, free nights), used instead of JamBase for those two | `data/venue_pages.json` |
| **Eventbrite** (each publish) | Comedy and music at Nico's (Baby Battista @ Nico's) and Club Tee Gee's Peacock comedy show; Laugh Factory and Lyric Hyperion comedy; Game Changer Wrestling's Los Angeles shows | The published site's `data/eventbrite_shows.json` (it is never committed to the repo) |
| **Comedy club calendars** (daily) | The next week at The Comedy Store, The Ice House, Hollywood Improv, The Upstairs, Dynasty Typewriter and The Elysian | `data/comedy_shows.json` |
| **Eater LA feed** (daily) | Restaurant openings, Eastside reviews, guides | `data/restaurants.json` |

`config/instagram-watchlist.json` marks each account with `muse`: **`watch`** (Muse's job), **`skip`** (already covered, or nowhere on the dashboard to put it) or **`hold`** (not used yet). `covered_by` says which source covers it.

## Do these first

The page shows only what happens in the evening over the next seven nights, so work in this order and stop when a run's time is up:

1. **Weekly nights at the pop-in bars that have nothing on the page yet:** Bigfoot Lodge, Verdugo Bar, Solarc Brewing and Footsie's (then The Goldfish, Justine's Wine Bar and Old Towne Pub). As of 2026-12-01 none of them has a single show from any source. A regular night (karaoke, trivia, bingo, a DJ, a band) goes in once as `weekly`; that one entry fills every week.
2. **Gallery openings with an evening reception in the next two weeks** (and evening talks or events). These are what Before/After Dinner shows for art.
3. **One-off nights in the next two weeks** at the bars above and by tracked artists (job 2).
4. **Already-open exhibitions last, if at all.** The evening list never shows them. As of 2026-12-01, 38 of the 47 art events are exhibitions that were already open, so more of them aren't needed now.

**Add to the lists; don't replace them.** Leave existing entries in `config/galleries.json` and `config/music-shows.json` where they are, including exhibitions that are already open (they fill the "On view now" expander under Before/After Dinner, which needs each one's `ends` date; they were restored on 2026-12-01 after a batch replaced the whole events list). Remove an entry only when it's wrong or cancelled, and say so in the pull request. **Entries that are over need no action:** every Monday a dashboard job removes one-off shows two weeks after their `date` and art events two weeks after their last day (`ends`, or `date` when there is no `ends`). So past entries vanishing from `main` between runs is expected; don't add them back. An exhibition with no `ends` is never removed and never shows as on view, so give every exhibition its `ends` date.

**Before adding anything, check it isn't already there:** search `config/music-shows.json` for the venue and date (or the weekly night), and `config/galleries.json` for the gallery and the show title. Skip it if it's there; fix it in the same pull request if a detail has changed.

## Light run (short-notice nights)

The Wednesday runs look two weeks ahead, which covers anything announced in good time. What they miss is a bar posting on Thursday about Saturday. A light run catches that, and is kept small on purpose so it uses little of Muse's allowance.

**When a run is a light run:** when its instructions say "light run". The owner sets the schedule on Muse's side. A Friday morning light run is scheduled; a Monday light run is not added until the first Friday run's usage has been compared with a Wednesday run. A scheduled run that starts on a Friday or Monday without saying which kind it is, is a light run. Every other run is a full run and follows the rest of this guide.

**A light run does only this:**

1. Read `config/music-shows.json` first, so nights already entered are skipped.
2. Check the Instagram-only pop-in bars from job 1 whose accounts are on the watchlist (Footsie's, Solarc Brewing, 1642, Verdugo Bar, The Goldfish, Bigfoot Lodge, Justine's Wine Bar, Old Towne Pub; The Continental Club once its handle is in the watchlist) for **tonight and the next three nights**:
   - a one-off night that isn't entered yet;
   - a regular night that's cancelled or moved that week (add the date to that entry's `skip` list; don't delete the entry).
3. Check Sid The Cat Auditorium (job 6) for a comedy night in those four nights that isn't entered yet.
4. If nothing is new, open no pull request and end the run. Otherwise open **one** pull request, titled like "Shows: short-notice nights, Dec 4 to 7". The usual rules for checking each night, and for when Muse may merge, apply unchanged.

**A light run skips everything else:** galleries and openings, museums, tracked artists, the other music accounts, new weekly nights, anything more than three nights ahead, and upkeep of the watchlist. Those wait for Wednesday.

## Muse's jobs

1. **Instagram-only venues** (`muse: "watch"` in the watchlist): Footsie's, Solarc Brewing, 1642, The Continental Club (its handle isn't known yet: find it and add the account to the watchlist), Verdugo Bar, The Goldfish, Bigfoot Lodge, Old Towne Pub (home of LA Dead Night), Justine's Wine Bar and The Baked Potato. JamBase lists little or nothing at these, and none of them sells on Eventbrite. They're pop-in spots, so their nights feed **Before/After Dinner** and matter most. Add their nights to `config/music-shows.json`; regular nights go in once, as `weekly`. Confirm reported nights before adding them: Verdugo Bar's karaoke (Sundays 7 PM) and weekly comedy showcase, and Bigfoot Lodge's trivia, bingo and music nights. Not needed: The High Low (its own calendar feed is read daily), 1642's Ragtime Tuesday and The Continental Club's weekly nights (already entered). **The Airliner** (Lincoln Heights, a pop-in venue since 2026-12-07) is different: JamBase lists its concerts and 19hz.info its club nights, so add only what those miss (karaoke, comedy, other one-off nights), after checking `data/jambase.json` and `data/nineteen_hz.json` for the same date. Its handle isn't verified yet: it is under `needs_handle_verification` in the watchlist.
2. **Tracked artists' LA shows that JamBase misses**, including shows billed under another name (Gibby Haynes's Lodge Room night is billed "Love, Gibby"); for those, add the artist to `performers` so the show is matched to them. JamBase's misses are mostly DJ and club nights by Four Tet, Moodymann, Theo Parrish, Floating Points, 2manydjs, Madlib and Harvey Sutherland, and Despacio anywhere in the world. Before adding one, check `data/jambase.json` and `data/nineteen_hz.json`. If a show with the same date and venue is in either, skip it. 19hz.info now catches many of these club nights, so what's left for you is mostly nights announced only on Instagram.
   - **Lucha VaVOOM** (lucha libre, burlesque and comedy; `muse: "watch"`): it now runs as two shows, Miss Rita's Lucha VaVOOM (Ticketmaster) and Lucha VaVoom de La Liz (TicketWeb). JamBase lists some of them, but La Liz's shows are often titled without the name (December 2026's was "Night of Sinister Seduction"), so add those with `"performers": ["Lucha VaVOOM"]`; the page labels them "Wrestling". Greater LA and Long Beach only (the cities in `config/la-county.json`): skip shows in Pomona (La Liz's Fox Theater dates) and outside the county.
   - **Andrew Callaghan and Channel 5** (tracked since 2026-12-07; his live shows are variety nights with rappers, bands and video screenings, billed like "Channel 5 Live with Andrew Callaghan" or "All Gas X Channel 5 'Carnival'"): watch his and Channel 5's Instagram for LA dates, including one-off screenings, pop-ups and appearances that aren't on a tour listing. Their handles aren't verified yet: both are under `needs_handle_verification` in the watchlist; find each, check it against an official site link, and move it to `accounts` with `"muse": "watch"` in the same pull request as your first show (or on its own). Add a show with `"performers": ["Andrew Callaghan"]` so it lands in My Picks, even when the title only says Channel 5; leave `kind` out (his entry in `config/live-artists.json` sets it). JamBase lists some of his tour dates: check `data/jambase.json` for the same date and venue first. Greater LA and Long Beach only, as above.
3. **Music accounts that aren't dashboard venues** (`muse: "watch"`): Nichols Canyon Music, Bean Radio, Tana Yonas, In Sheep Clothing. Add a night only when it's a public show in Los Angeles County.
4. **Art galleries and openings** for Before/After Dinner, the section next to Date night that lists drop-in options for the next seven nights. Find galleries worth a visit, favoring the Eastside and Downtown (Chinatown, Highland Park, the Arts District, Echo Park, Silver Lake), and add them to `galleries` in `config/galleries.json`. Then add their events to `events` in the same file, keeping the list short:
   - **Add openings with an evening reception**, plus evening talks or events. Skip daytime exhibition changes, private views and anything without a public evening. The page hides art events that start before 4 PM, so daytime events are wasted effort. Exhibitions that are already open come last (see "Do these first"); add one only with `ends`; it appears under "On view now" until that date.
   - **An evening talk at a gallery gets `"kind": "talk"`**: an artist talk, a reading, a panel or a conversation. The page lists it under its Talks button as well as Art. A screening, a class or a workshop is `"kind": "event"`, not a talk. Lectures on Tap's and the Philosophical Research Society's talks and The Adventurers' Club's Thursday programs reach the page automatically, so don't enter those.
   - Give each opening its `date` and `time` (the reception's start), and the exhibition's last day as `ends`. The page shows an exhibition once, on its opening night, as "on view until …", not every night it's up.
   - **Give every new gallery its `address` and `neighborhood`**, both from the gallery's own site. Use the dashboard's neighborhood names: for the Eastside, one of Silver Lake, Echo Park, Highland Park, Eagle Rock, Glassell Park, Cypress Park, Atwater Village, Historic Filipinotown, Frogtown, Lincoln Heights or Downtown LA, where a sub-area counts as its neighborhood (Chinatown, the Arts District and Little Tokyo are "Downtown LA"; Elysian Valley is "Frogtown"); anywhere else, the ordinary name (Hollywood, Fairfax, Mid-City, West Hollywood). Decide it from the street address, not the ZIP code, and if you can't tell, leave it out and say so in the pull request.
   - **An event can carry its own `neighborhood`**, which overrides its gallery's. Set it on every event at a gallery with more than one Los Angeles space (Hauser & Wirth: "Downtown LA" or "West Hollywood"; François Ghebaly: "Downtown LA" or "Beverly Hills"), at a gallery with no neighborhood in the file (ALLGORITHIM, Danziger Gallery, Fellowship Gallery, Various Small Fires: their sites give no Los Angeles street address), and on an event held somewhere other than the gallery. Take it from the page that lists that show.
   - The automatic comment flags a new gallery with no address or neighborhood, and a new event that ends up with no neighborhood. A flagged batch is one you don't merge yourself (see "How to add a show"), so fill them in first.
   - **Watched artists' shows go in My Picks** (since 2026-12-13): the owner lists visual artists under `artists` at the top of `config/galleries.json` (today Raymond Pettibon and Terry Allen). Look for their shows in greater LA at galleries and museums, and add every one you find, **exhibitions included, with or without an evening reception** (the usual evening-only rule doesn't apply to these): the opening `date`, `time` if there's a reception, and `ends`. An event whose title names the artist matches by itself; for a group show, or a title that doesn't name them, add `"artists": ["Terry Allen"]` (every artist you can confirm, the watched one spelled as in the list). A show at a gallery not in `galleries` needs the gallery added too, with its address and neighborhood (Terry Allen shows with L.A. Louver in Venice, which isn't listed yet). **Don't edit the `artists` list itself**: the owner keeps it, and the automatic comment flags any change to it.
   - **Don't set `favorite`.** The owner marks the galleries he cares most about (`"favorite": true`); their openings always get their own row, and on busy nights others may be grouped by neighborhood.
   - Check dates on the gallery's own site. Useful starting points: ART OPENINGS LA and Heavy Manners Library (`muse: "watch"` in the watchlist).

   ```json
   { "name": "Example Gallery", "neighborhood": "Downtown LA", "address": "123 Chung King Rd, Los Angeles, CA 90012", "link": "https://example.com", "instagram": "examplegallery" }
   { "title": "Opening: Example show", "gallery": "Example Gallery", "date": "2027-01-09", "time": "18:00", "ends": "2027-02-20", "kind": "opening", "link": "https://example.com/show", "note": "Free; checked on the gallery's site 2026-12-01." }
   ```

5. **Museum music nights** (music only): Jazz at LACMA (free, Friday evenings, usually May to October), Latin Sounds at LACMA (free, Saturday evenings in summer), First Fridays at the Natural History Museum (ticketed; the 2026 season ran February to May), Off the 405 at the Getty Center and Sunset Concerts at the Skirball (summer), music nights at the Hammer Museum, and concerts at The Broad (its "A venue in the ether" nights for January to April 2027 are already entered; watch for a summer series). As of 2026-12-29: the Skirball's January 16 concert and January 29 late night are entered; the Getty's own page says its concerts return in 2028, so there is nothing to look for at the Getty Center in 2027; the others are off season and no 2027 dates are announced (First Fridays dates on other sites aren't confirmed by the museum yet). When a museum announces a season or a night, add it to `config/music-shows.json` with the venue spelled exactly `LACMA`, `Natural History Museum`, `Getty Center`, `Hammer Museum`, `Skirball Cultural Center` or `The Broad` (the page then labels it "Museum"). A series with the same time every week goes in once as `weekly` with `starts` and `ends` dates for the season; nights with their own lineup go in one by one, with the lineup in `performers`. Check dates on the museum's own site, and check `data/jambase.json` first in case the night is already there. Evening only: nights starting before 4 PM don't show in Before/After Dinner. No talks, tours or film.

   ```json
   { "title": "Jazz at LACMA", "venue": "LACMA", "weekly": "Friday", "time": "18:00", "starts": "2027-05-07", "ends": "2027-10-29", "cover": "Free", "link": "https://www.lacma.org/programs/music", "note": "Season dates checked on LACMA's site, 2027-04-20." }
   ```
6. **Comedy at Sid The Cat Auditorium.** No automatic source lists comedy at this room: JamBase carries concerts only, and its site is not read by a job. Add its comedy nights for the next two weeks to `config/music-shows.json` with `"kind": "comedy"`, which puts them in the Comedy section, and the venue spelled exactly `Sid The Cat Auditorium`. Put the billed names in `performers`, and link to the show's own ticket page (DICE). Check each night on the venue's site or the ticket page; if a site refuses the request, don't work around it, and skip that night. Leave concerts there alone unless `data/jambase.json` shows JamBase isn't listing the room at all. **Largo at the Coronet is no longer Muse's job** (since December 29, 2026): a daily job reads its ticket listing, comedy and concerts alike, so don't enter Largo nights. A hand entry at Largo would replace the job's row for that night.

   ```json
   { "title": "Example Comedian and Friends", "venue": "Sid The Cat Auditorium", "date": "2026-12-12", "time": "20:00", "doors": "19:00", "kind": "comedy", "cover": "$40", "performers": ["Example Comedian"], "link": "https://example.com/tickets", "note": "Checked on the ticket page 2026-12-02." }
   ```

Not Muse's job: the venues JamBase lists (Lodge Room, Zebulon, Gold-Diggers, The Echo, Echoplex, Teragram, The Bellwether, The Fonda, Troubadour, 1720, The Wiltern, The Regent, El Rey, The Belasco, Blue Note LA, and Sid The Cat Auditorium); Largo at the Coronet (read from its ticket listing); Permanent Records Roadhouse's calendar (read from its own page; only its karaoke and other nights missing from that page are Muse's); Nico's and Peacock (Eventbrite); Game Changer Wrestling (Eventbrite); and comedy at the clubs, which comes from their own calendars and Eventbrite (comedy at Sid The Cat Auditorium is job 6). Restaurant and event accounts are on hold until the owner decides what they're for.

## How to add a show

1. **Verify** the date, time, venue and price on an official page: the venue's site, the ticket page, or the artist's site. An Instagram post alone isn't enough. If no official page exists (common at Footsie's and Solarc), say so in `note`, for example "Announced on the venue's Instagram, 2026-12-01".
2. **Add** an entry to `shows` in `config/music-shows.json`:

   ```json
   { "title": "Improvised music night", "venue": "Solarc Brewing", "weekly": "Wednesday", "time": "20:00", "cover": "Free", "note": "Announced on the venue's Instagram, 2026-12-01." }
   { "title": "Four Tet (DJ set)", "venue": "Footsie's", "date": "2027-01-16", "time": "22:00", "cover": "$25", "performers": ["Four Tet"], "link": "https://example.com/tickets", "note": "Checked on the ticket page 2026-12-01." }
   ```

   - Times are 24-hour, Los Angeles time.
   - `venue` should match a name in `config/music-venues.json` when it's one of those venues. Any other venue is shown with the name as given; for one of those, add `"neighborhood"` when the venue is in one of the dashboard's neighborhoods (the names in `config/eastside.json`, such as "Downtown LA" or "Echo Park"), so the page's neighborhood buttons can find the show. Leave it out anywhere else.
   - `link` must start with `https://`. Prefer the ticket or venue page over an Instagram post.
3. **Open one pull request per batch**, titled like "Shows: Solarc and Footsie's, week of Dec 7". Muse merges it itself (the owner's choice, 2026-12-03), but only when all of these hold:
   - **The automatic `summary` check on the pull request has finished and passed.** Wait for it; it takes under a minute. Never merge while it is still running, and never when it is red.
   - **The automatic comment flags nothing:** its "Worth a look before merging" list says nothing is flagged.
   - **Nothing is removed or replaced.** The comment shows 0 removed for every list. A batch that removes entries, even ones that are wrong, cancelled or over, is left for the owner.
   - **Only these files change:** `config/music-shows.json`, `config/galleries.json` and `config/instagram-watchlist.json`.
   - **Muse has read the pull request and the changed files back** and confirmed the change is mergeable and free of personal details. The automatic scan can't recognise the owner's details, so this reading is the only guard: the repository's history is public and can't be rewritten.

   If any of these fails, or the check or comment doesn't appear, Muse leaves the pull request open for the owner and says why in a comment. The page is rebuilt within a few minutes of the merge. The job checks the file's format and keeps the last good data if an entry is malformed.

**Which files Muse may change:** `config/music-shows.json` (shows), `config/galleries.json` (galleries and art events) and `config/instagram-watchlist.json` (its own checklist; add to it, don't prune it). To suggest a new pop-in venue, add it to `config/music-venues.json` with `"pop_in": true`, a `neighborhood`, an `address` and an https `calendar_url`. **Don't edit `CLAUDE.md`, `HISTORY.md`, `README.md`, this guide or any code**; say what changed in the pull request description instead, and the owner's other agent updates the docs. Exception: when the owner explicitly asks Muse to update this guide so the other agent can read the current arrangement, Muse may edit `MUSE.md` in its own pull request. **Muse never merges a pull request that changes this guide, suggests a venue in `config/music-venues.json`, or touches any file other than the three config files above: the owner merges those.** (Album releases were removed from the dashboard on 2026-11-29; the owner tracks them elsewhere.)

**Pull requests:**
- Start each branch from the latest `main`. Muse's first two pull requests conflicted because they were built on an older copy.
- Keep each one small and focused (one batch of shows, or one batch of galleries), and open it as soon as the batch is ready.
- Each pull request that changes `config/` gets an automatic comment listing what it adds, removes and changes, and a failed check when a file is malformed. If the check is red, or the comment lists removals the batch didn't intend, fix the branch; the comment updates on the next push.
- Commit messages and titles say what was added ("Shows: Solarc and Footsie's, week of Dec 7"), never where the list came from.

## Sources not to use automatically

- **Resident Advisor** has no public API. Third-party tools use its site's internal GraphQL endpoint, which is scraping. Muse may read RA the way a person would to find a DJ night, but nothing in this repository fetches it. The daily 19hz.info job covers many RA-listed nights.
- **DICE** has no public API. Its LA venues (Gold-Diggers, Zebulon, Permanent Records Roadhouse) already come through JamBase.
