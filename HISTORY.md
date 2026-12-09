# Interests Dashboard: history

This is the dashboard's full plan and build log, word for word, as it stood on December 1, 2026. Until then it was `CLAUDE.md`. That file had grown to about 137 KB and was written as a diary, so it was split: [CLAUDE.md](CLAUDE.md) now holds only the current state, and this file keeps the record of how things got there (research, sweeps, source checks, first-run results, superseded decisions).

How to read it:

- **It's a diary.** Later notes override earlier ones, and some sections still describe plans that changed (the two-week windows, link-only comedy, the album section). When this file and `CLAUDE.md` disagree, `CLAUDE.md` is right.
- **It's still public.** The same rules apply: no personal details about the owner.
- **New entries go under "Changes since the split"**, newest first, each with its date. Change the current statement in `CLAUDE.md` and add the why and when here.

## Changes since the split

- **December 8, 2026, Foos Gone Wild marked as an event act (owner: "primarily a variety and comedy act though they have made music"):** its entry now has `kind: "event"`, the same as Andrew Callaghan's, so its nights are not treated as concerts. Claude chose "event" over "comedy" to follow that precedent; "comedy" would also list its nights in the Comedy section, which the owner can ask for.
- **December 8, 2026, Foos Gone Wild added to the tracked artists (owner's request):** entry 74 in `config/live-artists.json`. It is a humor brand's touring live show, not a band; ticket listings bill it under this name at theaters, so it was entered as a plain artist with no title search (no extra JamBase call a day). MusicBrainz has one entry by the name, with no description. **Not checked:** what kind of night it is; it shows as a concert unless a `kind` is set. No show was entered by hand: the only listings a search found were on resale sites (rule 7), for dates already past.
- **December 8, 2026, Moistboyz added to the tracked artists (owner's request):** entry 73 in `config/live-artists.json`; one artist by this name in MusicBrainz. The owner asked for Ween and Madlib in the same message; both were already tracked, so nothing was added for them.
- **December 8, 2026, two duplicate artists removed, and the list is now checked for them:** Juicy J and Three 6 Mafia were already tracked (since November 29) when the owner asked for them again, and Claude added second entries without looking, so the list was reported as 74 when it held 72 artists. The page was not affected (both entries matched the same shows), but the count was wrong. The second entries are gone; "Three Six Mafia" was added as an `also` spelling on the original. `check_artists` in `live_music.py` now stops the job when a name is on the list twice (`tests/test_live_artists.py`). The four artists really added that day were Danzig, E-40, Lil B and Lil Ugly Mane.
- **December 8, 2026, Lil B, Lil Ugly Mane, Juicy J and Three 6 Mafia added to the tracked artists (owner's request):** entries 71 to 74 in `config/live-artists.json`.
  - **Lil B:** MusicBrainz has six artists by that name. Asked which, the owner chose The BasedGod (the Berkeley rapper); the entry carries his `mbid`.
  - **Juicy J:** MusicBrainz has a second entry by that name, an alias on one compilation. The entry carries the rapper's `mbid` (Claude's reading, since he was asked for together with his group; reported to the owner).
  - **Three 6 Mafia:** asked for as "Three Six Mafia"; entered under the name they are billed by, with the other spelling under `also`.
  - No shows were entered by hand; JamBase is asked for their dates at the next daily run (one or two calls each, once).
- **December 8, 2026, E-40 added to the tracked artists (owner's request):** entry 70 in `config/live-artists.json`. MusicBrainz has one artist by this name, so no hint was needed. Names are matched as whole words with punctuation dropped, so "E-40" and "E 40" match but "E40" would not: that spelling is listed under `also`. No show was entered by hand; JamBase is asked for his dates at the next daily run.
- **December 8, 2026, Danzig added to the tracked artists (owner's request):** entry 69 in `config/live-artists.json`. MusicBrainz has one artist by exactly this name (a US group), so no hint was needed. No show was entered by hand: JamBase is asked for the band's dates at the next daily run.
- **December 8, 2026, the chosen neighborhood buttons float while scrolling (owner asked whether selected filters could float, to turn them off and on quickly):** the button row sits near the top of a long page, so changing the filter from Comedy or Live Music meant scrolling back up. Once the row has scrolled away, a one-line bar fixed to the top of the window now holds the neighborhoods chosen this visit, plus "Clear".
  - **Only the chosen buttons float, not all eleven:** Claude's choice at first (eleven wrap to several lines on a phone and would cover the page); asked, the owner confirmed it the same day ("Keep chosen only"). **Claude's other choices, reported to the owner:** a button turned off in the bar stays there so it can be turned back on; nothing floats until a neighborhood has been chosen; the sections' own buttons don't float.
  - **Keeping the place:** a press in the bar changes the height of sections above the reader, so the page holds the section at the top of the window where it was (`changed` in `drawHoodFilters`), including through Before/After Dinner's refit a frame later. When the filtered page is too short to keep that place, the browser scrolls up to the page's new end.
  - Checked in the preview at desktop and phone widths and on the live site in Chrome's engine. **Not checked on an iPhone in Safari.**
- **December 8, 2026, The Bellwether moved to Downtown LA (owner's request):** it was entered as Studio City in `config/music-venues.json`, which was wrong; the room is just west of Downtown. Its shows now appear under the Downtown LA button in the neighborhood filter.
- **December 8, 2026, Live music became two headed sections, My Picks and Live Music (owner's request):** the section had one heading, "Live music", with two smaller ones under it, "My Picks" and "Who else is playing this week". The owner asked for the right-hand list to be called Live Music. The name he first gave for the left one would have put a personal detail on the public page (rule 1); asked, he chose to keep it as "My Picks". He also chose two full section headings over keeping "Live music" above both. The right list is now headed "Live Music" with "Next 7 days" beside it; the "Updated" time sits beside My Picks; the JamBase credit sits under both. `CLAUDE.md` still says "Live music" for the two lists together.
- **December 8, 2026, 2220 Arts + Archives moved to Historic Filipinotown (owner: "Yes, put it in Historic Filipinotown"):** it was entered as Westlake in `config/music-venues.json`; its address is 2220 Beverly Blvd. Its shows now appear under the Historic Filipinotown button. The Bellwether's entry (Studio City, which looks wrong) was left as it is.
- **December 8, 2026, the neighborhood buttons narrow every section, Live music included (owner: "the neighborhood filters should filter everything ... Confirm this for all neighborhoods"):** Live music had been left alone since the filter was built. Both of its lists now show only shows at venues in the pressed neighborhoods, and say so when there are none. The rule is recorded in `CLAUDE.md`: every section that lists places or events follows the buttons, and so must any section added later. **Sports and the two tiles stay outside it** (Claude's reading of "everything", reported to the owner): teams, weather and words have no neighborhood, so a button would only empty them.
  - **A known gap:** a show's neighborhood comes from its venue's entry in `config/music-venues.json`. A tracked artist's show at a room off that list has none and drops out under any button. Hand-entered shows can now carry a `neighborhood` (the Gatta Morta show at The Moroccan Lounge has "Downtown LA"); JamBase and 19hz shows at unlisted rooms cannot.
  - **Checked for all eleven buttons**, in the preview and on the live site: with each button pressed, every row left in Before/After Dinner, Movies, Comedy, My Picks and "Who else is playing this week" was at a venue in that neighborhood and no row that belonged was missing (compared against the unfiltered lists and the neighborhoods in the data files), and Restaurants, Quick Bites and Drinks showed three cards, or all there were, from that neighborhood only.
  - **Found while checking, not changed:** The Bellwether is entered as Studio City in `config/music-venues.json`, which looks wrong (it is just west of Downtown); and 2220 Arts + Archives, at 2220 Beverly Blvd, is entered as Westlake, though that address is usually called Historic Filipinotown, so its shows don't appear under that button. Both are the owner's to decide.
- **December 8, 2026, Los Feliz added as a neighborhood and filter button (owner: "Add Los Feliz as a filter"):** on December 7 the owner had chosen only the Eastside's eleven neighborhoods as buttons, leaving out Hollywood, Fairfax, Los Feliz and Pasadena. Los Feliz is now the twelfth neighborhood in `config/eastside.json`, which gives it a button (eleven buttons, since Cypress Park and Glassell Park share one). Hollywood, Fairfax and Pasadena still have none.
  - **It was added as a neighborhood, not as a button only** (Claude's choice, reported to the owner): the buttons are built from that file, and this way the Restaurants, Quick Bites and Drinks lists can take Los Feliz places later. A side effect is that Eater LA stories naming Los Feliz now count as Eastside under "Not on your list yet".
  - **What the button shows today:** only the American Cinematheque's Los Feliz 3 (22 screenings that week). No restaurant candidate, quick bite, bar, comedy club, music venue or gallery on the lists is in Los Feliz; the entries with a Los Feliz Blvd address are in Atwater Village.
  - **Movies needed a change:** the filter went by cinema, and the Cinematheque is one cinema with theaters in Santa Monica, Hollywood and Los Feliz, so it had no neighborhood. `config/repertory.json` now names each theater's neighborhood (`theater_neighborhoods`), and `repertory.py` writes `hood` on every screening (`add_hoods`, with tests). The same rule was applied to the schedule already fetched that day, with no outside request, so the button worked before the next daily run.
  - **Also confirmed that day:** Vidiots shows under the Eagle Rock button, which had been waiting on the first daily run after the filter was built.
- **December 8, 2026, Gatta Morta tracked, with two shows entered (owner: "Add Gatta Morta to the list of favorite bands and note their upcoming show"):** the band (Buzz Osborne of Melvins, JD Pinkus of Butthole Surfers, Coady Willis of Big Business, Clinton Jacob of Mr. Phylzzz) is the 68th entry in `config/live-artists.json`. MusicBrainz has one artist by the name, so no hint was needed. Their first US tour was announced that day, with two dates in the dashboard's area, both entered in `config/music-shows.json`: **February 12, 2027 at Alex's Bar, Long Beach** (8 PM and $25, from a third-party events listing; 21+; no ticket link yet) and **February 20, 2027 at The Moroccan Lounge** (9:30 PM, from Live Nation's listing, which the row links to). Neither venue is on the venues list, so both show only under My Picks. The Moroccan Lounge's own site hadn't listed the show yet; general sale opens December 11, so the time, price and Long Beach ticket link are worth a re-check after that. The Long Beach row carries the city in its title, because a hand-entered show's venue must match JamBase's bare venue name for the two not to show twice.
- **December 8, 2026, Quick Bites list approved: 67 places (owner: "Confirm these and then add a new issue with the remaining ones in the list"):** an agent researched a shortlist of 92 from Eater LA and Infatuation neighborhood guides and each place's own site, checking each against a map listing. **The map lookups stopped partway through when the research tool's free daily credits ran out; no credits were bought.** 67 places were confirmed open at their address on a map listing that day and went into `config/quick-bites.json`; the owner approved those as a group, and they were not re-checked entry by entry.
  - **Of the 67:** 34 were also confirmed by a guide or their own site, 32 rest on the map listing alone, and Alejandra's Quesadilla Cart has two addresses in print. 15 have no Website link. None is also a restaurant candidate, a bar on the Drinks list or a venue.
  - **Shown to the owner as weak, and added anyway:** Alejandra's Quesadilla Cart (address), Afuri Ramen (table service, can pass $25; both suggested as omissions), Silverlake Ramen and El Huarachito (seated), El Atacor #1 (the branch known for potato tacos may be another), and The Great White Hut, LA Tacos & Kabobs, Cypress Best Burgers and Viet on Fletcher (known only from the map listing). Prices, counter versus table service and cash-only status were not verified for any place.
  - **Issue #35 holds the rest:** 25 researched places with no map check (Highland Park 9, Downtown LA 8, Atwater Village 4, Eagle Rock 3, Glassell Park 1), about 25 names never looked up, five border or unresolved places (Tomato Pie Pizza Joint on Hyperion among them), and the places found closed. Highland Park and Atwater Village have no Quick Bites until that check is done.
  - **Left out as outside the eleven neighborhoods:** Virgil Village (Courage Bagels, Sqirl and others), Los Feliz, Boyle Heights and East LA.
- **December 8, 2026, Drinks back under Before/After Dinner, and a new Quick Bites section under Restaurants (owner: "Put the Drinks section back under Before/After Dinner. Create a new section under Restaurants called Quick Bites"):** the one-day row of three columns is gone. The page now has two rows of two: Restaurants beside Before/After Dinner, then Quick Bites beside Drinks, with Movies and Comedy as the third row. Before/After Dinner is fitted to the Restaurants cards again.
  - **The owner's choices for Quick Bites that day:** casual counter spots priced `$` to `$$`; any time of day (not evenings only); and, instead of filter buttons, "a search option for types of food: Tacos, Burgers, Pizza, Sandwiches, Noodles".
  - **How:** `fetchers/quick_bites.py` and `config/quick-bites.json`, built on the Drinks job: its list check and weekly pick were made reusable (`check_list`, `week_of_picks` in `drinks.py`; the Drinks data came out identical after the change), and the page's Drinks code became `renderPicks`, which draws both sections. The job runs in the daily run and the config rebuild, and the health check and pull-request summary know the file. The search is a text box with the five kinds as suggestions; it matches kinds of food, the card label, name, note and neighborhood, so it also finds things outside the five ("dumplings").
  - **The list starts empty.** The section went live with "No places on the list yet." while a shortlist was researched for the owner's approval. The search and Refresh were tested in the local preview with sample rows that were never committed.
  - **Code size:** `assets/app.js` passed 1,500 lines with this change (about 1,520), the point the guide sets for splitting it. Not split yet.
- **December 7, 2026, Drinks, Restaurants and Before/After Dinner in one row of three (owner: "Let's have three columns on one row: Drinks, Restaurants, Before/After Dinner"):** Drinks had a full-width row of its own under the other two, built that morning. It is now the left of three equal columns, with its three cards stacked like the restaurant cards. Under 1000 px wide Before/After Dinner drops below the two card columns, and under 700 px all three stack in that order. Before/After Dinner's list is now fitted to the taller of the two card columns (usually Drinks, which has its buttons above the cards) instead of the restaurant cards alone. Only `index.html`, `assets/style.css` and the fitting code in `assets/app.js` changed.
- **December 7, 2026, Mount Washington left out (owner: "Leave it out"):** asked whether Mount Washington should be a neighborhood filter, a check found nothing on any list there (no restaurant candidate, bar, venue, cinema, club or gallery), so a button would always be empty, and it is not one of the Eastside neighborhoods. The owner chose to leave it out. If it is wanted later, the suggested form is a twelfth neighborhood in `config/eastside.json` sharing the "Cypress & Glassell Park" button through `filter_button`; no search for places there has been done.
- **December 7, 2026, Cypress Park and Glassell Park share one filter button (owner: "Combine the Glassell Park and Cypress Park filters into one called Cypress & Glassell Park"):** the neighborhood filter now has ten buttons. Both entries in `config/eastside.json` carry `filter_button: "Cypress & Glassell Park"`; neighborhoods with the same label share a button, and `date_night.py` now writes each button as a label with the neighborhoods it covers. Pressing it shows both neighborhoods' places (4 restaurants, 8 bars, and the nights at Footsie's, Permanent Records Roadhouse, Solarc Brewing and Verdugo Bar). **Only the filter changed:** the two stay separate neighborhoods on cards, in the weekly picks' spread and in matching, and no list was edited.
- **December 7, 2026, neighborhood buttons in alphabetical order (owner: "Put the neighborhood filters in alphabetical order"):** the eleven buttons were in the order `config/eastside.json` lists the neighborhoods (the order they were added). The page now sorts them by name, so the config's order no longer matters; nothing else changed.
- **December 7, 2026, Drinks section built and its list approved (issue #28; owner: "All 76"):** a new full-width row under Restaurants and Before/After Dinner shows three Eastside bar picks a week, with Wine bars, Cocktails, Beer and Bars buttons and Refresh. The owner's choices that day: its own full-width row there; three picks a week with Refresh (not the whole list); the Eastside's eleven neighborhoods; **four types, not the two the issue first asked for**, so breweries and neighborhood bars have a place; and it follows the neighborhood filter (#27).
  - **How:** `fetchers/drinks.py` picks from `config/drinks.json` with no outside request and writes `data/drinks.json` and `data/drinks_pool.json`. It runs in the daily run and the config rebuild, and the health check and pull-request summary know the file. The weekly pick spreads over neighborhoods and types; the buttons and Refresh draw in the browser.
  - **The list:** an agent researched 76 places (28 already on the dashboard as pop-in venues, restaurant picks or the Lincoln Heights bars from #34; 48 new) using map listings and guides from Eater LA, Time Out and The Infatuation. Shown the shortlist with two suggested omissions, the owner chose all 76. **It was not re-checked entry by entry.** All 76 were open at their address on a map listing that day; 44 also had a guide or their own site behind them, 30 the map listing alone, 2 were unresolved.
  - **Weak spots, all recorded in the entries' `checked` notes:** Bar Sawa is an eight-seat omakase counter booked by reservation. The 1917 at San Antonio Winery closes by 4 or 5 PM (found in #34). Jōdo Saké Bar is at 2126 W Temple St by its own site and map listing, while one guide prints a Union Station address. Plush Cellar reads as new on its map listing, against "since 1962" recorded in #34. Bar Besito shares its address with a second listing, "Bar Siesta". Nico's has two listings in one suite (Nico's and Baby Battista). Ten restaurant picks are listed without a check that they seat guests for drinks alone. Zebulon and The Continental Club are a concert venue and a club on many nights. Ototo and Jōdo are sake bars filed under wine. Thunderbolt is filed under Historic Filipinotown though some guides say Echo Park. Highland Park Brewery's entry is its Chinatown taproom. The Grant, Crawfords and Seven Grand rest on 2023 or 2024 guides plus the map listing.
  - **Websites:** 39 listings gave a plain `http` address; 36 answered on `https` and keep a Website link. Verdugo Bar and The Hermosillo didn't answer, and Red Lion Tavern's site refused the check (it keeps the link from its restaurant entry). 14 bars have no Website link.
  - **Left off the shortlist to hold its length, still open to add:** Akbar, Drugstore Cowboy, The Douglas, The Short Stop, Gold Room, Spirit House, The Offbeat Bar, The Arroyo Club, Highland Park Bowl, Lucky Tiki, Relentless Brewing, Talon Tap & Wine, Spoke, Link N Hops, Golden Gopher, Arts District Brewing, Lynx. **Found closed:** The Ruby Fruit, Hyperion Public, Tilda, La Fe, Sunset Beer Co, Button Mash, Block Party, The York, Eagle Rock Brewery, Genever, Enoteca Del Re. The full shortlist and ruled-out list are on the issue.
- **December 7, 2026, neighborhood filter built (issue #27; owner's answers the same day):** a row of eleven buttons under the tiles, one per neighborhood in `config/eastside.json`, narrows Restaurants, Before/After Dinner, Movies and Comedy. The owner chose: **only the eleven buttons** (no Elsewhere button and no extra neighborhoods, knowing Movies then matches only Vidiots and Comedy five clubs); **an empty section keeps its heading and a short line** instead of hiding; **the choice is not remembered** between visits; and **Drinks (#28) joins the filter** when it is published. Settled earlier on the issue: with neighborhoods pressed, Restaurants shows three places drawn at random from those neighborhoods and Refresh draws more; Live music and Sports are left out. Before/After Dinner's own filters apply together with it.
  - **How:** one naming rule, `eastside_hood` in `fetchers/common.py`, so the page only compares names. `live_music.py`, `comedy.py` and `repertory.py` write `hood` on each venue, club and cinema, `art.py` on each art row, and `date_night.py` writes the button list. No config was edited: "Downtown LA (Fashion District)" and "Elysian Valley (Frogtown)" still read that way in the venue files and are mapped by the rule. No new source and no outside request.
  - **Known limits:** Lyric Hyperion, Nico's and Club Tee Gee comedy comes from Eventbrite, which only exists on the published site, so the local preview shows none. The Upstairs had no shows listed that week. On a phone the eleven buttons take six rows.
  - **First run:** the cinemas' `hood` is written by `repertory.py`, which reads the cinemas' sites, so Movies under the filter was empty for every neighborhood until the next daily run; the other sections were refreshed straight away by running the config rebuild by hand.
- **December 7, 2026, The Airliner added as a pop-in venue (issue #34; owner: "Yes, add it"):** the Lincoln Heights bar at 2419 N Broadway (cocktails, natural wine, Asian bar food, and an upstairs sound room) is the 40th venue in `config/music-venues.json`, with `pop_in: true`. **No new source was needed.** Checked that day: JamBase has a venue page for it with six upcoming concerts (December 7, 8, 13 and 15, February 16, March 26), and 19hz.info's listing had four club nights in the next two weeks (December 11, 12, 18, 19) under "The Airliner (Los Angeles)", which the venue-name rule matches. The two barely overlap: bands on one, DJ nights on the other. JamBase cost: one or two calls, once, to resolve its ID; it then rides in the second venue batch (40 venues, batches of 25), so no extra daily calls. **Not used:** its own calendar page (`barairliner.com/upcoming-events`) is stale, its newest events being from December 2025, and its robots.txt disallows the calendar's feed formats; Resident Advisor has a club page for it but is ruled out; its older events linked to several ticket sellers (DICE, Posh, Eventbrite), so there is no one organizer to follow. The hours on its site (Tuesday to Saturday) may be stale too, since JamBase lists a Monday show. **Muse:** it is under `needs_handle_verification` in the watchlist, and MUSE.md asks Muse to add only what the two sources miss (karaoke, comedy). Its shows arrive with the next daily run; the JamBase ID is not pinned, so if the job reports the name as ambiguous or unresolved, add `jambase_id`.
- **December 7, 2026, Lincoln Heights restaurants and bars sweep (issue #34; owner: "All three"):** Lincoln Heights had no restaurant candidate. A sweep (a map listing of the area's restaurants and bars, The Infatuation's Lincoln Heights page, Eater LA's "24 hours in Lincoln Heights" of May 2025, and each place's own site or booking page) found three that fit, and the owner took all three. The list is now 115 entries, 114 active, and Lincoln Heights has 3.
  - **Zizou** (2425 Daly St): French-Moroccan restaurant and wine bar with a garden patio; `$$`; OpenTable; dinner Wednesday to Sunday; opened June 2024, so proven. The Infatuation (7.2, August 2025) rates the wine and patio above the food. No site of its own, only Instagram.
  - **Mazal** (110 N San Fernando Rd): Israeli vegetarian small plates; `$$`; dinner Wednesday to Sunday; opened November 2020. **Booking is by phone:** the Resy link on its own site is dead, and OpenTable lists it without taking bookings. It sits on the western edge by the river, next to Cypress Park; Eater LA, The Eastsider and its ZIP put it in Lincoln Heights.
  - **Trattoria Daly** (2423 Daly St): neighborhood Italian; `$$`; phone; closed Mondays. **Thinly sourced:** no press review, opening date, booking link or site of its own was found, only Yelp, a map listing, a food-forum post from April 2025 and delivery menus. Tagged proven because it was open by April 2025; the owner added it knowing this.
  - **Borderline, not added:** Moo's Craft Barbecue (2118 N Broadway; Michelin Bib Gourmand 2026), which is counter service, open Thursday to Sunday, 11 AM to 7 PM or until sold out.
  - **Ruled out:** The 1917 Wine Bar & Bistro at San Antonio Winery (closes by 4 or 5 PM), Yumami (closes at 7 PM), Almaya (`$`), Seedy (breakfast and lunch). A dozen taquerias and daytime places were skipped on their guide descriptions without being checked one by one; they are named on the issue.
  - **Bars, held for the Drinks section (#28), not added anywhere:** The Airliner (2419 N Broadway; cocktails, natural wine and Asian bar food, with DJs and live performers upstairs; the one that could also be a pop-in venue, once a source for its nights is found), Zizou (also a wine bar), Benny Boy Brewing (1821 Daly St; beer and cider, so neither of #28's filters), Barbara's at the Brewery (620 Moulton Ave #110), Plush Cellar (2420 Daly St) and The Office Bar & Grill (2412 N Broadway). Footsie's, which The Infatuation files under Lincoln Heights, stays under Cypress Park.
  - **Found on the way:** CLAUDE.md's Silver Lake count was one short (21 candidates, not 20); corrected.
- **December 7, 2026, Frogtown restaurant sweep: nothing more to add (issue #33; owner: "Neither, close it"):** asked to fill out Frogtown, a sweep found no dinner restaurant beyond the four already listed (Loreto, Lingua Franca, Justine's Wine Bar, Salazar). Sources: The Infatuation's Frogtown page, Time Out's and Locale Magazine's guides (September 2026), a map listing of restaurants in the area, Eater LA's Frogtown stories, and each place's own site. **Two borderline places, which the owner declined:** Zebulon's own kitchen (socca, 7-inch pizzas at $11 to $13, tacos at $6, fish and chips at $20; dining Sunday to Thursday 6 to 10 PM, Friday and Saturday to 11 PM, per its menu dated April 29, 2026), which is bar food below the list's `$$` minimum, and Spoke Bicycle Cafe (3050 N Coolidge Ave), a daytime cafe and beer garden whose own site disagrees with itself on evening hours. **Ruled out:** Mariscos Za Za Zá (lunch only, Wednesday to Sunday until 3:30 PM), Wax Paper (daytime sandwich counter), Il Capriccio Frogtown Pizzeria (closed permanently), Bruce (a pop-up at various Eastside wine bars, no fixed address), Frogtown Brewery (a bar, for the Drinks section in #28), Just What I Kneaded and La Colombe (bakery and coffee), and Restaurante Tierra Caliente and Lemon Poppy Kitchen (across the river in 90065, not Frogtown). A "Frogtown Tavern" that turns up in searches is in Pennsylvania. **Still not settled:** Salazar's hours. Re-sweep only when a new opening is reported; the Eater LA feed's "not on your list yet" line already watches for Frogtown and Elysian Valley stories.
- **December 7, 2026, Salazar added as a fourth Frogtown candidate (issue #30; owner: "Yes, add Salazar"):** 2490 Fletcher Dr, Sonoran-style Mexican grill on a large patio, `$$`, tagged proven (opened 2016), booked through Resy, walk-ins accepted. Checked that day: its own address (`salazarla.com`) opens a link page with the address, "this Frogtown outpost" and a Reservations link to Resy; Resy lists it in Frogtown at its `$$` level with tables on offer that week; Yelp's page was updated December 2026. **Not confirmed:** its hours (the link page says to check Google; two listings disagree about Mondays). **Worth knowing:** The Infatuation's 2022 review rates it 7.2 and says the food went from excellent to average while the patio stayed great; the owner asked for it knowing it was unchecked, and the entry's `checked` note records this. The list is now 112 entries, 111 active, and Frogtown has 4. The other Frogtown places seen (Mariscos Za Za Zá, Spoke Bicycle Cafe, Wax Paper, Frogtown Brewery) were not added, and issue #30 was closed.
- **December 7, 2026, three Frogtown restaurant candidates (issue #30, owner's list):** Loreto (1991 Blake Ave; Mexican seafood; $$$; SevenRooms), Lingua Franca (2990 Allesandro St; Californian, on the river path; $$$; OpenTable; closed Tuesdays) and Justine's Wine Bar (2029 Blake Ave #102; natural wine and vegan Italian; $$; walk-in). Each was confirmed open and in Frogtown on its own site that day, with Yelp pages updated December 2026; all three opened in 2023, so they are tagged proven. The list is now 111 entries, 110 active, and Frogtown has 3. **Judgment calls:** Loreto is $$$ although OpenTable puts it in its top price band, because this list's $$$$ places are tasting menus and omakase counters; Justine's $$ comes from a wine-guide listing and reviews, not from menu prices. **Justine's is in two lists on purpose** (owner): it is also a pop-in venue, so it can show under Restaurants, Before/After Dinner, or both. Its own site is `justines.shop` (the address in `config/music-venues.json`, `justineswinebar.com`, didn't respond in November) and says it has jazz and lasagna every Sunday, which is not entered as a weekly night. **Other Frogtown places seen, not added and not checked** (for the owner to choose): Salazar (2490 Fletcher Dr, Sonoran grill with a patio), Mariscos Za Za Zá (Loreto's daytime sister at the same address), Spoke Bicycle Cafe, Wax Paper (sandwiches) and Frogtown Brewery; the last three are daytime or `$` places that wouldn't fit the list's rules.
- **December 7, 2026, Sports moved to the bottom of the page (issue #31, owner):** the Sports section now comes after Live music, just above the footer. Only `index.html` changed: the two section blocks swapped places. Nothing in `assets/app.js` or `assets/style.css` depends on the order (sections are found by id).
- **December 7, 2026, Lincoln Heights added to the Eastside (owner: "Add Lincoln Heights as a neighborhood"):** `config/eastside.json` now has eleven neighborhoods. It came up in issue #29, where Keystone Art Space and Gallery SADE turned out to be there. It is matched under that one name (zip 90031, from general knowledge, unverified like the others). No restaurant candidate is in Lincoln Heights yet, so it changes nothing in Restaurants until one is added; an Eater LA story naming it now counts as Eastside.
- **December 7, 2026, art outside the Eastside stays (owner: "These should still appear in the Art section"):** asked about the galleries filed under Fairfax, Hollywood, Mid-Wilshire, Beverly Grove and Culver City in issue #29, the owner said they stay in the Art list. Nothing changed on the page (it never filtered art by area); the decision is recorded so the neighborhood filter (#27) doesn't drop them when no neighborhood is selected.
- **December 7, 2026, neighborhoods and addresses for the art galleries (issue #29, for the neighborhood filter in #27):** 34 of the 45 entries in `config/galleries.json` had no neighborhood and most of those no address, so an art row couldn't be filed by neighborhood. Each gallery's Los Angeles address was looked up once, by hand, on its own site (contact or info page; no job reads these pages and no geocoding service was used). **Now 41 have a neighborhood and 39 an address.** Names were tidied to the page's: "Chinatown" (Charlie James, MutMuz) and "Arts District" (The Box LA) became Downtown LA, "Fairfax District" became Fairfax, and Hauser & Wirth's "Downtown LA and West Hollywood" became Downtown LA with the second space in its note. Eastside ones were decided from the street, not the ZIP: Glassell Park (GGLA, Philip Martin, both on Verdugo Road), Cypress Park (la BEAST), Highland Park (La Loma), and Lincoln Heights, which is not one of the ten, for Keystone Art Space and Gallery SADE. **Outside the Eastside the names are conventional labels, not surveyed boundaries**, and a few sit on a line: the La Brea galleries are split Fairfax (Fahey/Klein, BEYOND THE STREETS), Hollywood (Moskowitz Bayse) and Mid-Wilshire (Roberts Projects); Parker Gallery (6700 Melrose) and One Trick Pony (1187 N Western) are filed under Hollywood; the Western Avenue cluster (Zwirner, OCHI, Wilding Cran, FERNBERGER) is Melrose Hill, the name those galleries use; BLUM (2727 S La Cienega, a Los Angeles address) is filed under Culver City, the name its district goes by. **Four have none, on purpose (rule 9):** ALLGORITHIM (its site gives only "Los Angeles, by appointment", and three outside listings give three different addresses), Danziger Gallery (Los Angeles by appointment, no street address), Fellowship Gallery (its site now says it has no fixed gallery and lists only London and Marrakech) and Various Small Fires (its site shows only a mailing address). The Box LA (closed) and WEBBER (its site says Arts District, no street number) have a neighborhood but no address. Found on the way: OCHI moved to 605 N Western in 2025, and BLUM's site still lists its La Cienega address although its owner was reported to be stepping back from running a gallery. **Per-event neighborhood:** an event may now carry its own `neighborhood`, which overrides its gallery's; it is set on the four events at Hauser & Wirth and François Ghebaly, whose two Los Angeles spaces are in different places. `art.py` rewrites a sub-area to its Eastside neighborhood using `config/eastside.json`, refuses an empty or non-text value, and lists galleries and upcoming events with none in the job output (today: the four galleries, and ALLGORITHIM's two shows). **To keep it from coming back:** MUSE.md asks for both fields on every new gallery and an event's own neighborhood where the gallery's doesn't apply, and the pull-request summary flags a new gallery missing either and a new event that ends up with none, which means Muse doesn't merge that batch itself. Tests: `tests/test_art_neighborhoods.py` and new cases in `tests/test_pr_summary.py`.
- **December 7, 2026, Andrew Callaghan and Channel 5 added to Muse's run (owner: "This should also be added to the Muse run"):** MUSE.md job 2 now asks Muse to watch both accounts for LA dates (screenings, pop-ups and appearances as well as tour dates), checking `data/jambase.json` first, and to add shows with `performers: ["Andrew Callaghan"]` so they land in My Picks. Their Instagram handles weren't verified here, so rather than guess (several unrelated accounts share "Channel 5") both went under `needs_handle_verification` in `config/instagram-watchlist.json`, for Muse to find, verify against an official site link and move to `accounts`. It's part of the Wednesday broader run, not the Friday light run.
- **December 7, 2026, Andrew Callaghan and Channel 5 added to My Picks (owner: "so if/when they hold an event it's included there"):** one entry, `Andrew Callaghan` with `also: ["Channel 5"]`, `match_title: true` and `kind: "event"`. His LA shows are billed "Channel 5 Live with Andrew Callaghan" (The Regent) and "Andrew Callaghan All Gas X Channel 5 'Carnival'" (variety nights with rappers, bands and video screenings), found by a web search the same day. JamBase's artist search asks only for concerts, so the title search (about one more JamBase call a day) is there to catch shows JamBase files under another type. MusicBrainz has one Andrew Callaghan; "Channel 5" is ambiguous there (a German 1980s pop group, a Belgian dance act), so it is only matched as words in the title or lineup of shows found by the other searches. Kind `event` keeps his shows unlabeled in My Picks and out of the Comedy section; at a pop-in venue one would sit under Misc. Checked against sample titles: both billings match; "Channel 50" and "Channel 5ive" don't.
- **December 7, 2026, Live music's left list renamed "My Picks" (owner):** it was "Your favorites in town". Its expander now reads "N more picks" (was "N more of your favorites"). Only the labels changed; the list is still every upcoming show by a tracked artist.
- **December 7, 2026, Frogtown added to the Eastside (owner: "Add Frogtown to the list"):** `config/eastside.json` now has ten neighborhoods; Frogtown is matched under that name and as Elysian Valley (zips 90039 and 90065, from general knowledge, unverified like the others). It had been left out on purpose. The owner added it while answering the neighborhood-filter issue (#27), where leaving it out would have dropped Zebulon, Justine's Wine Bar and The Elysian from a Frogtown filter. Effects now: Eater LA stories naming Frogtown or Elysian Valley count as Eastside ("The Elysian" alone doesn't match), and a restaurant candidate may be placed in Frogtown, though none is yet.
- **December 2, 2026, weekly cleanup of the hand-kept lists (owner: "Yes, add it"; pushed December 3):** the owner asked whether the daily runs overwrite their data (they do, from each source's full list of upcoming shows, which loses nothing) and noted that what Muse adds from Instagram only ever accumulates. Nothing removed a one-off show or an art event once it had passed. `fetchers/cleanup.py` now does, on Mondays, as the last step of the daily run: one-off shows in `config/music-shows.json` dated more than 14 days ago, and events in `config/galleries.json` whose last day (`ends`, or `date` without one) was more than 14 days ago. The day and the 14 are in `config/cleanup.json`.
  - **Why it wasn't urgent:** on this date the two files were 7 KB (18 shows: 13 weekly, 5 one-off) and 26 KB (44 galleries, 42 events), with nothing past yet, and the page never sees past entries because `live_music.py` and `art.py` drop them. The cost was only longer files to hand-edit and for Muse to add to.
  - **Left alone on purpose:** weekly nights (even one whose `ends` has passed), galleries, exhibitions with no `ends` (the closing day isn't known), and entries whose dates can't be read. Finished-looking ones are listed in the job output. Past `skip` dates inside a weekly night are not trimmed.
  - **How it edits:** the entries are multi-line objects, so the script finds each entry's exact span in the text and cuts it out, leaving every other character as written; it then parses the result and compares it with the intended list, and writes nothing on any difference. Tried in memory on the real files with a pretend date two months ahead: 2 shows and 39 events cut, no other line changed.
  - **How it commits:** its own step after "Commit data", its own commit, pushed with a plain rebase. The data commit's push uses `-X theirs` (this run's data wins a clash), which must never be applied to a hand-kept file, since it could silently drop an entry Muse or the owner had just added next to a removed one. On a clash the cleanup commit is dropped and the next Monday tries again. This is the first job that writes to `config/`.
  - **Pushed a day late:** the work was built and tested on December 2 but left uncommitted in the local checkout, so nothing ran it. It was found on December 3 during a review of loose ends and landed then (owner: "Land cleanup first"), merged with that day's changes to the Muse sections of CLAUDE.md and MUSE.md. Its first scheduled run is Monday, December 7.
  - **Not done:** the repository's own growth from hourly and daily data commits (about 760 KB in its first six days, roughly 45 MB a year at that rate). The owner was told; it is well inside GitHub's limits, and the fix (publishing data from the workflow without committing it) is a larger change.
- **December 2, 2026, 19hz.info reader built (owner: "Yes, build it"):** `fetchers/nineteen_hz.py` reads 19hz.info's Southern California listing once a day and keeps only shows that bill an artist in `config/live-artists.json`; `live_music.py` adds them to Your favorites in town.
  - **Why the matching is stricter here:** on an electronic-music listing, plain whole-word matching would take "Boris Brejcha" (a techno DJ who plays LA often) for the band Boris. So a name counts only when it stands as its own billed act, next to a separator or with only filler words around it. Inside a name, "&", "+" and "and" are interchangeable. The other sources still use whole-word matching and have the same weakness in principle; that wasn't changed.
  - **Scope the owner approved:** tracked artists only, at any venue in the area. The listing's other 300-odd LA events are not added to Who else is playing this week, which would flood it.
  - **First real run:** the job's Python client read the page with no block (451 events, 338 in the area). The only tracked show was Thundercat at the Hollywood Palladium on December 5, which JamBase already had, so no row was added that day. No near misses and nothing outside the area.
  - **Tested with made-up rows:** a duplicate of a JamBase show is skipped; a venue in the config gets its config name; another venue shows as "Venue, City"; an `any_location` artist's San Diego night is kept; an artist no longer on the list and a past date are dropped.
  - **Also added:** the step in `daily.yml` (after venue pages, before live music); a freshness check and an events-count check in `health.py`, so a layout change shows as a drop; `tests/test_nineteen_hz.py`; and a footer credit, "Club nights from 19hz.info". The site asks for no credit; it's a courtesy to a volunteer-run listing.
  - **Not done:** multi-day events and titles saying "festival" are skipped, so a tracked artist on a festival bill won't show from this source unless marked `allow_festivals`. 19hz rows carry no lineup beyond the title.
- **December 3, 2026, the page rebuilds when a config file changes (owner: "Yes, build it"):** the owner asked to cut the lag between runs. Measured that day: the daily fetch takes about 75 seconds at 12:23 AM, Muse runs at 9:36 AM, and its entries then waited twice, first for the merge and then for the next daily run, because nothing rebuilt the page when `config/` changed. Pull request #22 was opened at 11:04 AM on December 2, merged at 7:31 AM on December 3, and would have reached the page at 12:23 AM on December 4, about 37 hours after Muse found the entries. `config.yml` now runs on any push to `main` that touches `config/`: it re-runs `comedy.py`, `art.py`, `date_night.py` and `live_music.py` (none calls an outside site), commits and publishes. Decided against: a second daily fetch (it would double the requests to sites read once a day, several against their terms, for listings that rarely change within a day) and merging Muse's pull requests automatically (the repository is public and the review catches personal details and removed entries). Offered and not built: a check on Muse's pull requests that summarizes what was added and removed; a second, late-afternoon Muse run is set on Muse's side.
- **December 3, 2026, Bigfoot Lodge searched under both of its JamBase entries (owner: "Why not just add both?"):** JamBase has "Bigfoot Lodge" (`jambase:360575`) and "The Bigfoot Lodge" (`jambase:393924`) at 3172 Los Feliz Blvd, and nothing here says which carries its shows. A venue's `jambase_id` can now be a list; every ID is searched and its shows take the config name. Extra IDs ride in the existing venue batches, so the daily calls stay at 8. If both entries list the same show (same start and title), one row is kept. The format is checked by `venue_jambase_ids` in `common.py`, which `live_music.py` also runs, so a malformed ID fails the pull-request check and stops the JamBase job before any call. Checked with JamBase stubbed out, not against the real service; a hand-entered night at the bar still wins over a JamBase show there the same night.
- **December 3, 2026, LACMA's JamBase ID set (owner: "Yes, set it"):** the job had searched JamBase for "LACMA" and found no exact name, reporting the closest as "Los Angeles County Museum of Art (LACMA)" (`jambase:65412`) and "David Geffen Galleries at Los Angeles County Museum of Art (LACMA)" (`jambase:14202742`). The first is now `jambase_id` in `config/music-venues.json`, so the venue is included in the daily venue search without a lookup call. Whether JamBase lists Jazz at LACMA or Latin Sounds won't be known until the 2027 seasons; the Geffen Galleries entry is not searched. Bigfoot Lodge is still unmatched: JamBase has two entries at its address and nothing here says which carries its shows.
- **December 3, 2026, JamBase's daily calls checked (a false alarm):** the runs of December 2 and 3 used 14 to 16 calls against the usual 7, which at that rate would have reached the 600 stop on a monthly plan. Comparing `data/jambase_ids.json` before and after each run showed the extra calls were one-time ID lookups: six museums on December 2, and four artists plus Largo and Sid The Cat on December 3. The steady figure is 8 a day, up from 7 because the resolved venues passed 25 and now take two batches. A run with JamBase stubbed out confirmed it: 3 tracked-artist batches, 1 worldwide, 2 title searches, 2 venue batches. The first weekly sweep, with one venue batch, cost about 5 calls. Projected for a month on the Developer plan: about 240 daily calls plus about 35 for sweeps, roughly 275 of the 600 stop. `jambase.py` now prints what each run's calls were for and stores it as `calls_by_purpose`, so this can be read from one run instead of reconstructed.
- **December 3, 2026, 19hz.info nights at the owner's venues are kept (owner: "For stuff found on 19hz, keep any night at a venue on the list"):** this reverses the December 2 rule that nothing from 19hz goes in "Who else is playing this week". The reader already downloaded the whole listing and dropped everything not billing a tracked artist; it now also keeps events at a venue in `config/music-venues.json` (exact name apart from case, punctuation and a leading "The"; city in the area; no festivals). No extra requests.
  - **What it adds, measured on that day's listing (473 events):** 43 events at 13 of the venues, months ahead; 12 in the seven-day window, of which 9 were already on the page from JamBase and 3 were on it from no source (Machine Club at Club Tee Gee, a dance party at Zebulon, Demola at Teragram Ballroom). JamBase supplied 71 of that week's 99 rows, so 19hz is a supplement, not a replacement. It lists nothing at the Instagram-only bars.
  - **Doubles:** a venue night is skipped when a row already there that night shares a billed name (`billed_alike`, the check the concert cross-check already used), not merely because the venue has a show. The owner asked for any night, and a late club night after an early concert is the case 19hz is for. The first run showed it: The Echo on December 7 has two rows at 7 PM, JamBase's "Gabriela Bee" and 19hz's "Midwxst". The owner confirmed the same day that this is right: "Echo often has two shows in one night, list both."
  - **Not previewed locally:** no page code changed (the rows have the shape 19hz rows already had), and the local checkout held another session's uncommitted work, so the result was checked in the data and on the live site.
- **December 3, 2026, JamBase will not lapse (owner):** "I'm going to pay for the developer account." He adds the card himself; nothing here handles payment details. The plan's terms as checked on November 29 (section 5): $0 a month for non-commercial use with 1,000 calls included, then $0.05 a call billed as overage with no cap on JamBase's side. The job's 600-call stop and its fail-closed quota check are unchanged, so the expected bill is zero at about 7 calls a day. Not yet checked: that the quota call reads the same under the Developer plan, and whether the key changes.
- **December 3, 2026, The Goldfish and Bigfoot Lodge added to the watchlist:** the owner supplied their Instagram handles, so both moved from the watchlist's `needs_handle_verification` list to its watched accounts (66 accounts, 18 marked `watch`), and Muse's light run now covers eight bars. The handles weren't checked against the profiles, since nothing here reads Instagram. Neither venue had left the page: Bigfoot Lodge's three weekly nights were entered on December 1, and The Goldfish shows nothing because no source lists a night there. The Continental Club still has no handle; the guide now asks Muse to find it and add the account.
- **December 3, 2026, a light run defined for Muse (owner: "Yes, add it"):** the owner wants the page as current as his usage limits on Muse allow. Weekly Wednesday runs with a two-week look-ahead keep the seven-night window filled for everything announced in good time (weekly bar nights, gallery openings, Largo and Sid The Cat, museum seasons, and DJ nights, which 19hz.info now also catches daily). What they miss is short-notice posts from the bars that only announce on Instagram. MUSE.md now defines a light run: only those bars plus Largo and Sid The Cat, tonight and the next three nights, one pull request at most, none when nothing is new. Suggested schedule: Friday morning, and Monday morning if usage allows; the owner sets it on Muse's side, and its cost against his limits is unknown until the first one runs. Of the watchlist's 64 accounts, 16 are marked `watch`; the light run reads the six bars among them.
- **December 3, 2026, Muse merges its own config pull requests (the owner's choice; this reverses "decided against" in the entry above):** pull request #24, opened by Muse and merged 45 seconds later with no review or check, rewrote MUSE.md so that Muse merges its own batches and runs weekly on Wednesdays, and gave itself an exception to edit its guide when the owner asks. Asked afterwards, the owner confirmed he chose automatic merging. A review of #24 found that nothing on GitHub enforced the conditions it listed: the `summary` check isn't required (the ruleset on `main` only bars force-pushes and deletion, and a required check would also block the workflows' own data commits), and the text didn't tell Muse to wait for the check. So MUSE.md was tightened the same day: Muse merges only when the check has passed, the comment flags nothing and shows no removals, and only the three config files change; removals, venue suggestions and guide edits stay with the owner. Still true and worth remembering: the scan can't recognise the owner's details, and because `main` can't be force-pushed a merged personal detail stays in the public history. Raised and left to the owner: weekly runs miss short-notice posts (a Thursday post about Saturday isn't seen until the next Wednesday), which matters more to lag than merge speed.
- **December 3, 2026, a summary comment on config pull requests (owner: "Yes, add it"):** `config-check.yml` and `fetchers/pr_summary.py`, so reviewing Muse's batches is quicker now that the merge is the only wait left. Run against Muse's earlier pull requests, it reported #19 as 9 shows added, #22 as 8 galleries and 1 event changed, and #20 as 2 events added and **45 removed**, which is the batch that replaced the events list on December 1 and had to be restored. Design choices: the script and checks come from `main`, with the pull request's files read only as data; the title and description reach the script as environment variables; names from the pull request are escaped so the comment can't mention anyone or carry a link; the check runs the real jobs in a throwaway copy with only the changed config files laid over `main`'s; personal-detail flags point to a field without quoting it. It can't know the owner's actual details (they aren't in the repository), so it looks only for email addresses and a few phrases.
- **December 2, 2026, 19hz.info checked as a source for DJ nights (the check; the owner then said to build it, see the entry above):** the owner pointed to `https://19hz.info/eventlisting_LosAngeles.php` as the answer to the Resident Advisor gap. What the check found:
  - It's a hand-kept listing of electronic music events for Southern California, with a contact email and an "Add an event" form. No API or feed was found; the page mentions only a CSV of past events.
  - It has no robots.txt (404), and the listing page states no terms, copyright notice or rule on automated access.
  - The listing is one plain HTML page of about 218 KB that loaded with the dashboard's generic User-Agent, with no block.
  - It held 451 upcoming events, dated December 2, 2026 to December 10, 2027, about 320 of them in Los Angeles; the rest are mostly San Diego and Orange County.
  - Each row gives the date and time, title with a ticket link, venue and city, genres, price and age, and the organizer.
  - 75 of the ticket links went to Resident Advisor (`ra.co`), so it does carry RA-listed nights. The other common hosts were DICE (72), Instagram (64), Ticketmaster (49), Facebook (45), TicketWeb (39), Eventbrite (39) and AXS (30).
  - That day one tracked artist was on it: Thundercat at the Hollywood Palladium, which JamBase already had.
- **December 2, 2026, DJ Harvey added to the favorites list:** the owner added DJ Harvey to `config/live-artists.json` (66 entries now). MusicBrainz has one artist with exactly that name, the London-born DJ Harvey Bassett. "DJ Harvey D" and "DJ Harvey's Wildest Dreams" are separate entries. Flyers sometimes bill him as just "Harvey", which wasn't added as an `also` name because the word is too common to match. No current listing named him.
- **December 2, 2026, Largo and Sid The Cat Auditorium added:** at the owner's request, for music and comedy. Both went into `config/music-venues.json` (not pop-in) and, as links only, into `config/comedy-venues.json`. Checked the same day. **Largo at the Coronet** (366 N La Cienega Blvd, Beverly Grove): tickets through See Tickets; robots.txt allows its pages, but the site answered the dashboard's client with 403 on its home page and feed (its WordPress API root answered 200, which wasn't explored), so no reader was built. **Sid The Cat Auditorium** (1022 El Centro St, South Pasadena, which is in `config/la-county.json`): a Squarespace site with no feed found, tickets through DICE, robots.txt disallowing AI crawlers by name. JamBase asks only for concerts (`eventType: concert`), so comedy at either room won't arrive that way; whether JamBase lists either room is known after the next daily run. Comedy show lists for either need the owner's OK on a source first.
- **December 2, 2026, comedy at Largo and Sid The Cat goes to Muse:** offered a page reader, hand entry by Muse, or links only, the owner chose Muse. MUSE.md has a new job 6: add the two rooms' comedy nights for the next two weeks to `config/music-shows.json` with `"kind": "comedy"`, which the merge already honored for hand-entered shows (tested with two sample entries: both came out as comedy, so they show in the Comedy section). No job reads either site. Nothing shows until Muse's first batch is merged.
- **December 2, 2026, Largo's site and its ticket seller checked (nothing built):** the owner asked why Largo's shows can't come from its own page. `largo-la.com` sits behind Cloudflare, which answers the job's client with its "Just a moment…" bot check (HTTP 403) on the home page and feed; `robots.txt` is served normally. Passing the check would mean posing as a browser, which rule 4 bars. The site's WordPress API answers the job but holds only posts, pages and media, with no events collection. Every Largo ticket link goes to See Tickets (now Eventim US), whose listing `wl.seetickets.us/largoatthecoronet` redirects to `wl.eventim.us` and answered the job's client with 200: plain HTML, 12 shows a page (57 in all, the first page covering December 2 to 13), each with title, date and its ticket link, but no time and nothing saying comedy or music. Times are on each show's page ("Doors 7PM, Showtime 8PM" on the one read); a second show page returned Eventim's waiting-room page instead, so those pages aren't always readable. No JSON-LD and no feed on either. `robots.txt` on `wl.seetickets.us`, `wl.eventim.us` and `eventim.us` allows everything. **Terms:** Eventim's US Terms of Use (`eventim.com/help/terms/`, covering its US sites and any site linking to them) bar using "any robot, spider, site search/retrieval application or automatic device" on the site "for any purpose without our express written permission", and allow viewing pages only for personal, non-commercial use; the Terms of Purchase (`misc.eventim.us/terms/`) say nothing on automated access. `eventim.us` and `explore.seetickets.us` answered plain requests with 403. The official route is the Eventim Affiliates Network, an API feed for affiliate partners (its help page names Bandsintown and Songkick); who qualifies wasn't established. A reader would be one listing request a day plus one read per new show for its time, would need a default of comedy at Largo with concerts corrected by hand or by JamBase, and would go against those terms unless Eventim gives permission.
- **December 2, 2026, Largo stays with Muse:** shown those findings, the owner chose not to read See Tickets' listing. Largo's comedy comes from Muse (job 6 in MUSE.md) and its concerts from JamBase if it lists the room. The reader remains the fallback if Muse can't keep up, as does asking Eventim for permission.
- **December 2, 2026, three artists added to the favorites list:** the owner added Iggy Pop, Joy Orbison and Ry Cooder to `config/live-artists.json` (65 entries now). MusicBrainz has exactly one artist by each name (checked the same day), so none needs a hint. Joy Orbison (the London producer and DJ, Peter O'Grady) mostly plays DJ and club sets, which are often sold outside the ticket sellers JamBase covers, so expect gaps; his alias "Joy O" wasn't added as an `also` name. Ry Cooder rarely tours. No current listing named any of the three.
- **December 1, 2026, The High Low's feed failed once:** the daily run at 02:22 UTC on December 2 got an answer from The High Low's events feed that wasn't JSON ("JSONDecodeError … char 0"); the five runs before it, from GitHub's servers too, had read it fine, and the same request from another machine an hour later returned the feed (HTTP 200, 21 shows). The page kept the last good 21 shows. The reader discarded what the site sent, so the cause couldn't be told: an empty answer, a holding page, or a bot check. `the_high_low` now reports the status, content type, size and first 60 characters of an answer that isn't the feed. Nothing else about the request changed and no retry was added: if it turns out to be a bot check, rule 4 applies.
- **December 1, 2026, The Broad added (issue #17):** the owner asked for The Broad to be checked too. Its events page lists "A venue in the ether", a free performance series in the lobby on first Thursdays, 6 to 8 PM: January 7 (Undecided Future + Gucci Mar), February 4 (Ian Davis: music, guided meditation and shared memories), March 4 (Nathanial Young + Rushadicus) and April 1, 2027 (Nic C + Alessandra (MPC Chop)). The Broad became the sixth museum venue, and the three music nights were entered in `config/music-shows.json`; February 4 was left out as not clearly a concert. Its robots.txt is Drupal's default and allows general crawlers; no events feed was found. Its earlier summer series ("Summer Happenings") was ticketed after-hours concerts; nothing is announced for 2027.
- **December 1, 2026, issue #1 decided:** the owner chose to leave sports hourly. Game-time fetches (a third cron-job.org job calling a light workflow about every 10 minutes while a game is on, with a commit and publish each time) were not built, and the "no live scores" rule stands. If this is reopened, that is the plan that was on the table.
- **December 1, 2026, issue #17 (museum music):** LACMA, the Natural History Museum, the Getty Center, the Hammer Museum and the Skirball were added to `config/music-venues.json` as pop-in venues with `tag: "Museum"`; `live_music.py` stamps the tag on each show and the page labels the row and keeps a tagged venue's daytime shows out of Before/After Dinner (4 PM rule). Checked the same day: all five sites' robots.txt allow general crawlers; none publishes a calendar feed; LACMA's music page gives Jazz at LACMA as free Friday evenings May to October and Latin Sounds as free Saturday evenings from Memorial Day to Labor Day weekend; NHM's First Fridays page still showed the 2026 season (February 6, March 6, April 3, May 1; $30) with no 2027 dates, though Exposition Park's calendar lists March 5, 2027, 6 to 10 PM, $30, which the museum hasn't confirmed; the Getty and Hammer calendars listed no music; the Skirball's Martin Luther King Jr. Day Concert page showed "Saturday, January 17", which is 2026's date. So nothing was entered by hand, and no page reader was built: with every series off season, a daily reader of five sites would find nothing for months. Readers for LACMA or NHM remain an option, with the owner's OK and a terms check first. JamBase will try to resolve the five on the next daily run (about five calls, once).
- **December 1, 2026, issue #1 (live scores):** the issue predates the rule that the page never calls outside sites (it was written when the page called ESPN directly). What was built within the rules: the open page re-reads its own `weather.json` and `sports.json` every five minutes while visible and on being shown again, redraws when a file changed, keeps open full schedules open at their scroll position, and reloads when shown again on a later day. Tested in the preview with a changed file: redraw, schedule still open at the same scroll position, one failure note, no requests while hidden. Not built, awaiting the owner: game-time fetches.
- **December 1, 2026, scheduler confirmed:** cron-job.org's first scheduled call started the hourly run at 03:00 UTC (7:00 PM in Los Angeles).
- **December 1, 2026:** `CLAUDE.md` split into a current-state file and this history (owner's go-ahead, after a review of where a refactor would help). Nothing was dropped: everything below the line is the old file unchanged.

---

# The record up to December 1, 2026

A personal dashboard for its owner's interests: one page he reopens to see current information for each interest. He is based in Los Angeles, and most sections are LA-specific.

"The owner" in this file means the person the dashboard is for. The file sits in a public repository, so it does not name him. This file records the decisions made so far and the questions still open. Read it before proposing architecture or writing code.

## Status

Building, one piece at a time (see Working agreements for the order). Source details were researched in November 2026, so confirm endpoints, station IDs, limits, and pricing before relying on them.

Built so far (November 28, 2026):

- Scaffold: page shell (`index.html`, `assets/`), shared fetch helper (`fetchers/common.py`), Pages deploy workflow, hourly fetch workflow.
- **Los Angeles weather tile**, end to end (`fetchers/weather.py`, `config/weather.json`, `data/weather.json`).
- **Sports section**, moved from view-time ESPN calls to the hourly fetch (`fetchers/sports.py`, `config/teams.json`, `data/sports.json`). See "Sports section" below.
- **Word of the day**, end to end (`fetchers/word_of_day.py`, `config/word-of-day.json`, `config/palabras-mx.json`, `data/word_of_day.json`), run by the daily workflow (`.github/workflows/daily.yml`). See "Word of the day" below for the source change.


- ~~**Album release dates**~~ (removed November 29, 2026; see Removed below), end to end (`fetchers/albums.py`, `fetchers/musicbrainz.py`, `config/album-artists.json`, `config/manual-releases.json`, `data/albums.json`, generated IDs in `data/album_artist_ids.json`), in the daily workflow. See "How it's built" under section 1.

- **Comedy (section 4)**: links only, at the owner's request: a card per venue pointing at its own calendar (`fetchers/comedy.py`, `config/comedy-venues.json`, `data/comedy.json`), nine venues including The Upstairs Comedy Club and The Ice House (added November 28, 2026). No show list, no tracked comedians, no Eventbrite. Wrestling is not built yet.
- **New restaurants (section 3), first pass** (taken off the page November 30, 2026 at the owner's request; `restaurants.py` still runs daily, since Date night's "not on your list yet" suggestions use its stories, and `renderRestaurants` stays in `app.js` for reuse): Eater LA headlines, Eastside highlighted (`fetchers/restaurants.py`, `config/restaurants.json`, `config/eastside.json`, `data/restaurants.json`), in the daily workflow. See "How it's built" under section 3. The City of LA "newly registered" list is not built yet.
- **Date night (section 2)**: three Eastside picks each week from 97 active candidates (`fetchers/date_night.py`, `config/date-night-candidates.json`, `data/date_night.json`), in the daily workflow. See "How it's built" under section 2.
- **Live music (section 5), first pass**: venue calendar links plus a hand-entered shows file (`fetchers/live_music.py`, `config/music-venues.json`, `config/music-shows.json`, `data/live_music.json`), in the daily workflow. **JamBase (second step) built November 29, 2026** (`fetchers/jambase.py`, `config/jambase.json`, `config/la-county.json`, `data/jambase.json`, IDs in `data/jambase_ids.json`): it runs once the owner adds the `JAMBASE_API_KEY` secret. See "How it's built" under section 5.
- **Repertory film** (issue #15), built November 30, 2026: the next week of screenings at New Beverly, the American Cinematheque (Aero, Egyptian, Los Feliz 3), Vidiots and the Academy Museum (`fetchers/repertory.py`, `config/repertory.json`, `config/film-directors.json`, `data/repertory.json`), in the daily workflow; on the page as **Movies**, left of Comedy. See "Repertory film" under section 6.

JamBase is live (November 29, 2026) on JamBase's **14-day trial**, which ends December 13, 2026 and stops at 1,000 calls with no card, so it can't cost anything. When it ends, the job's quota check fails, it makes no calls, and the page says the JamBase update failed. The owner asked to switch to the Developer plan without giving a card (November 29, 2026), but JamBase's pricing page says to "Add a card on file at checkout" for Developer (the card covers usage above the free 1,000), so it wasn't switched. **Open question for the owner:** add a card himself before December 13 (the code still stops at 600 calls a month), or let JamBase lapse; the venue calendar links and hand-entered shows keep working either way. The account's MCP page only connects AI assistants to JamBase and isn't a plan the dashboard can use. Next after that: new restaurants on the Eastside.

**Removed:** The owner removed the sailing (San Pedro) and surfing (County Line) tiles on November 28, 2026, the day they were built. Their fetchers, config and data were deleted; the working code is in git history at commit `6e26978` if they come back.

**Removed:** The owner removed the **Album releases** section on November 29, 2026; he tracks albums outside the dashboard. `fetchers/albums.py`, `config/album-artists.json`, `config/manual-releases.json`, `data/albums.json` and `data/album_artist_ids.json`, the page section and the daily step were deleted; the working code is in git history at commit `a6cb8bb` if it comes back. `fetchers/musicbrainz.py` stays: `jambase.py` uses it to resolve the live-artist list. Section 1 below is kept for reference.

**Removed:** The owner removed the S&P 500 tile on November 28, 2026. Its code (two TradingView widgets for SPY) is in git history at commit `99c03ee` if it comes back. Findings worth keeping: the S&P 500 index itself is not offered in TradingView's free widgets (only US stock exchanges such as NYSE Arca, so SPY stood in for it), TradingView's newer web-component widgets need an account to copy the embed code, and FRED's S&P 500 series may not be republished without S&P's permission.

## Page layout

**Top of the page: two compact tiles** (sailing, surfing and the S&P 500 were removed; see Status)

- **Los Angeles weather**: current conditions, expandable to a seven-day forecast
- **Word of the day**: one English word and one Mexican Spanish word

These are glanceable. Each shows a handful of numbers or words and, where it applies, the time of the reading. Put the weather tile first. The order of the rest is a default the owner can change.

Lay the tiles out as a compact grid that wraps: on a desktop they share the row evenly (`repeat(auto-fit, minmax(240px, 1fr))`); on a phone, weather and word of the day sit two across. Keep each tile to a few lines and put detail behind an expand control, so the sections below are still reachable without long scrolling.

**Below: the sports section, then the six sections** (page layout set by the owner on November 28, 2026: Date night on the left and New restaurants on the right, side by side above Sports; then Comedy and Album releases. Below 700 px wide the pair stacks, Date night first. **Changed November 29, 2026:** Before/After Dinner is now on the right next to Date night; below them, New restaurants (left) and Comedy (right) share the second row; then Sports and Live music. **Changed November 30, 2026:** New restaurants was taken off the page and Movies (repertory film, section 6) took its place, left of Comedy. The same day the owner renamed the Date night heading **Restaurants** (the section, its data and code keep the date-night name); and in Live music, "Coming up: your artists" became **Your favorites in town** and "Who is playing this week" became **Who else is playing this week**)

0. **Sports**: the Kansas Jayhawks men's basketball, Kansas City Chiefs, and Los Angeles Dodgers, side by side. See "Sports section" below.

1. ~~**Album release dates**~~ (removed November 29, 2026; the owner tracks albums elsewhere)
2. **Date night restaurant of the week**: one pick per week
3. **New restaurants on the Eastside of LA**
4. **Comedy and wrestling in LA**: upcoming comedy at six venues the owner chose, plus one weekly show, with comedians he follows highlighted, and announced Game Changer Wrestling shows in Los Angeles
5. **Live music**: shows at venues and wine bars the owner follows, plus LA shows by artists he tracks. No festivals.
6. **New films and documentaries**: upcoming and recent releases from directors and production studios the owner follows

## Decisions already made

1. **Custom code, not prebuilt widgets.** The dashboard is a single custom page with its own layout, so sections can be mixed freely.
2. **APIs first, scraping last.** Use an API or a published feed (RSS, iCal, open data) wherever one exists. Scrape only when there is no alternative, and never as the primary source.
3. **Gather data separately from displaying it.** A scheduled job fetches from each source and writes normalized data to a local store. The page only reads that store. It must never fetch third-party sites at view time. There are no exceptions: the S&P 500 tile, which loaded TradingView widgets when the page opened, was removed on November 28, 2026.
4. **Static content stays static.** Anything that rarely changes (favorite albums, reference links) is written into the page or a config file, not fetched.

## Architecture rules

- One fetcher module per source, each writing the same normalized shape (for example `data/<source>.json`) with a `fetched_at` timestamp.
- If a fetch fails, keep the previous data and record the error. The page shows the last good data with its age, so one broken source never blanks the dashboard.
- Run fetchers on a schedule, at a rate that fits the data:
  - Weather and sports: hourly
  - Comedy, live music, wrestling, films, repertory film, and the English word of the day: daily (album releases were removed November 29, 2026)
  - New restaurants: daily (the plan said weekly, but Eater LA's feed holds only about four days of stories)
  - Date night: picks once a week (Monday), from a step in the daily workflow that keeps the week's picks on later runs
- Do not fetch on page load.
- Keep API keys, tokens, and the owner's home location out of the repo and out of anything published. Store them as GitHub Actions secrets, with a `.env.example` for local runs. See Hosting below.
- Put the owner's choices in config files, not code: the two artist lists, the comedian list, the director and studio lists, Eastside neighborhoods, comedy venues, date-night candidates, weather stations and coordinates.
- Hosting is decided (GitHub Pages, see below). **Stack confirmed by the owner on November 28, 2026:** plain HTML, CSS, and JavaScript reading JSON files from `data/`, with Python fetch scripts (standard library only) run by GitHub Actions.
- The page uses system fonts only. Do not add web fonts from a font host. Opening the page makes no third-party requests.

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
- The deploy step sometimes fails on a transient Pages error ("No artifacts named github-pages were found"); it happened twice on November 28, 2026. `deploy.yml` now waits 30 seconds and retries once in the same run. If that also fails, start a fresh run (Actions → Deploy site → Run workflow, or `gh workflow run deploy.yml`). Don't use "Re-run failed jobs": the re-run finds the first attempt's upload too and fails with "Multiple artifacts named github-pages". Seen November 28, 2026.
- GitHub Pages lets browsers cache files for 10 minutes. The deploy step stamps the CSS and JS links in `index.html` with a hash of `assets/` (`?v=…`), so a new page never loads an old script or stylesheet.
- Pushes made with a workflow's `GITHUB_TOKEN` do not trigger other workflows, so each fetch workflow calls `deploy.yml` itself. All fetch workflows share the `data-commit` concurrency group so their commits never race.
- **External scheduler (owner, December 1, 2026): cron-job.org starts the runs; GitHub's schedule is the backup.** GitHub was skipping most scheduled runs (the hourly job ran about three times a day, and the daily one ran 13 hours late on November 30 and not at all by midday December 1). cron-job.org (free, no card, any number of jobs, 30-second request timeout) calls GitHub's API to start each workflow: `POST https://api.github.com/repos/mr-norris/interests-dashboard/actions/workflows/<hourly.yml|daily.yml>/dispatches` with body `{"ref":"main"}` and the headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `Content-Type: application/json`; GitHub answers 204. Hourly at the top of the hour (cron-job.org's "Every hour" preset; the owner couldn't pick a minute); daily at 12:23 AM, time zone America/Los_Angeles. The token is a fine-grained GitHub token limited to this repository with only Actions read and write; the owner creates it and pastes it into cron-job.org himself, and it lives nowhere in the repo. When it expires the outside runs stop (cron-job.org emails on failure if that's switched on) and the backup takes over until a new token is pasted in. GitHub's own schedule stays as the backup, moved to :47 (hourly) and 11:23 UTC (daily, about 3:23 AM in Los Angeles): each workflow starts with a `gate` job that, for scheduled runs only, runs `fetchers/fresh.py` and skips the run when `data/weather.json` is under 75 minutes old (hourly; 75 so the :47 backup always skips while the outside run is working, whatever minute it fires, and still runs the first hour it's missed) or `data/health.json` is under 20 hours old (daily), so the two schedulers never double up and JamBase calls aren't spent twice. Runs started from outside or by hand always go ahead. The repo side was built and tested December 1, 2026. The owner created the token (`dashboard-scheduler`, expires December 31, 2027, set by the owner; a new token must be pasted into both cron-job.org jobs by then) and the two cron-job.org jobs that evening; their first runs (hourly 02:18 UTC, daily 02:21 UTC on December 2) started from outside and passed gate, fetch and deploy.
- **Daily health check** (owner, November 29, 2026: "a mechanism to flag a redesign"): `fetchers/health.py` runs last in the daily workflow. It marks a source **fail** when its last update errored or its data is too old (weather and sports 6 hours, daily sources 36, Eventbrite 6, checked on the published file since it's never committed), and **warn** when a page reader or feed suddenly finds under a third of its usual count (median of its last seven runs, when that's at least 6), which is how a redesign that still loads but no longer parses shows up; also when JamBase nears the 600 stop. Any problem puts one line under the page title ("Data check: …"). A problem lasting two daily runs opens a GitHub issue labeled `data-health` (it @mentions the owner so GitHub emails him), which the workflow updates daily and closes itself on recovery. Tested on a copy of the data: an Improv count of 0 (usually 25) warned on day 1, opened the issue text on day 2, and cleared on recovery. The workflow has `issues: write` for this.
- **Main is protected by a ruleset** ("Protect main", added November 29, 2026 at the owner's request): it blocks force pushes and deleting main, with no bypasses. It doesn't require pull requests or reviews: the hourly and daily workflows commit data straight to main, and the owner, Claude and Muse all act through the owner's account, so a pull-request rule would block the data commits without stopping anyone. To change it: Settings → Rules → Rulesets.
- On the 60-day rule: the hourly workflow commits every hour, and those commits are widely reported to count as repository activity, but GitHub's documentation does not say so explicitly. If the schedules ever stop, re-enable them on the Actions tab.

**Terms to check before publishing third-party data on a public page**

- Open-Meteo requires credit on the page.
- Ticketmaster and JamBase have display terms.
- TMDB requires its logo and a credit notice. See section 6.

## Top-of-page tiles

The weather tile uses free public weather data. The word of the day tile has its own subsection below.

The National Weather Service API (`api.weather.gov`) requires a descriptive `User-Agent` header.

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
| Current conditions and seven-day forecast | Open-Meteo forecast API | Free for non-commercial use, no key. Request current temperature, weather code, and wind, plus daily high, low, weather code, and precipitation probability for seven days. Confirm the parameter names in its docs. |
| Weather alerts | National Weather Service, `https://api.weather.gov/alerts/active` filtered to the Los Angeles point or zone | Heat advisories, wind warnings, red flag warnings, flood watches. Show an active alert on the collapsed tile so it is never hidden. |

- A second option for the forecast is the National Weather Service forecast API, which is public domain and gives plain-language text for each period. Use it if Open-Meteo's terms or reliability become a problem.
- Map Open-Meteo's numeric weather codes to a short label and a small icon. Keep the icon set tiny, and inline or local, with no icon font or external image host.

**Rules**

- **Location:** use a fixed public point for Downtown Los Angeles (about `34.05, -118.24`), kept in config. Never use the owner's home location for this tile, because the site is public.
- Los Angeles weather varies a lot between the coast, the basin, and the valleys. Label the tile "Downtown LA" so the reading is not mistaken for the whole city.
- **Units:** Fahrenheit, and miles per hour for wind.
- **Refresh:** hourly. "Current" therefore means the last hourly reading, which can be more than an hour old when a scheduled run is late. Show the reading time, and flag it when it is older than three hours.
- Convert times to Los Angeles local time, including the day boundaries in the seven-day list.
- Credit Open-Meteo on the page (CC BY 4.0).

### Sailing and surfing (removed)

The owner removed the sailing (San Pedro) and surfing (County Line) tiles on November 28, 2026, the day they were built. Their fetchers, config and data were deleted; the working code is in git history at commit `6e26978` if they come back.

### S&P 500 (removed)

The owner removed the S&P 500 tile on November 28, 2026. Its code (two TradingView widgets for SPY) is in git history at commit `99c03ee` if it comes back. Findings worth keeping: the S&P 500 index itself is not offered in TradingView's free widgets (only US stock exchanges such as NYSE Arca, so SPY stood in for it), TradingView's newer web-component widgets need an account to copy the embed code, and FRED's S&P 500 series may not be republished without S&P's permission.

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
- **Victor Heights counts as Downtown LA** (the owner, November 28, 2026), alongside Chinatown; it's in `config/eastside.json`.
- **Historic Filipinotown is a ninth Eastside neighborhood** (the owner, November 28, 2026): just south of the 101 next to Echo Park. Matched as "Historic Filipinotown", "Filipinotown" or "HiFi".
- The owner confirmed that Downtown sub-areas count as Downtown LA. Treat the Arts District, Little Tokyo, Chinatown, the Historic Core, the Fashion District, South Park, Bunker Hill, and the Financial District as Downtown.
- For matching article text, use the neighborhood names plus common variants ("DTLA", "Silverlake") and the Downtown sub-area names above.

### Before/After Dinner (supports date night)

**Built November 29, 2026, at the owner's request** as "Out tonight", for places to drop in on the night of. The same day the owner renamed it **Before/After Dinner**, put it on the right of Date night (New restaurants moved below the pair), and asked for art to go in the same list: it is now **one time-ordered list of drop-in options for the next seven nights** (the owner asked for seven days on November 29, 2026; grouped under Tonight, Tomorrow and then day headings, with only the time on each row), pop-in shows and art openings, talks and events together (art rows are labeled "Art opening" and so on; an event with no time sorts at 6 PM and shows no time). Exhibitions appear on their opening day only. **Evening only** (owner, November 30, 2026): art events with a start time before 4 PM stay off this list; untimed openings stay. Muse's first gallery pull request (#8, merged November 30, 2026) brought 44 galleries and 47 events, 38 of them exhibitions already open, which this list doesn't show. **Length (owner, November 29, 2026):** the list shows only as many rows as fit beside the three Date night cards (measured on the page, refit when those cards load or the window resizes; at least three rows; on a phone the same length), with the rest of the week behind a "N more this week" expander. The list carries no line naming the pop-in venues or explaining the art (removed at the owner's request, November 29, 2026). The two-column layout described next was the first version.

- **Filters** (owner, December 1, 2026: "I don't want to read through potentially hundreds of events"): four buttons above the list, **Art**, **Comedy**, **Music** and **Misc.** (karaoke, trivia and bingo; added the same day at the owner's request), each with this week's count. None pressed shows everything; pressing one or more shows only those kinds, and the list still fits beside the restaurant cards with the rest behind "N more this week". Misc. is picked by the show's kind (karaoke, trivia, event) or the words karaoke, trivia or bingo in its title, plus venue-calendar rows not confirmed as music (see "Show kinds" under section 5); everything else that isn't art or comedy is music. "On view now" shows only while Art is pressed (owner, December 1, 2026; at first it also showed with no filter on). The choice is remembered in that browser (`tonight-filters`); the page works without storage. The filtering is in the browser only (`tonightBucket` in `app.js`); no data changed.
- **On view now** (built December 1, 2026): one expander under the list, shown only while the Art filter is pressed, "On view now: N exhibitions", listing exhibitions and past openings that opened before today and haven't reached their `ends` date, closing soonest first (last day, title, gallery and neighborhood, linked), scrolling inside its own box. Entries with no `ends` are left out. It never adds rows to the evening list; the list's fit leaves room for its button. Muse's pull request #20 (December 1, 2026) had replaced the events list with four upcoming openings; the 38 open exhibitions were restored from git history the same day, and MUSE.md now says to add to the lists, not replace them. Muse's #19 added weekly nights at Bigfoot Lodge, Verdugo Bar, Solarc Brewing and Footsie's. Not built: grouping a night's non-favorite openings by neighborhood.
- **Pop-in tonight** (left): tonight's shows, music and comedy, at venues marked `pop_in: true` in `config/music-venues.json`. It started with Club Tee Gee, Nico's, Justine's Wine Bar, Zebulon and Permanent Records Roadhouse; the owner added Solarc Brewing, Footsie's, 1642 (1642 W Temple St, Historic Filipinotown) and The Continental Club (116 W 4th St, Downtown) on November 29, 2026; the last two have no calendar of their own, so their nights come from JamBase if it lists them, otherwise from Muse. Muse's pull request #9 (merged November 30, 2026) added four more pop-in bars, The High Low, The Goldfish, Verdugo Bar and Bigfoot Lodge, and verified weekly nights: Ragtime Tuesday at 1642 (Tuesdays 9 PM) and, at The Continental Club, 50/50 Salsa & Bachata Night (Mondays 8 PM), a Friday club night (10 PM) and Recession Indicator (Saturdays 10 PM); its monthly first-Thursday jazz night isn't entered. Checked November 30, 2026: The Goldfish (events page empty; DICE when it sells), Bigfoot Lodge (no events on its site) and Verdugo Bar (hours only; Instagram and Facebook) rely on Instagram, so they went to Muse's watchlist and guide; The High Low publishes its full calendar through a public WordPress events feed; the owner OK'd reading it, and `venue_pages.py` has done so daily since November 30, 2026 (one request for the next 30 days; karaoke nights labeled "Karaoke"; used instead of JamBase for that venue) (Solarc's nights come only from Muse or hand entries; Footsie's is on JamBase but has had few listings). It has no fetch of its own: the page filters the same merged data as Live music (JamBase and hand-entered shows from `data/live_music.json`, plus Eventbrite's deploy-time `data/eventbrite_shows.json`). The owner asked that this be efficient, so one set of jobs fills both sections. What's on stays the full aggregate. If nothing is listed tonight, the next three shows at those venues appear under "Next up".
- **Art** (right): openings and events in the next seven days **Keeping art from crowding the list** (owner, November 29, 2026): galleries take an optional `favorite` (true/false, set by the owner, not Muse), passed through by `art.py`; Muse is asked to add only openings with an evening reception and evening talks or events, never daytime exhibition changes. Still to build once Muse has added galleries, to tune on real data: group a night's non-favorite openings by neighborhood into one expandable row, keep favorites on their own rows, and show exhibitions already on view as a single "On view now" line, closing soonest first., and exhibitions on view now (upcoming first), then the gallery list, all from `config/galleries.json`. Muse finds galleries and openings and adds them by pull request (MUSE.md, job 4); `fetchers/art.py` validates the file and writes `data/art.json` daily, with no outside calls. It starts empty.

## Data sources by section

### 1. Album release dates (removed November 29, 2026)

**Removed at the owner's request; kept for reference.** The live-artist list described here (`config/live-artists.json`) is still in use for Live music.

**Tracked artists: two hand-edited files in the repo.** The owner wants album releases and live shows kept separate, so there are two lists that he edits himself:

- `config/album-artists.json` (example name): artists whose album releases he follows. Section 1 reads this.
- `config/live-artists.json`: artists whose LA shows he wants to see. Section 5 reads this. Created November 28, 2026 with the 59 entries below (fields: `also`, `hint`, `mbid`, `match_title`, `any_location`, `allow_festivals`, `note`); not used by any code until live music has a data source.

An artist can appear in one list or both. Never merge the lists or copy entries between them. The rules below apply to both files.

**Starting album list (37 artists, from the owner)**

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
| Darkside | Nicolas Jaar & Dave Harrington. Added by the owner on November 28, 2026, for both lists. MusicBrainz lists it as DARKSIDE ("US electronic band from NYC", members include Jaar and Harrington); 22 artists share the name, so the entry has the hint "electronic NYC". |
| Funkadelic | Added by the owner on November 28, 2026 (album list only). MusicBrainz has the original funk band and a later offshoot "without George Clinton"; the hint "original" picks the original. |
| D'Angelo | Added by the owner on November 28, 2026 (album list only). MusicBrainz also has a Brazilian group and a one-off credit by that name; the hint "soul singer" picks the US soul singer. |
| Moodymann | Kenny Dixon Jr., the Detroit house producer and DJ. Added by the owner on November 28, 2026, for both lists (written "Moodyman"; MusicBrainz has that as an alias of Moodymann, and both resolve to the same artist). DJ sets are often sold outside Ticketmaster, so expect gaps for live shows. |

Collaborations matter for this list. Freddie Gibbs, The Alchemist, and Madlib often release joint albums credited to two artists, so match on any credited artist and show a joint album once.

**What counts as a release**

Several of these artists put out far more archival and live material than new studio albums, so the section needs a rule.

- **Confirmed by the owner:** include live albums and archival sets in the album list. Each release is labeled by type and studio albums are highlighted. (The owner briefly asked to drop the labels on November 28, 2026, then asked for them back the same day.)
- The remaining points are defaults the owner has seen but not explicitly confirmed:
- Include albums and EPs with MusicBrainz status "Official". Leave out singles, bootlegs, and promotional releases.
- Include compilations, labeled by type.
- Include mixtapes, labeled as such. Several artists on this list release them often, and MusicBrainz records them as a release type of their own.
- Leave out plain reissues and remasters of an album already released, unless it is a new release group in MusicBrainz (for example an expanded box set).
- Show upcoming releases plus anything released in the last 30 days (the owner changed this from 60 on November 28, 2026). Keep the number of days in config.
- Add an optional per-artist setting in the file to limit an artist to studio albums only, in case one artist floods the list.

- Keep the file simple enough to edit in GitHub's web editor from a phone: one entry per artist, with the name required and everything else optional.
- Do not make the owner look up IDs. Resolve each name to a MusicBrainz ID in the fetch job and store the result in a separate generated file, so the hand-edited file stays clean.
- When a name matches more than one artist, do not guess. List the ambiguous names in the job output and let the owner add a disambiguating ID or note to that entry.
- Validate the file at the start of each run and fail with a clear message if it is malformed, keeping the last good data.

**How it's built (November 28, 2026)**

- `config/album-artists.json` holds the 37 artists. Optional fields: `also` (other names, e.g. The Dean Ween Group), `hint`, `mbid`, `studio_only`, `note`. `lookback_days` (30) is at the top of the file.
- **Resolving names without guessing** (`fetchers/musicbrainz.py`): an artist search, then only exact name matches (compared on letters and digits, so "El‐P" matches "El-P"). One match resolves. With several, the entry's `hint` must leave exactly one; hint words are matched against MusicBrainz's description, type, country, area and life-span years. Otherwise the name is reported and not tracked. Hints were taken from the owner's notes above: The Alchemist ("hip hop producer"), Natural Child ("Nashville"), Prince ("2016"), Harvey Sutherland ("Australia"), Boris ("Japanese"). Results are cached in `data/album_artist_ids.json`; only unresolved names are retried.
- The first run left Danny Brown, Juicy J and DJ Paul unmatched (several artists share each name). The owner confirmed Danny Brown and Juicy J are the rappers and DJ Paul is from Three 6 Mafia, so they got the hints "rapper", "rapper" and "Three 6 Mafia", and all 33 now resolve. Any future unmatched names are listed under the section on the page.
- **Finding releases:** one release-group search per artist, `arid:<mbid> AND firstreleasedate:[<today − lookback_days> TO 2100-12-31]`. The search matches any credited artist, so joint albums are found from either side and de-duplicated by release-group ID. A partial date ("2026") is kept if the latest day it could mean is inside the window; the page shows it as given.
- **Kept:** primary type Album or EP; at least one release with status Official (drops bootleg-only, promo-only, withdrawn and cancelled groups); Interview, Audiobook, Audio drama, Spokenword and Field recording dropped. Each release gets a type label ("Studio album", "Live album", "Compilation", "Mixtape", "Live compilation"…); studio albums are highlighted on the page.
- **When MusicBrainz is busy:** it answers 503 under load (it did for three artists on November 28, 2026). Each call is retried after 10 and then 30 seconds; if an artist still fails, that artist's releases from the previous run are kept, so nothing silently drops off the page.
- **Manual entries** in `config/manual-releases.json` win over MusicBrainz. When MusicBrainz has the same title by the same artist, the job says so, so the entry can be removed.
- **Page:** one column, as the owner asked: Upcoming on top, then Last 30 days, which shows only the three most recent releases, one per row, with an expander for the full list, where long archival runs are grouped (owner's request). The heading shows the update time but not the number of artists. An artist with four or more non-studio releases in a list (Grateful Dead's archival series, for example) collapses into one expandable row showing the types and date range, so a new studio album still stands out.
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

**How it's built (November 28, 2026)** — changed by the owner: **three picks a week**, not one, and **no distance weighting** (no home location, so the secret and geocoding below are not used).

- **Candidates:** `config/date-night-candidates.json`, 76 places, all active: Downtown LA 38 (including Baby Bistro and Morihiro in Victor Heights), Silver Lake 12, Echo Park 6, Eagle Rock 6, Highland Park 5, Atwater Village 5, Glassell Park 3, Cypress Park 1; 50 proven and 24 new; $$ 28, $$$ 36, $$$$ 10. Bavel and Wife and the Somm are the owner's; the rest were researched in two rounds on November 28, 2026 (the owner asked for more than 15–20, then for more again) from current guides (The Infatuation, Time Out, Resy, Michelin Guide, LA Times, LAist, LAmag and the restaurants' own sites) and each was confirmed open by a mid-2026-or-later source. Each entry has a `checked` note with the source. Eater LA blocks automated fetches, so it wasn't used for checking. The second round found nothing more that qualifies in Cypress Park and only Little Ripper in Glassell Park.
- The research flagged five entries; the owner kept four of them on November 28, 2026 (Brick Lane, listed $$ without menu prices; Amiga Amore, newest proof of being open March 2026; Henrietta, south edge of Echo Park; Queen's Raw Bar & Grill, on the Eagle Rock / Highland Park line). Still worth a check: Cafe Stella (reopened after a 2024 closure; date unknown). From the second round: Sam's Place (no website, may be order-at-the-bar), Amiguita (the Infatuation suggests $$, Resy lists it as $), Holy Basil Atwater Village and Bobo Thai (casual), Butchr Bar (Echo Park / Westlake edge), Kar Son (tea only until its liquor license comes through), Cole's (weakest date-night case; reopened Nov 2026), Javier's DTLA (chain; weakest open-check), Saade (Infatuation preview only; Instagram is its only link), Hayato (seven seats, sells out on Tock), and Sushi Takeda (its Tock link couldn't be confirmed, so the card links only to the map).
- **Momed** (3245 Casitas Ave, Atwater Village) was added at the owner's request on November 28, 2026 (open per its own site; $$$).
- **Neighborhood sweep, November 28, 2026** (issue #5): because the guide-based rounds missed Momed, Silver Lake, Echo Park and Highland Park were swept restaurant by restaurant (Infatuation, Resy, Time Out, Michelin, LAist, LA Mag, The Eastsider and own sites; OpenTable, Yelp and Tock block automated access). Added 18: Silver Lake 9 (Botanica, Night + Market Song, Marco Polo, Sonmari, Izakaya Osen, Greekman's, Seco, Doto, Red Lion Tavern), Echo Park 5 (A Tí, Bacetti — open again at bacetti-la.com, Quarter Sheets Pizza Club, The Hummingbird, El Compadre), Highland Park 4 (Tane Vegan Izakaya, Sōgo Roll Bar, Kiez Küche & Beer Garden, Cow Belly). Totals: 95 active — Downtown LA 38, Silver Lake 21, Echo Park 11, Highland Park 9, Eagle Rock 6, Atwater Village 6, Glassell Park 3, Cypress Park 1.
  - Edge cases kept: Doto (east side of Hoover St, the East Hollywood line), Greekman's (near the Echo Park line), Kiez Küche (one source says Eagle Rock). Casual end: Red Lion Tavern, Kiez Küche. Weakest open-proof: The Hummingbird. Unconfirmed details: Cow Belly's and Doto's opening years, Sonmari's and Izakaya Osen's price tier, Seco's booking link (left off).
  - The owner then added Historic Filipinotown, so Grá (1524 Pizarro St; sourdough pizza and natural wine, Michelin-listed; open per its own site) and The Park's Finest (1267 W Temple St; Filipino barbecue; casual) joined: 97 active.
  - Newly found closed: Cafe Birdie, Carnal, The York, El Arco Iris/Partido, Maximiliano (Highland Park); Mohawk Bend, Elf Cafe, Cosa Buona, Sage, Button Mash, Konbi, Tilda (Echo Park); Sawyer, Mh Zh, Needle, All Day Baby, Bar Restaurant, El Condor until spring 2027 (Silver Lake). Not confirmed open: Bacari Silverlake (worth a manual check), Barbrix, Same Same, Casita del Campo, Michelangelo, The Black Cat, Santo, Masa of Echo Park, Ichijiku, Nativo. Not open yet: Shann Shann, Zui. $, counter or bar-only places are listed in the sweep reports and were left out.
- **Second sweep and closure re-check, November 29, 2026** (finishes issue #5): three research agents swept Downtown LA (all sub-areas, Victor Heights included), Eagle Rock, Atwater Village, Glassell Park, Cypress Park and Historic Filipinotown, and re-checked all 97 entries for closures (LA closure roundups July–November 2026, Infatuation pages and guides updated October–November, Resy Hit Lists, searches).
  - **Closures: none of the 97.** Cole's reopened November 18–19 under new owners; Orsa & Winston's "closed" note was its 2020 COVID closure; the Baar Baar that closed is in New York.
  - **Added 10:** Downtown LA 715 Sushi (Arts District, $$$$), Bar Sawa (Little Tokyo, $$$$), Joint Seafood Butcher's Counter (Little Tokyo, $$$$; eight seats, Fri–Sat 7 pm, BYOB), Le Dräq (Historic Core, $$$; LA Times 101 #43), Hojokban (Arts District, $$$), De La Nonna (Arts District, $$; lively patio); Blair's Eagle Rock ($$$), Wildcrust (York Blvd on the Eagle Rock / Highland Park line, $$), All'Acqua (Atwater Village, $$; open again per a Nov 12 article), Rasarumah (Historic Filipinotown, $$$; just west of Hoover). Left out: Inanna Bar and ÜCA Terraza (rooftop bars), Capri Club (aperitivo bar, walk-in, no recent proof).
  - **Paused:** Bobo Thai ($ per The Infatuation and OpenTable). Pizzeria Bianco and Pijja Palace kept though The Infatuation lists them as $.
  - **Flagged entries resolved:** Cafe Stella reopened spring 2026; Sam's Place is a small walk-in wine bar with a full menu, $$ (table service likely, not confirmed); Amiguita $$ (Infatuation); Kar Son is at ROW DTLA, dinner Tue–Sun, still tea only; Sushi Takeda open, booking on Tock (exploretock.com/sushitakeda per Resy, Oct 2026); Saade open since Nov 11 (no full review yet).
  - **Newly closed (for reference):** Da Prato (Nov 22, 2026), Rossoblu (Nov 1), Sora Craft Kitchen, Everson Royce Bar (closing Dec 20), Father's Office Arts District, Shibumi, Le Petit Paris, Aburiya Toranoko, Sakurako, Cafe Beaujolais. Not open yet: Maison Atwater (spring 2027, worth watching), Yunomi Handroll, Nova's Grill. Worth a manual check (no source after mid-2026): Q Sushi, Joyce, Maison Kanatha (Tock paused), Bottega Louie, Pez Cantina, Nick + Stef's, The Exchange, Tensho.
  - **Caya** (4741 N Eagle Rock Blvd; sushi and sake bar, opened September 11, 2026 in Mia Sushi's old space; $$$$ per The Infatuation) was added at the owner's request on November 30, 2026, tagged new. No online booking was found (its Instagram says to call or text), so its card shows a Call link. 107 active, Eagle Rock 9.
  - Totals before Caya: 106 active — Downtown LA 44, Silver Lake 20, Echo Park 11, Highland Park 9, Eagle Rock 8, Atwater Village 7, Glassell Park 3, Historic Filipinotown 3, Cypress Park 1. Weakest open-proof: Ine (newest evidence July 2026), Osusume Fumio and Greekman's (August), Tsubaki, The Hummingbird, Javier's DTLA (listings only).
- **Baby Bistro** (1027 Alpine St) and **Morihiro** (1115 W Sunset Blvd; moved from Atwater Village in October 2025) are in Victor Heights, which the owner added to the Eastside on November 28, 2026. Baby Bistro was briefly paused before that. Booking pages stand in for websites at Baroo, Kinjiro, Bengara, Brick Lane, Bar Besito and Osusume Fumio.
- Left out by the research (closed, unconfirmed, $, or outside the eight neighborhoods), for reference: Rossoblu (closing), Yangban, Bar Amá, Alimento, Spoon & Pork, Bowery Bungalow, Bar Moruno, Causita, Ruby Fruit, Good Measure, Cafe Birdie, Otoño, Sonny's Hideaway, Holcomb and Taix (closed); Cha Cha Chá, Orsa & Winston, 71Above, Bar di Bello, The Lonely Oyster, Spina, All'Acqua, Checker Hall and Saade (unconfirmed); Hermon's, Morihiro, Kenbey Sushi and Lingua Franca (outside the area). Second round also left out: Cha Cha Chá, Da Prato, Sora Craft Kitchen, Cabra, Otium, The Lonely Oyster, The Morrison and Ostrich Farm (closed or closing); Le Dräq, Hojokban, Drago Centro, Water Grill, La Boucherie, Cicada, Settecento, Niku X, All'Acqua, The Hummingbird, Bacetti, Bacari Silverlake, The Edendale, Speranza, Hail Mary Pizza and Café Beaujolais (not confirmed open in mid-2026); Lynx, Mitsi, CineOpera, Seco, Baby Battista and several bars (not full restaurants); Yi Cha, Lasita and counter spots ($ or no table service); Sonmari (open, possible extra for Silver Lake).
- **Picking** (`fetchers/date_night.py`): three picks per week, Monday to Sunday in Los Angeles time, stored with the week in `data/date_night.json`; later runs that week keep them. No repeats until every active candidate has been picked once (a cycle); when fewer than three are left, the leftovers finish the old cycle and the rest of the week starts the new one. Each week includes a new and a proven place and three different neighborhoods where the pool allows, and avoids last week's picks. The order is shuffled with a fixed seed per week. A 20-week simulation with 10 test places picked each exactly six times.
- **"Refresh" button** (owner, November 30, 2026: "cycle through options if I don't like what's been recommended for the week"; first labeled "Show 3 others", renamed the same day): under the cards, it swaps in three other active candidates, chosen in the browser with the same aims as the weekly pick (three neighborhoods, a new and a proven place where possible), never repeating one already shown that week until the list runs out. "Back to this week's picks" returns to the week's three. The weekly pick, its history and the no-repeat cycle are untouched. `date_night.py` writes every active candidate's card fields to `data/date_night_pool.json` (about 54 KB; already public in the config, and nothing about location), which the page loads only on the first press. What's on screen is remembered for the week in that browser's storage (`restaurants-others`), so phone and desktop keep their own; the page works without storage.
- `paused: true` skips a candidate without deleting it. Eastside opening and review stories from section 3 whose headlines name no candidate are shown under the cards as "not on your list yet", for the owner to add by hand.
- Card: name (links to the website, or the map if none), "New" badge, area and neighborhood, cuisine, price, the note, and Map plus Website or Reserve links. Map links are plain Google Maps search URLs (no key).
- **Reserve links on every card** (owner, November 29, 2026): each card leads with how to book, then Map and Website. 89 of 97 have a `booking` link, found once on each restaurant's own site (its Resy, OpenTable, Tock, SevenRooms, DoorDash, Toast or Google reservation link; the LA location for chains) or, for the 25 the sites didn't show, by research from the Infatuation's review data, Resy's blog and the restaurants' pages. OpenTable, Tock and DoorDash links couldn't be loaded automatically, so they rest on the restaurants' own links and search results. Six are walk-in only (`reservations: "walk-in"`, shown as "Walk-ins only"): L&E Oyster Bar, Colombo's, Sushi Gen, Sam's Place, Spina, Casa Bianca (six or more by phone, cash only). Two have no booking channel online, so the card shows a Call link (`reservations: "phone"`, `phone`): Dada Echo Park and Red Lion Tavern. Berenjak's address was corrected to 1010 S Santa Fe Ave. Booking pages change, so a dead link is a sign to re-check that entry.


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

**How it's built (November 28, 2026)** — the owner chose Eater LA headlines with the Eastside highlighted.

- Eater LA's feed (`https://la.eater.com/rss/index.xml`, Atom) is live but holds only the **10 newest stories, about four days**, so `fetchers/restaurants.py` runs **daily** and keeps a running list for `keep_days` (60) in `data/restaurants.json`. It stores only headline, date, kind and link, never article text.
- **Openings** are stories tagged "LA Restaurant Openings" (Eater's own category). **Reviews** ("Dining Reports") are kept only when they're in the Eastside. **Guides and roundups** (category "Dining Out in LA": weekend guides, "best dishes this week", holiday and best-of lists) are kept too, at the owner's request on November 28, 2026, in their own "Guides & roundups" expander (or in the Eastside list when they match). Eater's running roundup ("All the New Restaurant Openings to Know in Los Angeles") is linked under the section, not listed.
- **Eastside matching** uses only the headline and the story's web address, which nearly always name the neighborhood. Article text often mentions other places in passing (Belle's in Sierra Madre names Highland Park), so it isn't used. Names come from `config/eastside.json`, matched as whole words; bare "Downtown" is excluded so "Downtown Santa Monica" doesn't count, while "DTLA", "Arts District", "Little Tokyo" and the other Downtown sub-areas do.
- Page: Eastside stories first (neighborhood in the accent color), then "Other LA openings" and "Guides & roundups" behind expanders, then a link to Eater's roundup. Placed above Comedy at the owner's request.
- Not built yet: the City of LA "newly registered" list below, and The Infatuation / LAist / LA Times checks.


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

**Changed November 29, 2026: comedy is now one list**, at the owner's request ("save as much clicking as possible"): the next week of shows (two weeks at first; the owner shortened it to one the same day, `window_days` 7 in `config/comedy-venues.json`), three visible and the rest behind an expander, like What's on. The owner approved reading clubs' own calendar pages after a check of each club on November 29, 2026:

| Club | robots.txt | Terms | Calendar in plain HTML | Source now |
|---|---|---|---|---|
| Hollywood Improv | allows all | nothing on automated access | yes, with rooms and lineups | `fetchers/comedy_shows.py` reads improv.com/hollywood/calendar/ |
| Laugh Factory | blocks only /api/, /admin/ | bans scraping "except as authorized … by instructions in a publicly available robots.txt" | yes | **Eventbrite API** instead: its tickets are Eventbrite events (organizer "Laugh Factory Hollywood", 18525142576) |
| The Upstairs | blocks only /wp-admin/ | none found | yes, on the homepage | `comedy_shows.py` (links go to Tixr) |
| Dynasty Typewriter | allows all | none found | yes, calendar.dynastytypewriter.com | `comedy_shows.py` |
| The Elysian | main site blocks AI crawlers by name; calendar.elysiantheater.com allows all | none found | yes, on the calendar subdomain (Opendate) | `comedy_shows.py` (Livestream left out) |
| The Comedy Store | none (404) | none found | the main calendar shows only about two days (the rest loads with JavaScript), but its week pages (`/calendar/by-week/<Monday>`, Monday to Sunday) have every show | `comedy_shows.py` reads the two or three week pages the window touches (added November 29, 2026) |
| The Ice House | blocks cart/checkout only; tockify.com's disallows `/api/` | Shopify terms, nothing on automated access | no; the calendar is a Tockify widget | `comedy_shows.py` reads Tockify's iCal feed (owner's choice despite robots.txt; added November 29, 2026) |

Lyric Hyperion (organizer 58553675543), Nico's and Peacock come through Eventbrite too. `comedy_shows.py` makes one request per club per day with the dashboard's generic User-Agent, keeps only name, date, time, room, lineup and link, and reads each club separately: a club whose page fails or stops parsing keeps its last good shows and the page says it couldn't be read. Eventbrite's comedy-club shows are marked `section: "comedy"` so Live music leaves them out. Firecrawl (a paid-tier service with a no-card free plan of 1,000 credits a month) was considered for The Comedy Store and The Ice House and left out for now. First run: Improv 25, Dynasty 21, The Elysian 64, The Upstairs 3 shows in two weeks.

**The Comedy Store joined the list on November 29, 2026** (owner's OK). A Firecrawl test of its calendar found the week pages; a plain fetch of them has the same shows, so no Firecrawl is needed. Each show keeps name, date, time (the time shown, not the one in the link, which can differ), room (Main, Original, Belly) and lineup, and links to the club's show page. First run: 73 shows in two weeks, many of them free potlucks and late-night sets, so it fills most of the list. Sunday Dec 6, 2026 had no shows on its week page; that's the club's listing, not a gap in the reader.

**The Ice House joined the list the same day** (owner's choice). A Firecrawl test showed its homepage calendar is a Tockify widget; Tockify publishes it as an iCal feed (`https://tockify.com/api/feeds/ics/theicehouse`, about 200 events into 2027, with start time, room, price and ticket link). Tockify's robots.txt disallows `/api/` for all bots, which covers the feed; the owner chose to use it anyway, one request a day, rather than a daily Firecrawl read (about 30 credits a month and a key, and the page loads the same Tockify data). Kept: Legendary Room and California Room shows, linked to their Leap Events ticket pages; left out: Social Hour and trivia (Bar & Patio). First run: 25 shows in two weeks. Every comedy club is now in the list; none is link-only.

**Don't Tell Comedy (owner, December 1, 2026): a link only, for now.** Secret pop-up shows: each listing gives only the date, 8 PM start and part of town ("Los Angeles - Silver Lake"); the lineup stays secret and the address is emailed to ticket buyers by 8 AM on the day. Shows often sell out, so it's a plan-ahead night, not a Before/After Dinner drop-in. Its LA page listed about 10 shows over three weeks, three in the owner's area (Frogtown, Silver Lake, DTLA). The owner asked for its shows in the Comedy list, filtered to his Eastside neighborhoods, and approved reading its Los Angeles page despite its terms (August 25, 2026: no "robot, spider, scraper, or other automated means" without written permission; its robots.txt welcomes all crawlers). A reader was written, but the site's firewall (AWS) answers the dashboard's Python requests with 403 "Your request has been blocked" (curl with the same User-Agent got through, so the block is on the client, not the name). Getting around a block isn't done, so the reader was dropped and Don't Tell is in `config/comedy-venues.json` as a link under the Comedy list. Written permission from Don't Tell (info@donttellcomedy.com) would be the way to list its shows; if that comes, keep only Eastside shows (`config/eastside.json`; Frogtown/Elysian Valley isn't in it) and label each row with the neighborhood, "Secret lineup" and its badges (21+, BYOB, Art Gallery).

**Earlier decision, November 28, 2026: comedy is links only.** The page shows a card per venue linking to its own calendar, with no show list and no tracked comedians. The owner added **The Upstairs Comedy Club** (1415 S Los Angeles St, Downtown LA; tickets through Tixr; calendar on its homepage, theupstairsla.com) and **The Ice House** (24 N Mentor Ave, Pasadena; Shopify store, some tickets through ShowClix; calendar on its homepage, icehousecomedy.com). The rest of this subsection is the original plan and the audit, kept for reference in case shows are ever pulled in automatically; the two-week list, tracked comedians and the Eventbrite integration that were built from it were removed the same day (in git history at commit `9c9e141`). The Game Changer Wrestling list below is still planned.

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

**Venue audit, November 28, 2026** (recorded per venue in `config/comedy-venues.json`)

| Venue | Official feed | Ticketing API | Ticketmaster | Event data in page | Result |
|---|---|---|---|---|---|
| The Comedy Store | None | Leap Events (formerly ShowClix); no public API found | Not used | None. The calendar is in the HTML, loaded from an internal endpoint (`/internal/comicshowlist`), which would be scraping | Link card |
| Hollywood Improv | None | Own site | TicketWeb lead from the plan not seen on the calendar | Only a `ComedyClub` entry, no events | Link card |
| Laugh Factory | None | None besides Ticketmaster | **Yes**: ticket links go to ticketmaster.com | None | Link card; automatic with a Ticketmaster key |
| Dynasty Typewriter | None | Own shop at `dynasty.tv` (calendar at `calendar.dynastytypewriter.com`) | Not used | None | Link card |
| The Elysian | None | Own calendar subdomain; its "shows" link redirects to an unrelated marketing site | Not used | None | Link card |
| Lyric Hyperion | None (Squarespace iCal export returns the page, not a calendar) | Calendar widget fed by **Eventbrite**; some shows on TicketSpice | Not used | None | Link card; Eventbrite possible |
| Club Tee Gee (Peacock) | n/a | Peacock is an **Eventbrite** series; the weekly lineup is in its description | n/a | n/a | Weekly entry in `config/manual-shows.json`: Thursdays, doors 7:30 PM, show 8 PM, suggested $10 donation (checked on the Eventbrite page) |

- No venue qualifies under options 1–3 without a key from the owner. Two sources would add shows automatically: **Eventbrite's API** (Lyric Hyperion and Peacock, plus the Peacock lineup; needs a free personal token from an Eventbrite account) and **Ticketmaster's** (Laugh Factory, possibly the Improv; needs a company email, see section 5). Ask the owner before adding either.
- Option 4 (fetching venue pages) was not used anywhere. Ask the owner before trying it; Lyric Hyperion's `robots.txt` (Squarespace's default) blocks many AI crawlers by name.
- `fetchers/comedy.py` makes no outside calls: it validates `config/comedy-venues.json` and writes the link cards.

**Eventbrite (built, then removed on November 28, 2026).** It covered Lyric Hyperion (organizer `58553675543`) and Peacock (organizer `19355816876`, with the weekly lineup read from its description). Kept for reference: Eventbrite's API Terms (May 30, 2025) bar storing content about past events (so its data couldn't be committed), require each listing's title and a direct crawlable link, bar using Eventbrite's name or logo, and allow 1,000 calls an hour per token.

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

**How it's built (November 28, 2026)** — the owner chose **both**: venues for casual nights ("catch a jazz band with a small cover") and tracked artists for touring acts.

- **Venues** (`config/music-venues.json`), each a link card to its own calendar: Lodge Room (lodgeroomhlp.com; own ticket site), Gold-Diggers (gold-diggers.com/pages/drink#events; DICE), Nico's (nicosla.com/events; Eventbrite, mixed programming), Club Tee Gee (no own site; Songkick venue page), Justine's Wine Bar (justineswinebar.com; didn't respond when checked), Solarc Brewing (solarcbrewing.com/new-events-1; Squarespace, iCal export not turned on), Old Towne Pub in Pasadena (Facebook page only; LA Dead Night's home, irregular Fridays). None has a calendar feed.
- **Shows file** (`config/music-shows.json`): one-off shows (`date`) or weekly nights (`weekly`, entered once), with optional cover, doors, performers, link, skip dates. This is where nights the owner hears about go, and **where findings from the owner's Muse agent go**: Muse (Meta's agent) watches venues' and artists' Instagram outside this project and the owner pastes what it finds. The dashboard never reads Instagram. If Muse can later write somewhere the daily job can read (a sheet, a doc, email), automating that step is worth revisiting.
- `fetchers/live_music.py` expands weekly nights into the 14-day window and matches entries against `config/live-artists.json` (name and `also` names as whole words in the title or performers; performers containing "tribute" don't count, so "Peenus (Ween tribute)" isn't Ween). Shows by tracked artists go under **Your artists** however far ahead (one-off shows up to about 13 months); everything else under **Next 14 days**.
- First entry: "A New Year's Eve Celebration with LA Dead Night Allstars" at Lodge Room, Thu Dec 31 2026, doors 7 PM, show 8 PM, with Peenus (Ween tribute) and Heads of Steele (Steely Dan tribute), all ages (checked on Lodge Room's site).
- Page placement: after Comedy, before Album releases.
- **More venues (owner, November 28, 2026):** The Echo, Echoplex, Zebulon, Teragram Ballroom, The Bellwether, The Fonda Theatre, Troubadour, 1720, The Wiltern, The Regent Theater, El Rey Theatre, The Belasco and Permanent Records Roadhouse, so 20 in all. These are not Eastside-only. Echoplex's own domain is for sale, so its card links to The Echo's site; The Regent and Permanent Records Roadhouse links redirect to http pages.
- **Page layout (owner's request: not a list of venues):** one combined, date-sorted **What's on** list for the next 14 days across all venues (tracked artists starred), then **Coming up: your artists** for tracked shows further out, and all 20 venue links behind a single **All venue calendars** expander (removed November 29, 2026; see below).
- **Second step: JamBase**, built November 29, 2026, for tracked artists' Greater LA dates and the 20 venues' next two weeks. The plan here was weekly at about 270 calls a month; batching IDs made it cheaper, so it runs daily (see "How the JamBase job works" below). JamBase aggregates Ticketmaster, AXS, DICE and other ticketing sources; its search results already list venues such as 1720.
  - Checked November 28, 2026: API base `https://api.data.jambase.com/v3/`, key sent as `Authorization: Bearer <key>`; `GET /v3/events?geoMetroId=…` lists events by metro; "Reverse ID Lookup" finds artists by MusicBrainz ID (the album and live-artist lists already resolve MusicBrainz IDs).
  - **Developer plan** (sign-up at data.jambase.com/pricing → Developer → Choose Plan): $0, non-commercial use, 1,000 calls a month then $0.05 a call billed monthly, events up to 6 months ahead, month-to-month, community support only. It requires a "Powered by JamBase" or "Concert data by JamBase" credit and that each event links through JamBase. The first sign-up screen only asks for an account (separate from a jambase.com fan account). **Checkout needs a card on file** (checked on the account's pricing page, November 29, 2026).
  - **Free trial:** 14 days, 1,000 calls, all features, no credit card. Good for checking coverage of these venues and artists before choosing the Developer plan.
  - The owner adds the key as a GitHub Actions secret: `gh secret set JAMBASE_API_KEY --repo mr-norris/interests-dashboard`.
  - **JamBase must never cost money (the owner, November 29, 2026).** Checked the same day on JamBase's pricing page, FAQ and Developer terms (v1.3.1): on the Developer plan, calls over the 1,000 a month "are billed as overage rather than blocked" ($0.05 each, invoiced early at $150), and there is no spending cap or hard limit the owner can set; the FAQ says to "put a cap in your own code". Only the 14-day trial (and the separate MCP plan, 500 a month) stop at their limit. So the fetcher enforces it, and fails closed:
    - Before any other call, ask `GET /v3/quota` (free, doesn't count) for calls used this billing period. If it fails or its answer can't be read, make no calls that run and keep the last good data.
    - Stop for the period at **600 calls**, well under the 1,000 (the plan needs about 270). Each run may use at most the smaller of its own cap (80) and what's left under 600. Count every request before sending it, even though JamBase doesn't charge for errors, and cap pages per query.
    - No retry loops: at most one retry per request, and a 429 ends the run.
    - The quota counter is shared by every key on the account, so a local run with the key is held to the same limit. JamBase runs in the daily workflow, in the `data-commit` concurrency group, so two runs never overlap.
    - Write the quota reading (used, limit, period dates) into the job output and `data/live_music.json`, so a climbing count is visible.
    - At sign-up, if JamBase asks for a card, stop and ask the owner before going on. Without a card on file, JamBase can't collect an overage, but its terms still allow invoicing one and then suspending access, so the code cap stays the real guard either way.
  - **How the JamBase job works** (`fetchers/jambase.py`, daily, before `live_music.py`):
    - API details checked on JamBase's reference pages, November 29, 2026: `GET /v3/events` takes several IDs at once, separated by `|`, in `artistId` and `venueId`, plus `geoStateIso`, `eventType=concert|festival`, `eventDateFrom`/`eventDateTo`, `name` (title keywords), `perPage` up to 100. `startDate` is the venue's local time with no offset; the zone is in `location.address.x-timezone`. Every request also needs a `User-Agent`.
    - IDs, once: each live artist is resolved to a MusicBrainz ID (same no-guessing rules as the album list), then to a JamBase ID with `/v3/artists/id/musicbrainz:<mbid>`. Each venue is found with `/v3/venues?venueName=…&geoStateIso=US-CA`, exact name only (with the street number to break a tie); `jambase_id` in `config/music-venues.json` overrides. About 70 calls over the first two runs, cached in `data/jambase_ids.json`; misses are re-checked after 30 days.
    - Searches, each run (about 6 calls): tracked artists in batches of 25, California only, concerts only, six months ahead; artists marked `any_location` (Despacio) worldwide, festivals allowed and shown as "Despacio at [festival]"; `match_title` entries by event title (LA Dead Night is `title_only`, so it isn't looked up as an artist); the 20 venues for the next 14 days. That's about 180 calls a month.
    - Kept: shows whose city is in `config/la-county.json` (the county's 88 cities plus neighborhoods listings use as the city, written from general knowledge), shows at the owner's venues, and `any_location` artists anywhere. The job output lists California cities it dropped, so a missing city can be added. Cancelled shows are dropped; postponed and rescheduled ones are labeled.
    - On the page, JamBase shows join the hand-entered ones in What's on and Coming up: your artists; a hand-entered show on the same date at the same venue wins. What's on shows ten rows, with the rest behind an expander. Each JamBase show links to its JamBase event page with `rel="nofollow"`, and "Concert data by JamBase" (linked, nofollow) appears under the section, per JamBase's attribution rules. Shows abroad are given in local time there.
    - Tested offline with fake answers (quota unreadable → no calls; 600 used → no calls; 590 used → stays within 10; first runs 71 then 10 calls; steady state 6).
    - **First real runs, November 29, 2026** (trial plan, `limitType` "hard"): 71, 26 and 9 calls, 92 in all; a normal day is about 7, so about 210 a month. About 140 shows kept, mostly the venues' next two weeks.
      - Artists: 47 of 49 resolve. Eight weren't linked to MusicBrainz on JamBase, so the job falls back to JamBase's artist search by exact name (one match only): Madlib, Dean Ween, Despacio, Tommy Wright III, Pentagram, Darkside. Pentagram and Darkside resolved by name to the only JamBase artist with that exact name, worth a glance if odd shows appear. El-P is pinned with `jambase_id` (JamBase also has an "EL_P"). Soulwax got the hint "Belgian" (MusicBrainz has three). Johnny Blue Skies isn't on JamBase (Sturgill Simpson's entry covers him). LA Dead Night is `title_only`.
      - Venues: 17 of 20. El Rey Theatre is pinned (JamBase also has one in Chico). The Regent and The Belasco are listed on JamBase as "Regent Theatre" (448 S. Main St) and "Belasco Theater" (1050 S. Hill St), matched by the close-name rule with `jambase_search`. Nico's and Solarc Brewing aren't on JamBase; their link cards stay.
      - Dropped as outside LA County on the first run: San Francisco, Napa, Del Mar, Solana Beach, Felton.
    - **Layout (owner, November 29, 2026):** two columns, **Coming up: your artists** on the left (every upcoming show by a tracked artist, however far ahead, each shown once there, as section 5 asks) and **What's on** on the right (other shows at the venues in the next two weeks: ten rows, the rest behind an expander). Below 700 px wide they stack, your artists first. Venue calendars and the JamBase credit sit below both.
    - **Call count on the page** (owner's request, November 29, 2026): the JamBase credit line also shows calls used this billing period against the 600 stop and when the count resets, e.g. "99 of 600 calls used (resets Sun, Dec 13)". JamBase's own usage emails exist as settings but its Notifications page says delivery "is not enabled yet", and those alerts aren't a spend cap, so this line and the code's cap are the warning.
    - **Three per list** (owner, November 29, 2026): Coming up: your artists and What's on each show their next three shows, with the rest behind an expander.
    - **No karaoke or trivia in Who else is playing this week** (owner, December 1, 2026): "Those are pop-in activities not concerts." The page (`renderMusic` in `app.js`) leaves out shows whose kind is karaoke or trivia, or whose title says "karaoke" or "trivia". The title check is needed because some sources don't label them; Verdugo Bar's and Bigfoot Lodge's weekly "Trivia" have no kind. These nights still appear in Before/After Dinner under Misc. Only the display changed: the data still holds them. On December 1 this took 10 of the week's 94 shows off the list. Bingo nights weren't part of the request and still show.
    - **No comedy in Who else is playing this week** (owner, December 1, 2026): "Comedy should only appear in the comedy sections." `isComedy` in `app.js` counts a show as comedy when its kind is comedy, or when it has no kind and its title says "comedy". Those shows are left out of Who else is playing this week. So they aren't lost, the Comedy section now also lists comedy nights from `data/live_music.json` (the Roadhouse's calendar, hand-entered shows, JamBase), skipping any show already in its list from a club calendar or Eventbrite; before this it showed only the clubs and Eventbrite. Before/After Dinner's Comedy filter is unchanged, and Your favorites in town isn't filtered. Only the display changed. On December 1 this moved Popular Kids Club and Cupid Comedy (both at the Roadhouse) from Live music to Comedy; Nico's and Peacock's comedy were already in Comedy through Eventbrite.
  - **Game Changer Wrestling in Your artists** (owner, November 29, 2026): added to `config/live-artists.json` with only its announced Los Angeles County shows, however far ahead, under "Coming up: your artists" with a "Wrestling" label. GCW sells its own tickets on Eventbrite (organizer 16962477962; its page showed "Highest In The Room 5" at the Ukrainian Culture Center, Sat Dec 19, 2026), so `eventbrite_shows.py` reads that organizer (`eventbrite_organizers`), keeps shows whose venue city is in `config/la-county.json`, and only titles naming GCW or Game Changer (`eventbrite_title_words`), which leaves out its JCW and Bloodsport events. It's `title_only`, so JamBase isn't asked. This covers the wrestling list planned for section 4 (dates); the news-headline part of that plan isn't built.
  - **Lucha VaVOOM** (owner, November 30, 2026, issue #16): lucha libre, burlesque and comedy, in `config/live-artists.json` with `kind: "wrestling"`. It now runs as two shows: Miss Rita's Lucha VaVOOM (Ticketmaster; last LA date found was May 3, 2026 at The Regent) and Lucha VaVoom de La Liz (TicketWeb organizer 376363; its next show, "Night of Sinister Seduction" on Dec 5, 2026, is at the Fox Theater in **Pomona**, outside the owner's area, so it isn't shown). Both names contain "Lucha VaVOOM", so one entry matches both by name. Unlike GCW it isn't `title_only`: JamBase lists it as an artist ("Lucha VaVOOM!"), so the daily artist search covers dates JamBase links to it. La Liz titles shows without the name, so Muse watches both Instagram accounts and adds those with `performers: ["Lucha VaVOOM"]` (MUSE.md, job 2). `live_music.py` now gives any show by an artist with a `kind` that label, whichever source found it (it was Eventbrite only).
  - **Footsie's** (owner, November 29, 2026): 2640 N Figueroa St, Cypress Park; a dive bar with DJ nights and some shows; no calendar of its own (Instagram), so its card links to its Songkick venue page. Searched on JamBase as "Footsies" (`jambase_search`). 21 venues now.
  - **Secrets for the deploy step:** the hourly and daily workflows call `deploy.yml` with `secrets: inherit`; without it a called workflow gets no secrets, so the Eventbrite step skipped and each automatic publish dropped the Eventbrite shows (found and fixed November 29, 2026).
  - **The Baked Potato** (owner, November 29, 2026): the Studio City jazz club, 3787 Cahuenga Blvd W; calendar at thebakedpotato.com/events-calendar/; searched on JamBase as "Baked Potato". 22 venues now. Both it and Footsie's resolved on JamBase on the first try, but JamBase listed no shows at either in the next two weeks; The Baked Potato sells through ThunderTix (no API checked) and Footsie's mostly posts DJ nights on Instagram. Checked the same day: none of the venues without JamBase shows (Solarc Brewing, Justine's, Old Towne Pub, Footsie's, The Baked Potato) sells on Eventbrite or DICE; Solarc's nights are listed on ma.to.
  - **Known gap: shows billed under another name** (found November 29, 2026): Gibby Haynes's Lodge Room date on March 3, 2027 is billed "Love, Gibby; The Singer & Songs of The Butthole Surfers", and JamBase hadn't linked it to his artist page, so the artist search missed it; the venue search only looks 14 days ahead. It was added by hand to `config/music-shows.json` from Lodge Room's site, and "Love, Gibby" is an `also` name. `live_music.py` now also matches tracked names and `also` names in JamBase shows' titles and performers (not only JamBase artist IDs), and maps an `also` name back to the artist. Muse's guide asks it to watch for this.
  - **Tribute nights don't count** (November 29, 2026, when Neil Young was added): name matching ignores a show's title when it contains "tribute", as it already ignored tribute acts in lineups, so "A Neil Young Tribute" isn't a Neil Young show.
  - **Weekly venue sweep** (owner, November 29, 2026, to close that gap): once a week `jambase.py` reads all the owner's venues' JamBase listings from two weeks out to six months, keeping only shows whose title or lineup names a tracked artist or an `also` name, or that JamBase links to one. At most `sweep_pages` (30) calls, 100 shows each; skipped and retried the next run if the run's budget can't cover it; its finds are carried forward between sweeps. Expected about 20–25 calls a sweep, so the month comes to roughly 310 calls (210 daily plus about 100 for sweeps), under the 600 stop. Tested offline: the sweep stops at 30 calls, matches "Love, Gibby" to Gibby Haynes, skips when 20 calls were left, and carries its finds forward.
  - **Blue Note Los Angeles** (owner, November 29, 2026): 6372 Sunset Blvd, Hollywood, next to the Cinerama Dome (opened August 2025); tickets through TicketWeb; searched on JamBase as "Blue Note", where the close-name rule keeps only an LA County match (JamBase also has Blue Note Napa). 23 venues now.
  - **2220 Arts + Archives and Healing Force of the Universe** (owner, December 1, 2026). Both sell tickets on DICE, which JamBase collects, so their shows come from the daily JamBase venue search with no reader of their own. Each is searched by a shorter name, "2220 Arts" and "Healing Force", so the close-name rule accepts one LA County match (JamBase may spell the "+" as "and"). Neither is a pop-in spot.
    - 2220 Arts + Archives: 2220 Beverly Blvd, Westlake; a nonprofit space with a lounge, theater and archives, programming concerts, screenings and talks, 21+ when the bar is open. Some free events go out only to its email list.
    - Healing Force of the Universe: a record store with intimate concerts, at 1200 E Walnut St, Pasadena. Its site (checked December 1, 2026) says it plans to leave Pasadena after this season for G-Son Studios (the Beastie Boys' old studio) on Glendale Blvd in Atwater Village, if fundraising comes through. When it moves, update its address and neighborhood. If JamBase lists the new room as a new venue, delete its entry in `data/jambase_ids.json` so it's searched again.
    - 31 venues now.
  - **Resident Advisor** (asked November 29, 2026, for DJ nights): no public API or developer keys; third-party tools use its site's internal GraphQL endpoint, which is scraping, so it isn't used. DJ nights by tracked artists are Muse's job (below).
  - **Division of work with Muse** (owner, November 29, 2026): [MUSE.md](MUSE.md) tells Muse what JamBase, Eventbrite, the Eater feed and MusicBrainz already cover and what's left for it: Instagram-only venues (Footsie's, Solarc, Old Towne Pub, Justine's, The Baked Potato), tracked DJs' club nights and Despacio, four non-venue music accounts, and album announcements, all added by pull request to `config/music-shows.json` or `config/manual-releases.json`. Each account in `config/instagram-watchlist.json` has `muse` (watch 16, skip 26, hold 22 as of November 30, 2026) and `covered_by`. The 24 restaurant and event accounts are on hold until the owner decides their use. The watchlist came from Muse's pull request #6, cleaned of the owner's name and following data before merging.
  - **No "All venue calendars" expander** (owner, November 29, 2026): with JamBase and Eventbrite filling What's on, the venue link cards were taken off the page. `calendar_url` stays in `config/music-venues.json` for reference and in case they come back.
  - **Links go straight to the ticket seller** (owner, November 30, 2026: "the link in any list should go directly to where you buy tickets"). JamBase's attribution rules allow each event to link "its ticket link exactly as the API returns it", with the JamBase page as the fallback, so `jambase.py` saves each show's primary ticket offer (`offers[]` with `url`, `category` marking primary or secondary, and `seller`) and `live_music.py` links that; resale marketplaces (StubHub, Vivid Seats, SeatGeek and others) are skipped, and a show with no ticket link keeps its JamBase page. Links keep `rel="nofollow"`, and JamBase's Ticketmaster links go through its own referral redirect (`ticketmaster.evyy.net`), used as given. First run: all 82 JamBase shows had a ticket link (Ticketmaster 27, AXS 16, DICE 15, TicketWeb 10, OpenDate 6, others 8). The Comedy Store's reader now uses each show's Leap Events "Buy Tickets" link from its week page. Already direct: Eventbrite, The Upstairs (Tixr), The Ice House (Leap Events), the Roadhouse (OpenDate, DICE), The Elysian (its Opendate-run show pages). Still one click from buying: Hollywood Improv and Dynasty Typewriter, whose ticket links are only on each show's own page (reading them would add about 25 page reads a day).
  - **Permanent Records Roadhouse's own calendar** (owner, November 29, 2026): JamBase listed only its ticketed concerts (13 in two weeks) and missed Music Trivia, Cupid Comedy, a free all-day event and one show; its page (permanentrecordsroadhouse.com, a plain HTML table; no robots.txt, no terms found) lists everything, out to May. `fetchers/venue_pages.py` reads it daily (one request) and `live_music.py` uses it **instead of JamBase** for that venue; a hand-entered show still wins on the same night. Rows saying the venue is closed or "Details coming soon" are skipped; prices are tidied ("$10 advance, $15 at the door"); trivia and comedy nights are labeled. The page lists no karaoke; if the Roadhouse holds karaoke it's announced elsewhere (Instagram), so Muse's watchlist marks it "watch" for non-ticketed nights. First read: 32 listings. Other venues can be added to `READERS` in `venue_pages.py` the same way, after the owner approves each.
  - **A show's kind is decided in one place** (refactor, December 1, 2026; owner's go-ahead): `classify_show` in `fetchers/common.py`. `live_music.py` (hand-entered shows, venue calendars, JamBase) and `eventbrite_shows.py` call it, `venue_pages.py` uses its title rule (`title_kind`), and every show in the data now carries a `kind`: music (the default), comedy, karaoke, trivia, bingo, wrestling or event. Order: a hand correction in `config/show-kinds.json`; then a specific kind from the source (a club, Eventbrite's category, DICE, a tracked act's own kind); then the words karaoke, trivia or bingo in the title, even when the source files it under music; then "comedy" in the title when the source says nothing; otherwise music. **The page no longer looks at titles**: `app.js` reads `kind` through three small sets (`NOT_CONCERTS`, `MISC_KINDS`, `KIND_LABELS`). Before this the same rules were in three fetchers and three places in `app.js`, and the notes below that say the page checks titles describe that earlier version. Checked on the page before and after: Live music, Comedy and Before/After Dinner listed the same shows in the same order and filters. One visible change: a row's kind label is left off when its title already says it ("Karaoke Night" no longer has "Karaoke" under it). `tests/test_show_kinds.py` (11 checks, standard library `unittest`) covers the rule; `.github/workflows/tests.yml` runs it on pushes that touch `fetchers/`, `tests/` or the corrections file. To change how shows are sorted, change `classify_show` (and its tests) for what a show *is*, and the three sets in `app.js` for where each kind is *shown*.
  - **Show kinds: hand corrections and a JamBase cross-check** (December 1, 2026). Popular Kids Club at Permanent Records Roadhouse (Dec 2) showed under Music though its DICE page calls it comedy: the Roadhouse's calendar row gives only the name, `venue_pages.py` marks comedy only when the title says "comedy", and the page treats anything unlabeled as music. Two fixes:
    - `config/show-kinds.json`: hand corrections (title words, optional venue, kind: music, comedy, trivia, karaoke, wrestling or event). They win over every source's kind, in `live_music.py` (JamBase, venue calendars, hand-entered) and `eventbrite_shows.py`. "event" is for nights that are neither music nor comedy (markets, fairs) and sits under Misc. Started with Popular Kids Club (comedy) and Permanent Damage (a free noon-to-8 event, event).
    - Cross-check: JamBase's venue search asks for concerts only, so in `live_music.py` a venue-calendar row with no kind, at a venue JamBase covers (resolved in `data/jambase_ids.json`), that JamBase doesn't list that night under any shared name (title or lineup, whole words) is marked `unconfirmed` and goes under Misc., not Music; the job output lists these and so does `unconfirmed` in `data/live_music.json`. It runs only on JamBase data under 36 hours old and only inside the window, and skips tracked artists. Against the week of December 1 it flagged exactly Popular Kids Club and Permanent Damage. A real concert JamBase misses would also land under Misc.; a "music" entry in show-kinds fixes that. Venues JamBase doesn't cover (The High Low) aren't checked.
    - **DICE event types** (built December 1, 2026, owner's choice): DICE has no public API, its US Terms of Use (March 10, 2026) forbid crawling its pages with scripts, and its robots.txt allows general crawlers but blocks AI crawlers (ClaudeBot and others) by name; the owner chose to read it anyway. So Claude doesn't open DICE pages itself: the parser was written from a copy of the Popular Kids Club page the owner saved. In the daily `venue_pages.py` run, a venue-calendar row with no kind whose ticket link goes to DICE (`link.dice.fm` or `dice.fm/event/`), inside the What's on window, gets its DICE page read. A short link that answers with a forwarding page is followed to the `dice.fm/event/` address in it. Each show is read once: the answer is kept as `dice_kind` in `data/venue_pages.json` and reused. There are at most 8 reads a day (`DICE_MAX_PER_RUN`), and only the kind is kept. The kind comes from the event's schema.org JSON-LD `@type` (`ComedyEvent` → comedy; `MusicEvent` or `DanceEvent` → music; any other specific type → event; a plain `Event` decides nothing); the fallback is the page state's `tags_types` value (`culture:comedy` → comedy, `music:…` → music, other → event). Only the comedy form was seen on a real page; the music values are assumed. Comedy and event become the row's kind; music leaves the kind empty, but `live_music.py` then skips the JamBase cross-check for that row. A failed read is logged (`dice` counts in the data) and changes nothing else. **Not yet run against DICE:** the first daily run will show whether DICE's firewall lets the job's requests through. If it answers 403 the way Don't Tell's did, don't work around the block; the hand corrections and the cross-check still apply. The Popular Kids Club entry in `config/show-kinds.json` stays as a backstop.
  - **Ticketing check, November 29, 2026** (each venue's calendar page, plus the notes above): **Eventbrite**: Nico's (organizer "Baby Battista @ Nico's", 77451581323) and Club Tee Gee's Peacock comedy show (organizer 19355816876). **DICE**: Gold-Diggers, Zebulon, Permanent Records Roadhouse. DICE has no public API, but JamBase already lists all three (11–13 shows each), so DICE needs nothing more. Others: Teragram and The Bellwether link Ticketmaster, 1720 uses Etix, Lodge Room its own ticket site; The Echo, Echoplex, The Wiltern and The Belasco blocked the check (all on JamBase).
  - **Small venues: comedy and music** (owner, November 29, 2026): for Nico's and Club Tee Gee, What's on lists both comedy and music. `fetchers/eventbrite_shows.py` reads each venue's Eventbrite organizers (the `eventbrite` block in `config/music-venues.json`: `organizers`, `kinds`), keeps the next two weeks, and sorts each show into comedy (title or category says comedy, stand-up, open mic, improv) or music (Eventbrite's Music category, or a music word in the title); anything else, such as wine tastings, is left out. Comedy rows are labeled "Comedy". Per Eventbrite's API terms (no storing past events) it runs in the deploy step and its file is never committed (`.gitignore`); the page merges it in, skipping a show already listed that night at that venue. Free, a few calls per deploy. Uses the owner's `EVENTBRITE_TOKEN` secret, his Eventbrite **Private Token** (the API Key from the same page gives 401). Live November 29, 2026: the first run kept 30 shows in two weeks (Nico's 17 comedy, 11 music; Club Tee Gee's Peacock twice); a wine tasting was correctly left out. The organizer-events endpoint rejects `time_filter` and `page_size` (400), so the job asks with `start_date.range_start`/`range_end` and `only_public`, and an error now includes Eventbrite's own explanation.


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

- **Area:** the owner chose Greater LA, giving Pasadena, Long Beach, and Inglewood as examples. Treat that as Los Angeles County. **Narrowed November 29, 2026:** "only events in the greater Los Angeles and Long Beach areas; Pomona should not be included". `config/la-county.json` now leaves out the Pomona Valley (Pomona, Claremont, La Verne, San Dimas, Diamond Bar, Walnut), the Antelope Valley (Lancaster, Palmdale), the Santa Clarita Valley (Santa Clarita, Valencia, Newhall, Saugus, Canyon Country) and Avalon; they're listed under `excluded` for reference. Leave out Orange County, Ventura County, the Inland Empire, and anything farther.
- Ticketmaster's Los Angeles market is larger than the county, so filter its results by venue city or coordinates after fetching. Keep the area definition in config so the owner can widen it later.
- One entry, Despacio, is exempt from the area rule. See the notes under "No festivals".

- **Artist list:** the live-shows file described in section 1 (for example `config/live-artists.json`), which is separate from the album list. Resolve its names to MusicBrainz IDs the same way and use the IDs to match artists across sources.

**Starting live-shows list (59 entries, from the owner)**

The owner asked for the album list minus acts that no longer perform, plus four additions.

| Artist | Note for matching |
|---|---|
| Freddie Gibbs | |
| The Alchemist | The hip-hop producer. Counts whenever he appears on a bill, headliner, guest or DJ (owner, November 29, 2026; the headline-only rule was removed). |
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
| Fuzz | Added for live shows only. Ty Segall's band (with Charles Moothart and Chad Ubovich), confirmed by the owner. MusicBrainz has 17 artists named Fuzz; the hint "rock 2012" picks this one (USA rock band, formed 2012, members confirmed). |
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
| Pentagram | The American doom metal band with Bobby Liebling, confirmed by the owner. MusicBrainz has 7 artists named Pentagram; the hint "doom metal" picks this one (formed 1971, Liebling listed as a member). |
| Darkside | Nicolas Jaar & Dave Harrington. Added by the owner on November 28, 2026, for both lists. MusicBrainz lists it as DARKSIDE ("US electronic band from NYC", members include Jaar and Harrington); 22 artists share the name, so the entry has the hint "electronic NYC". |
| Moodymann | Kenny Dixon Jr., the Detroit house producer and DJ. Added by the owner on November 28, 2026, for both lists (written "Moodyman"; MusicBrainz has that as an alias of Moodymann, and both resolve to the same artist). DJ sets are often sold outside Ticketmaster, so expect gaps for live shows. |
| Dwight Yoakam | Added for live shows by the owner on November 28, 2026. |
| Yussef Dayes | The London jazz drummer. Added for live shows by the owner on November 28, 2026. |
| Wheeler Walker Jr. | Ben Hoffman's outlaw-country persona. Added for live shows by the owner on November 29, 2026. |
| Gibby Haynes | The Butthole Surfers singer. Added for live shows by the owner on November 29, 2026. |
| Dave Harrington | Half of Darkside with Nicolas Jaar. Added for live shows by the owner on November 29, 2026. MusicBrainz also has a modern classical composer by this name; the hint "Jaar" picks this one. |
| Game Changer Wrestling | Added by the owner on November 29, 2026: announced Los Angeles County shows only, from GCW's Eventbrite page (see "Game Changer Wrestling in Your artists" above). |
| Lucha VaVOOM | Added by the owner on November 30, 2026: lucha libre, burlesque and comedy; both Miss Rita's Lucha VaVOOM and Lucha VaVoom de La Liz, greater LA only, labeled "Wrestling" (see "Lucha VaVOOM" above). |
| Nu Genea | The Naples duo, formerly Nu Guinea (both names matched). Added by the owner on November 29, 2026. |
| Joe Russo's Almost Dead | The Grateful Dead–inspired band led by Joe Russo; "JRAD" also matched. Added by the owner on November 29, 2026. |
| Julian Lage | The jazz guitarist. Added by the owner on November 29, 2026. |
| Neil Young | Added by the owner on November 29, 2026. MusicBrainz has three; the hint "Canadian" picks the songwriter. Also matched as Neil Young & Crazy Horse and Neil Young and the Chrome Hearts. |
| Pino Palladino | The bassist, often with Blake Mills. Added by the owner on November 29, 2026. |
| André 3000 | Also matched as "Andre 3000". Added by the owner on November 29, 2026. |
| Mike Watt | The San Pedro bassist (Minutemen, fIREHOSE). Added by the owner on December 1, 2026. MusicBrainz has three; the hint "Minutemen" picks him. His band billings (Mike Watt + The Missingmen, Mike Watt and the Secondmen) contain his name, so they match too. |
| Terry Allen | The Lubbock songwriter and artist. Added by the owner on December 1, 2026. MusicBrainz also has a swing-era singer by this name; the hint "painter" picks the songwriter. Terry Allen & the Panhandle Mystery Band contains his name, so it matches too. |

That makes 62 entries. Left out on purpose because they no longer perform: Waylon Jennings, Prince, and Grateful Dead.

An artist with no upcoming shows simply shows nothing. Do not display "no shows found" rows for each one.
- **Ticketmaster Discovery API (free, start here).** Search events by artist (attraction) within the Los Angeles market. It covers shows Ticketmaster sells, so small-room shows on other platforms will be missing. Quota and base URL are in section 4.
- **JamBase Data API (broader, may cost money).** It combines Ticketmaster with dozens of other ticketing and venue sources, supports lookups by external IDs such as MusicBrainz, and has an `eventType=concert` filter. It offers a trial and paid plans. Check current pricing and ask the owner before subscribing.
- **Not available:** the Bandsintown API is limited to artists and their representatives, and Songkick is reported to have stopped issuing keys for hobby projects.

**Source check, November 28, 2026 (before building Part C)**

- **Ticketmaster sign-up now needs a company email.** The developer registration form asks for first and last name, company name, company site URL, phone, email and a one-sentence use case, and says requests from personal email addresses (Gmail, Outlook, Yahoo) "will not be approved". No payment fields. Whether the owner can or wants to apply this way is open.
- Ticketmaster's default quota is now **2 requests per second and 5,000 per day** (not 5 per second as written above). A daily run for 45 artists needs about 100 calls.
- Ticketmaster General Terms of Use (last updated June 27, 2023): don't cache or store Event Content "other than for reasonable periods in order to provide the service" (a daily refresh fits); remove Event Content within 24 hours if its owner asks; and disclose in a privacy policy or **in the footer of each page** how the app collects, uses, stores and discloses visitor data, including third parties that may set cookies. If Ticketmaster is used, add a footer line saying the page collects no visitor data and loads nothing from third parties.
- **JamBase Data pricing:** the Developer plan is $0 a month for non-commercial use, with 1,000 calls a month included, then **$0.05 per call**, events up to 6 months ahead, attribution required. Their FAQ: "Calls above that are billed at $0.05 each, so a runaway loop can cost money." That implies a payment method on file, so ask the owner before signing up. Daily runs for 45 artists would be about 1,350 calls a month, over the free quota; a run every three days (about 450) or a hard cap in code would stay inside it. Paid plans start at $500 a month. A 14-day free trial needs no credit card.
- Part C is on hold until the owner picks a source.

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

- **Window: the next two weeks.** The owner wants this list to show only shows in the next 14 days, the same as comedy. **Changed November 29, 2026:** What's on (renamed "Who is playing this week" by the owner the same day) and comedy now look one week ahead (`window_days` 7 in `config/music-venues.json` and `config/comedy-venues.json`); your artists' shows still appear however far ahead. Keep the number of days in config, separately from the comedy setting.
- **Exception for tracked artists (Part C).** The two-week window applies to Parts A and B only. Show a tracked artist's Greater LA show as soon as it is announced, however far ahead, in its own short list above or beside the two-week list. The owner chose this so he sees shows before they sell out.
  - Sort that list by show date and mark shows newly added since the last run, so a fresh announcement stands out.
  - A show inside the two-week window that is also by a tracked artist appears once, in the tracked-artist list.
  - Show on-sale status or date if the source provides it. Do not guess it.
- The same show can arrive from more than one source. De-duplicate on date, venue, and headliner.
- Normalize every show to: headliner, support acts, venue, neighborhood, start time, price range if given, ticket link, source, and reason shown.
- Do not use resale marketplaces, for the same reasons as section 4.

### 6. New films and documentaries

**Repertory film (built November 30, 2026, issue #15).** The owner asked for screenings at LA repertory cinemas, separate from new releases: **every screening in the next week**, with his directors' films, film prints and filmmaker Q&As marked, in **its own section** (not in Before/After Dinner). **Changed November 30, 2026:** renamed **Movies**, moved into New restaurants' old spot (left of Comedy), and the page no longer shows the ★ or director names; `repertory.py` still records `directors` in the data in case they come back. Three are shown, the rest behind "N more this week", like Comedy.

| Cinema | Source | robots.txt | Terms | Requests a day |
|---|---|---|---|---|
| New Beverly Cinema (Fairfax) | Its schedule page, plain HTML (`thenewbev.com/schedule/`); tickets on Veezi, linked from each program page | allows all | none found | 1 |
| Vidiots (Eagle Rock) | Its ticketing system's public listings feed (`/wp-json/nj/v1/showtime/listings`), with a direct ticket link per showtime | allows all but `/purchase/` | nothing on automated access | 1 |
| American Cinematheque (Aero, Egyptian, Los Feliz 3) | The feed its own calendar page loads (`/wp-json/wp/v2/algolia_get_events`, plus `/wp-json/wp/v2/event/taxonomies` for theater, format and event-type names) | allows all | **forbid using the site "to spider, crawl or scrape"**; the owner chose to read it anyway (November 30, 2026) | 2 |
| Academy Museum (Miracle Mile) | Its calendar page (program data embedded by its Next.js site: titles, dates, "Screenings" type), then each screening's page for showtimes (schema.org `ScreeningEvent`) | allows all | **call "any robot, spider or other automated device or process" unauthorized**; the owner chose to read it anyway (November 30, 2026) | 1 + about 12 |

- **Marks:** film prints (35mm, 70mm, 16mm, nitrate) from the Cinematheque's format field or the title ("on 35mm", "in 35mm"); guests from the Cinematheque's event type and card note ("Q&A with filmmaker Paweł Pawlikowski", shown on the row; pre-recorded introductions don't count) or the title ("in person", Academy Museum's "with Jessica Lange", where film titles are italic and names aren't); sold out from New Beverly's listing.
- **Directors:** `config/film-directors.json` holds the five directors from section 6 with their films, written from general knowledge (it may miss titles; the owner can add them). A screening counts when its title names one of those films or the director. Titles other films share (The Game, Seven, Zodiac, The Killer, Woyzeck…) carry a `year` and `needs_year`, and count only when the cinema gives the year (Vidiots) or decade (Cinematheque). The Further Mis-Adventures of Cliff Booth (Fincher directing Tarantino's script) is listed under both. Section 6 will use the same file once TMDB is set up.
- Members-only Cinematheque screenings and its Directors Village, Culver and virtual events are left out. The Cinematheque's all-capital titles are put in title case. Each cinema is read on its own and keeps its last good screenings if its schedule fails; the health check watches each one's count.
- First run (November 30, 2026): New Beverly 12, Cinematheque 32, Vidiots 18, Academy Museum 13 screenings in the week.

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
- Each team shows its overall record (and standing), the next game only (the owner changed this from three to two, then to one, on November 28, 2026, to save space) with day, date, and time in Los Angeles time, and an expander with the full schedule including results.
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

- **Album releases:** no singles, no plain reissues, and a look-back of 30 days (set by the owner).
- **Festivals:** small one-day local festivals are excluded along with the big ones.
- **Justine's Wine Bar:** starts as a link card with hand-entered nights, because no music schedule was found.
- **Comedy:** no general "other LA comedy" list.
- **Stack:** plain HTML, CSS, and JavaScript for the page, with Python fetch scripts. Confirmed by the owner on November 28, 2026.
- **Films:** upcoming releases plus the last 60 days, US release dates, director credits only, no posters.
- **Top tiles:** order is weather, word of the day.
- **Album releases:** mixtapes are included and labeled.
- **Word of the day:** vulgar Mexican Spanish words are included but marked, with a switch to turn them off.

## Working agreements

- Ask before adding a new data source. State whether it has an API or feed, its rate limits, its cost, and its terms on automated access.
- Build one piece end to end (fetch, store, display) before starting the next. Suggested order: the three conditions tiles, starting with Los Angeles weather (free APIs, no keys, quick to verify), the word of the day tile, the S&P 500 widget, album release dates, live music by tracked artist (same lookup code, separate artist file), new restaurants, date night (depends on new restaurants), then one venue audit covering both the comedy clubs and the live music venues, the wrestling list inside section 4 (it reuses the Ticketmaster and news-feed code built earlier), and the films section once the owner has a TMDB key and has supplied names.
- Design for both a desktop browser (it is the owner's homepage) and a phone screen.
