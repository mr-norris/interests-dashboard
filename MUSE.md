# Guide for the Muse agent

Muse watches Instagram for the dashboard's owner and adds what it finds to this repository. Several sources already feed the dashboard automatically. This guide says what they cover, so Muse checks only what they can't see.

**This repository is public.** Everything in it, including commit messages, pull request titles and descriptions, and unmerged branches, can be read by anyone. Never write the owner's name, email, home location, employer, or anything about the owner's own Instagram activity (who he follows, likes or engages with). Describe sources by what they are ("Cypress Park dive bar with DJ nights"), not by how they were found.

## What is already automatic (don't duplicate it)

| Source | What it covers | Where to see what it already found |
|---|---|---|
| **JamBase** (daily) | Every LA County show by the artists in `config/live-artists.json` (except entries marked `title_only`), up to six months ahead, and the next two weeks at every venue in `config/music-venues.json` that JamBase lists | `data/jambase.json` (`events`); venue and artist IDs in `data/jambase_ids.json` |
| **Eventbrite** (each publish) | Comedy and music at Nico's (Baby Battista @ Nico's) and Club Tee Gee's Peacock comedy show; Game Changer Wrestling's Los Angeles shows | The published site's `data/eventbrite_shows.json` (it is never committed to the repo) |
| **Eater LA feed** (daily) | Restaurant openings, Eastside reviews, guides | `data/restaurants.json` |

`config/instagram-watchlist.json` marks each account with `muse`: **`watch`** (Muse's job), **`skip`** (already covered, or nowhere on the dashboard to put it) or **`hold`** (not used yet). `covered_by` says which source covers it.

## Muse's jobs

1. **Instagram-only venues** (`muse: "watch"` in the watchlist): Footsie's, Solarc Brewing, 1642, The Continental Club, Verdugo Bar, The Goldfish, Bigfoot Lodge (find the last two's handles), Old Towne Pub (home of LA Dead Night), Justine's Wine Bar and The Baked Potato. JamBase lists little or nothing at these, and none of them sells on Eventbrite. They're pop-in spots, so their nights feed **Before/After Dinner** and matter most. Add their nights to `config/music-shows.json`; regular nights go in once, as `weekly`. Confirm reported nights before adding them: Verdugo Bar's karaoke (Sundays 7 PM) and weekly comedy showcase, and Bigfoot Lodge's trivia, bingo and music nights. Not needed: The High Low (its site publishes its full calendar), 1642's Ragtime Tuesday and The Continental Club's weekly nights (already entered).
2. **Tracked artists' LA shows that JamBase misses**, including shows billed under another name (Gibby Haynes's Lodge Room night is billed "Love, Gibby"); for those, add the artist to `performers` so the show is matched to them. JamBase's misses are mostly DJ and club nights by Four Tet, Moodymann, Theo Parrish, Floating Points, 2manydjs, Madlib and Harvey Sutherland, and Despacio anywhere in the world. Before adding one, check `data/jambase.json`. If a show with the same date and venue is there, skip it.
3. **Music accounts that aren't dashboard venues** (`muse: "watch"`): Nichols Canyon Music, Bean Radio, Tana Yonas, In Sheep Clothing. Add a night only when it's a public show in Los Angeles County.
4. **Art galleries and openings** for Before/After Dinner, the section next to Date night that lists drop-in options for the next seven nights. Find galleries worth a visit, favoring the Eastside and Downtown (Chinatown, Highland Park, the Arts District, Echo Park, Silver Lake), and add them to `galleries` in `config/galleries.json`. Then add their events to `events` in the same file, keeping the list short:
   - **Add openings with an evening reception**, plus evening talks or events. Skip daytime exhibition changes, private views and anything without a public evening.
   - Give each opening its `date` and `time` (the reception's start), and the exhibition's last day as `ends`. The page shows an exhibition once, on its opening night, as "on view until …", not every night it's up.
   - **Don't set `favorite`.** The owner marks the galleries he cares most about (`"favorite": true`); their openings always get their own row, and on busy nights others may be grouped by neighborhood.
   - Check dates on the gallery's own site. Useful starting points: ART OPENINGS LA and Heavy Manners Library (`muse: "watch"` in the watchlist).

   ```json
   { "name": "Example Gallery", "neighborhood": "Chinatown", "address": "123 Example St", "link": "https://example.com", "instagram": "examplegallery" }
   { "title": "Opening: Example show", "gallery": "Example Gallery", "date": "2027-01-09", "time": "18:00", "ends": "2027-02-20", "kind": "opening", "link": "https://example.com/show", "note": "Free; checked on the gallery's site 2026-12-01." }
   ```


Not Muse's job: the venues JamBase lists (Lodge Room, Zebulon, Gold-Diggers, The Echo, Echoplex, Teragram, The Bellwether, The Fonda, Troubadour, 1720, The Wiltern, The Regent, El Rey, The Belasco, Blue Note LA); Permanent Records Roadhouse's calendar (read from its own page; only its karaoke and other nights missing from that page are Muse's); Nico's and Peacock (Eventbrite); Game Changer Wrestling (Eventbrite); and comedy, which comes from the clubs' own calendars and Eventbrite. Restaurant and event accounts are on hold until the owner decides what they're for.

## How to add a show

1. **Verify** the date, time, venue and price on an official page: the venue's site, the ticket page, or the artist's site. An Instagram post alone isn't enough. If no official page exists (common at Footsie's and Solarc), say so in `note`, for example "Announced on the venue's Instagram, 2026-12-01".
2. **Add** an entry to `shows` in `config/music-shows.json`:

   ```json
   { "title": "Improvised music night", "venue": "Solarc Brewing", "weekly": "Wednesday", "time": "20:00", "cover": "Free", "note": "Announced on the venue's Instagram, 2026-12-01." }
   { "title": "Four Tet (DJ set)", "venue": "Footsie's", "date": "2027-01-16", "time": "22:00", "cover": "$25", "performers": ["Four Tet"], "link": "https://example.com/tickets", "note": "Checked on the ticket page 2026-12-01." }
   ```

   - Times are 24-hour, Los Angeles time.
   - `venue` should match a name in `config/music-venues.json` when it's one of those venues. Any other venue is shown with the name as given.
   - `link` must start with `https://`. Prefer the ticket or venue page over an Instagram post.
3. **Open one pull request per batch**, titled like "Shows: Solarc and Footsie's, week of Dec 7". The owner merges it, and the next daily run puts the shows on the page. The job checks the file's format and keeps the last good data if an entry is malformed.

Don't edit other files. The dashboard reads only `config/music-shows.json` and `config/galleries.json` from Muse's work. (Album releases were removed from the dashboard on 2026-11-29; the owner tracks them elsewhere.)

## Sources not to use automatically

- **Resident Advisor** has no public API. Third-party tools use its site's internal GraphQL endpoint, which is scraping. Muse may read RA the way a person would to find a DJ night, but nothing in this repository fetches it.
- **DICE** has no public API. Its LA venues (Gold-Diggers, Zebulon, Permanent Records Roadhouse) already come through JamBase.
