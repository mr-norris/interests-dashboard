// Renders the dashboard from the JSON files in data/. The page never calls an outside service:
// GitHub Actions refreshes data/*.json on a schedule (see .github/workflows).
"use strict";

const TZ = "America/Los_Angeles";
const fmt = (opts) => new Intl.DateTimeFormat("en-US", { timeZone: TZ, ...opts });
const fmtDay = fmt({ weekday: "short", month: "short", day: "numeric" });
const fmtWeekday = fmt({ weekday: "short" });
const fmtYear = fmt({ year: "numeric" });
const fmtTime = fmt({ hour: "numeric", minute: "2-digit", timeZoneName: "short" });
const fmtStamp = fmt({ weekday: "short", hour: "numeric", minute: "2-digit", timeZoneName: "short" });

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}
function safeLink(href, text, cls) {
  if (!href || !/^https:\/\//.test(href)) return el("span", cls, text);
  const a = el("a", cls, text);
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener";
  return a;
}
const round = (n) => (n == null ? "–" : Math.round(n));
const hoursSince = (iso) => (Date.now() - new Date(iso).getTime()) / 36e5;

function ageText(iso) {
  const h = hoursSince(iso);
  if (h < 1) return `${Math.max(1, Math.round(h * 60))} min old`;
  if (h < 48) return `${Math.round(h)} h old`;
  return `${Math.round(h / 24)} days old`;
}

async function loadData(name) {
  // no-cache: revalidate with the server so a fresh hourly file shows up right away.
  const r = await fetch(`data/${name}.json`, { cache: "no-cache" });
  if (!r.ok) throw new Error(`data/${name}.json: ${r.status}`);
  return r.json();
}

// Shown when the latest scheduled fetch failed and the page is using older data.
function failureNote(file) {
  if (!file.error) return null;
  const when = file.fetched_at ? `showing data from ${fmtStamp.format(new Date(file.fetched_at))}` : "no data yet";
  return el("p", "err", `Last update failed, ${when}.`);
}

// ---------- Weather ----------

// WMO weather codes (Open-Meteo) → short label and icon name.
const WMO = {
  0: ["Clear", "clear"], 1: ["Mostly clear", "clear"], 2: ["Partly cloudy", "partly"], 3: ["Overcast", "cloud"],
  45: ["Fog", "fog"], 48: ["Freezing fog", "fog"],
  51: ["Light drizzle", "rain"], 53: ["Drizzle", "rain"], 55: ["Heavy drizzle", "rain"],
  56: ["Freezing drizzle", "rain"], 57: ["Freezing drizzle", "rain"],
  61: ["Light rain", "rain"], 63: ["Rain", "rain"], 65: ["Heavy rain", "rain"],
  66: ["Freezing rain", "rain"], 67: ["Freezing rain", "rain"],
  71: ["Light snow", "snow"], 73: ["Snow", "snow"], 75: ["Heavy snow", "snow"], 77: ["Snow grains", "snow"],
  80: ["Light showers", "rain"], 81: ["Showers", "rain"], 82: ["Heavy showers", "rain"],
  85: ["Snow showers", "snow"], 86: ["Heavy snow showers", "snow"],
  95: ["Thunderstorms", "storm"], 96: ["Thunderstorms, hail", "storm"], 99: ["Thunderstorms, hail", "storm"],
};
const wmo = (code) => WMO[code] || ["—", "cloud"];

const SVG_NS = "http://www.w3.org/2000/svg";
const CLOUD = "M7 18h10a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7.1 10.6 3.75 3.75 0 0 0 7 18z";
const ICONS = {
  clear: [["circle", { cx: 12, cy: 12, r: 4.5 }], ["path", { d: "M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" }]],
  night: [["path", { d: "M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z" }]],
  partly: [["path", { d: "M8.5 3.5v1.5M3.5 8.5H5M5 5l1 1M12 5l-1 1" }], ["path", { d: "M5.6 10.6A3.5 3.5 0 0 1 11.4 7" }], ["path", { d: "M8 20h9a3.6 3.6 0 0 0 .5-7.15 5 5 0 0 0-9.6-.35A3.75 3.75 0 0 0 8 20z" }]],
  cloud: [["path", { d: CLOUD }]],
  fog: [["path", { d: "M4 9h16M3 13h18M5 17h14" }]],
  rain: [["path", { d: "M7 15h10a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7.1 7.6 3.75 3.75 0 0 0 7 15z" }], ["path", { d: "M8 18l-1 3M12 18l-1 3M16 18l-1 3" }]],
  snow: [["path", { d: "M7 15h10a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7.1 7.6 3.75 3.75 0 0 0 7 15z" }], ["path", { d: "M8 19h.01M12 19h.01M16 19h.01M10 22h.01M14 22h.01" }]],
  storm: [["path", { d: "M7 15h10a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7.1 7.6 3.75 3.75 0 0 0 7 15z" }], ["path", { d: "M12.5 15l-2 3.5h3l-2 3.5" }]],
};
function icon(name) {
  const wrap = el("span", "wx-icon");
  wrap.setAttribute("aria-hidden", "true");
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.6");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  for (const [tag, attrs] of ICONS[name] || ICONS.cloud) {
    const n = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    svg.append(n);
  }
  wrap.append(svg);
  return wrap;
}

// "2026-11-30" is a calendar date in LA; anchor it at noon UTC so it formats to the same day.
const dateOnly = (s) => new Date(s + "T12:00:00Z");

function renderWeather(file) {
  const tile = document.getElementById("weather-tile");
  const w = file.data;
  const summary = el("summary");
  summary.append(el("span", "tile-label", (w && w.label) || "Downtown LA"));
  const body = el("span", "tile-body");
  summary.append(body);
  tile.replaceChildren(summary);

  if (!w) {
    body.append(failureNote(file) || el("span", "note", "No weather data yet."));
    return;
  }

  const c = w.current;
  const [label, iconName] = wmo(c.weather_code);
  const now = el("span", "wx-now");
  now.append(icon(iconName === "clear" && !c.is_day ? "night" : iconName), el("span", "wx-temp", `${round(c.temperature_f)}°`));
  body.append(now, el("span", "wx-cond", label));

  const today = w.daily[0];
  if (today) body.append(el("span", "wx-hl", `H ${round(today.high_f)}°  L ${round(today.low_f)}°`));

  // The reading's time shows only when it is old (owner, December 8, 2026: less text on the page).
  if (hoursSince(c.time) > (w.stale_after_hours || 3)) {
    const asOf = el("span", "meta", `as of ${fmtTime.format(new Date(c.time))}`);
    asOf.append(" ", el("span", "chip", ageText(c.time)));
    body.append(asOf);
  }

  // Active alerts always show on the collapsed tile.
  if (w.alerts && w.alerts.length) {
    for (const a of w.alerts) {
      const until = a.ends ? ` until ${fmtStamp.format(new Date(a.ends))}` : "";
      body.append(el("span", "wx-alert", `${a.event}${until}`));
    }
  }
  const fail = failureNote(file);
  if (fail) body.append(fail);

  // Expanded: seven-day forecast, already in the stored data.
  const detail = el("div", "tile-detail");
  const ul = el("ul", "wx-days");
  w.daily.forEach((d, i) => {
    const [dl, di] = wmo(d.weather_code);
    const li = el("li");
    li.title = dl;
    li.append(
      el("span", null, i === 0 ? "Today" : fmtWeekday.format(dateOnly(d.date))),
      icon(di),
      el("span", "cond", `${round(d.high_f)}° / ${round(d.low_f)}°`),
      el("span", "rain", d.precip_prob == null ? "" : `${d.precip_prob}% rain`),
    );
    ul.append(li);
  });
  detail.append(ul);

  const extra = el("p", "wx-extra");
  if (c.wind_mph != null) extra.append(el("span", null, `Wind now ${round(c.wind_mph)} mph ${c.wind_dir || ""}`.trim()));
  if (w.alerts && w.alerts.length) {
    for (const a of w.alerts) if (a.headline) extra.append(el("span", null, a.headline));
  } else if (w.alerts_error) {
    extra.append(el("span", null, "Weather alerts couldn't be checked on the last update."));
  }
  extra.append(safeLink(w.forecast_link, "Full NWS forecast"));
  detail.append(extra);
  tile.append(detail);
}

// ---------- Word of the day ----------

const REGISTER_LABEL = { everyday: "everyday", colloquial: "colloquial", vulgar: "vulgar" };

// The entry for today's date in Los Angeles, else the latest one before it.
function forToday(list) {
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date()); // YYYY-MM-DD
  const past = (list || []).filter((x) => x.date <= today);
  return past.find((x) => x.date === today) || past[past.length - 1] || null;
}

function wordHead(lang, word, pos, register) {
  const head = el("span", "wd-word");
  head.append(el("span", "lang", lang), word, " ");
  if (pos) head.append(el("span", "wd-pos", pos));
  if (register && register !== "everyday") head.append(el("span", "wd-reg " + register, REGISTER_LABEL[register] || register));
  return head;
}

function renderWord(file) {
  const tile = document.getElementById("word-tile");
  const summary = el("summary");
  summary.append(el("span", "tile-label", "Word of the day"));
  const body = el("span", "tile-body");
  summary.append(body);
  const detail = el("div", "tile-detail");
  tile.replaceChildren(summary, detail);

  const d = file.data;
  if (!d) {
    body.append(failureNote(file) || el("span", "note", "No words yet."));
    return;
  }
  const en = forToday(d.english);
  const es = forToday(d.spanish);

  // Collapsed: each word with a one-line meaning.
  if (en) {
    const b = el("span", "wd");
    b.append(wordHead("EN", en.word, en.pos), el("span", "wd-line", en.definition || ""));
    body.append(b);
  } else {
    body.append(el("span", "note", "English word unavailable."));
  }
  if (es) {
    const b = el("span", "wd");
    b.append(wordHead("ES", es.word, es.pos, es.register), el("span", "wd-line", es.gloss_en));
    body.append(b);
  }
  const fail = failureNote(file);
  if (fail) body.append(fail);

  // Expanded: the Spanish meaning and example, and more English senses.
  if (es) {
    const block = el("div", "mx-block");
    block.append(el("h4", null, "Español de México"));
    block.append(wordHead("ES", es.word, es.pos, es.register));
    block.append(el("p", "mx-text", es.meaning_es));
    const ex = el("p", "mx-text");
    ex.append(el("i", null, es.example));
    block.append(ex, el("span", "meta", `English: ${es.gloss_en}`));
    const links = el("span", "links");
    links.append(safeLink(es.dem_link, "DEM (El Colegio de México)"), safeLink(es.rae_link, "RAE"));
    block.append(links);
    detail.append(block);
  }
  if (en) {
    const block = el("div", "mx-block");
    block.append(el("h4", null, "English"));
    block.append(wordHead("EN", en.word, en.pos));
    const senses = en.senses && en.senses.length ? en.senses : [en.definition].filter(Boolean);
    if (senses.length > 1) {
      const ol = el("ol", "mx-text");
      ol.style.paddingLeft = "1.2rem";
      ol.style.margin = "0";
      for (const s of senses) ol.append(el("li", null, s));
      block.append(ol);
    } else if (senses.length) block.append(el("p", "mx-text", senses[0]));
    block.append(safeLink(en.link, "Full entry on Wiktionary"));
    detail.append(block);
  } else if (d.english_error) {
    detail.append(el("p", "note", "The English word couldn't be loaded on the last update."));
  }
  const note = el("p", "wx-extra");
  note.append(el("span", null, "The Spanish word list was drafted by an AI and may contain errors."));
  detail.append(note);
}

// ---------- Live music ----------

function showRows(list, withYear, timeOnly, noStar) {
  return list.map((s) => {
    const li = el("li");
    const d = new Date(s.start);
    // Shows abroad (Despacio) are given in local time there, with its zone; everything else in LA time.
    const zone = s.tz && s.tz !== TZ ? { timeZone: s.tz } : null;
    const day = zone ? new Intl.DateTimeFormat("en-US", { ...zone, weekday: "short", month: "short", day: "numeric" }) : fmtDay;
    const time = zone ? new Intl.DateTimeFormat("en-US", { ...zone, hour: "numeric", minute: "2-digit", timeZoneName: "short" }) : fmtTime;
    // timeOnly: the day is already given by a heading above the rows (Before/After Dinner).
    const when = el("span", "rel-date", timeOnly ? "" : s.whenText || day.format(d) + (withYear && fmtYear.format(d) !== fmtYear.format(new Date()) ? `, ${fmtYear.format(d)}` : ""));
    if (s.whenSub) when.append(el("span", "sub", s.whenSub));
    else if (!s.noTime) when.append(el("span", "sub", zone ? time.format(d) + " local" : time.format(d).replace(/ (PST|PDT)$/, "")));
    const main = el("span", "rel-main");
    const t = el("span", "rel-title");
    const a = safeLink(s.link, s.title);
    if (s.source === "jambase" && a.tagName === "A") a.rel = "noopener nofollow"; // JamBase display terms
    t.append(a);
    if (s.status) t.append(el("span", "dn-new", s.status));
    main.append(t, el("span", "rel-artist", s.venue + (s.recurring ? " · weekly" : "")));
    const bits = [];
    // The kind's label, unless the title already says it ("Karaoke Night" needs no "Karaoke" under it).
    // The venue's label, e.g. "Museum" (config/music-venues.json), unless its name already says it.
    if (s.tag && !(s.venue || "").includes(s.tag)) bits.push(s.tag);
    const label = KIND_LABELS[s.kind];
    if (label && !(s.title || "").toLowerCase().includes(label.toLowerCase())) bits.push(label);
    if (s.kind === "art") bits.push(s.artLabel);
    if (s.extra) bits.push(...s.extra.filter(Boolean));
    if (s.cover) bits.push(s.cover === "Free" ? "Free" : `Cover ${s.cover}`);
    const clock = new Intl.DateTimeFormat("en-US", { timeZone: zone ? s.tz : TZ, hour: "numeric", minute: "2-digit" });
    if (s.doors) bits.push(`Doors ${clock.format(new Date(s.doors))}`);
    if (s.performers && s.performers.length) bits.push(s.performers.join(", "));
    if (bits.length) main.append(el("span", "rel-type", bits.join(" · ")));
    // The star names the tracked artist; Coming up: your artists doesn't need it (owner, November 29, 2026).
    if (!noStar && s.tracked && s.tracked.length) main.append(el("span", "star", `★ ${s.tracked.join(", ")}`));
    li.append(when, main);
    return li;
  });
}

// The next few shows, then the rest behind an expander (owner: three per list, November 29, 2026).
// ---------- Neighborhood filter ----------

// One button per Eastside neighborhood above the sections (owner, December 7, 2026; issue #27). Pressing one or
// more narrows every section that lists places or events (owner, December 8, 2026): Restaurants, Before/After
// Dinner, Quick Bites, Drinks, Movies, Comedy and Live music. A section added later must follow the buttons too.
// Only the weather and word tiles are outside it: they have no neighborhood. The choice is never
// stored, so every visit starts with everything showing. The page only compares names: the daily jobs give each
// venue, cinema, screening and art row its neighborhood as `hood` (the button's name, or nothing when the place
// is elsewhere).
const hoodFilter = new Set();
const venueHoods = new Map(); // venue or club name → its Eastside neighborhood
const hoodRedraws = {};       // section → the function that redraws it for the current choice
let hoodButtons = []; // { label, hoods: [neighborhood names] }; a button can cover more than one neighborhood
// The buttons chosen this visit, by label, in the order chosen: these float at the top of the window once the
// button row has scrolled away, so a choice can be turned off and back on from anywhere on the page (owner,
// December 8, 2026). One turned off in the floating bar stays there, unpressed; one turned off in the row itself,
// or by Clear, leaves it. Like the choice, it is never stored.
let hoodFloat = [];
const inHoods = (hood) => !hoodFilter.size || (!!hood && hoodFilter.has(hood));
function noteVenueHoods(venues) {
  for (const v of venues || []) if (v.hood) venueHoods.set(v.name, v.hood);
}
// A show's neighborhood: its own when the data gives one (a hand-entered show at a venue off the venue list),
// otherwise its venue's.
const showHood = (s) => s.hood || venueHoods.get(s.venue);
// The pressed buttons' labels: "Highland Park", "Highland Park or Eagle Rock", then "these neighborhoods".
const hoodPressed = (btn) => btn.hoods.every((h) => hoodFilter.has(h));
function hoodPhrase() {
  const names = hoodButtons.filter(hoodPressed).map((btn) => btn.label);
  return names.length <= 2 ? names.join(" or ") : "these neighborhoods";
}
// `list` is the buttons from data/date_night.json: a label and the neighborhoods it covers (config/eastside.json
// can give two neighborhoods one button, as with Cypress & Glassell Park). A plain name is its own button.
function drawHoodFilters(list) {
  const bar = document.getElementById("hood-filters");
  if (!bar || !Array.isArray(list) || !list.length || bar.childNodes.length) return;
  // Alphabetical (owner, December 7, 2026), whatever order the config lists them in.
  hoodButtons = list.map((x) => (typeof x === "string" ? { label: x, hoods: [x] } : x))
    .filter((x) => x && x.label && Array.isArray(x.hoods) && x.hoods.length)
    .sort((a, b) => a.label.localeCompare(b.label));
  const clear = el("button", "hood-clear", "Clear");
  clear.type = "button";
  const float = document.getElementById("hood-float");
  let rowGone = false; // the button row has scrolled off the top of the window
  const hoodButton = (btn, fromFloat) => {
    const b = el("button", "hood-filter", btn.label);
    b.type = "button";
    b.setAttribute("aria-pressed", hoodPressed(btn) ? "true" : "false");
    b.addEventListener("click", () => {
      const on = hoodPressed(btn);
      for (const h of btn.hoods) { if (on) hoodFilter.delete(h); else hoodFilter.add(h); }
      if (!on) { if (!hoodFloat.includes(btn.label)) hoodFloat.push(btn.label); }
      else if (!fromFloat) hoodFloat = hoodFloat.filter((l) => l !== btn.label);
      changed(fromFloat);
    });
    return b;
  };
  const clearAll = (fromFloat) => { hoodFilter.clear(); hoodFloat = []; changed(fromFloat); };
  const drawFloat = () => {
    if (!float) return;
    const chosen = hoodFloat.map((label) => hoodButtons.find((x) => x.label === label)).filter(Boolean);
    if (!rowGone || !chosen.length) { float.hidden = true; float.replaceChildren(); return; }
    // Redrawn whole, so keep the keyboard's place on the button just pressed.
    const focused = float.contains(document.activeElement) ? document.activeElement.textContent : null;
    const off = el("button", "hood-clear", "Clear");
    off.type = "button";
    off.addEventListener("click", () => clearAll(true));
    const row = el("div", "hood-float-in");
    row.append(...chosen.map((btn) => hoodButton(btn, true)), off);
    float.replaceChildren(row);
    float.hidden = false;
    if (focused) { const again = [...row.children].find((b) => b.textContent === focused); if (again) again.focus(); }
  };
  // A press in the floating bar happens partway down the page, and the sections above change height with it:
  // hold the section at the top of the window where it was, so the page doesn't jump under the reader.
  const changed = (keepPlace) => {
    const edge = float && !float.hidden ? float.offsetHeight + 8 : 0;
    const anchor = keepPlace ? [...document.querySelectorAll("main .section")].find((s) => s.getBoundingClientRect().bottom > edge) : null;
    const before = anchor ? anchor.getBoundingClientRect().top : 0;
    bar.querySelectorAll("button.hood-filter").forEach((b, i) => b.setAttribute("aria-pressed", hoodPressed(hoodButtons[i]) ? "true" : "false"));
    clear.hidden = !hoodFilter.size;
    for (const redraw of Object.values(hoodRedraws)) {
      try { redraw(); } catch (e) { console.error(e); }
    }
    drawFloat();
    if (anchor) {
      const hold = () => {
        const moved = anchor.getBoundingClientRect().top - before;
        if (Math.abs(moved) > 1) window.scrollBy({ top: moved, behavior: "instant" });
      };
      hold();
      // Before/After Dinner refits itself to the Restaurants cards a frame later: hold the place through that too.
      requestAnimationFrame(() => requestAnimationFrame(hold));
    }
  };
  clear.hidden = true;
  clear.addEventListener("click", () => clearAll(false));
  bar.replaceChildren(...hoodButtons.map((btn) => hoodButton(btn, false)), clear);
  bar.hidden = false;
  if (float && "IntersectionObserver" in window) {
    new IntersectionObserver(([e]) => {
      rowGone = !e.isIntersecting && e.boundingClientRect.bottom <= 0;
      drawFloat();
    }).observe(bar);
  }
}

const MUSIC_FIRST = 3;
function appendShort(box, list, withYear, moreLabel, noStar) {
  const ul = el("ul", "rel-list");
  ul.append(...showRows(list.slice(0, MUSIC_FIRST), withYear, false, noStar));
  box.append(ul);
  if (list.length > MUSIC_FIRST) {
    const more = el("details", "schedule");
    more.append(el("summary", null, moreLabel(list.length - MUSIC_FIRST)));
    const ul2 = el("ul", "rel-list");
    ul2.append(...showRows(list.slice(MUSIC_FIRST), withYear, false, noStar));
    more.append(ul2);
    box.append(more);
  }
}

// The line of menus above Movies, Comedy and Live Music: the date menu, then the place menu. Made when first needed.
function filterBar(key, root) {
  const id = `${key}-filters`;
  let bar = document.getElementById(id);
  if (!bar) {
    bar = el("div", "rep-filter");
    bar.id = id;
    root.before(bar);
  }
  return bar;
}

// The date menu (owner, December 29, 2026): one choice of dates for Movies, Comedy and Live Music. The same menu sits
// in each of the three sections and they change together, so the dates are picked once. Four choices, the owner's
// list: This week (the next seven days, what the page lists on every visit), This weekend (Friday to Sunday), Next
// week (the seven days after this week's) and This month (everything the daily jobs keep: the next 'ahead_days'
// days in each section's data, 30). Like the neighborhood buttons, the choice is never stored. My Picks and
// Before/After Dinner don't follow it. Later dates are less complete than this week: some places announce only a
// week or two ahead.
const DATE_CHOICES = [["week", "This week"], ["weekend", "This weekend"], ["next", "Next week"], ["month", "This month"]];
let dateChoice = "week";
let dateAhead = 0;        // days: the furthest any of the three sections' data reaches
const dateRedraws = {};   // section → the function that redraws it for the chosen dates
const DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
const fmtDow = fmt({ weekday: "short" });
const dayAhead = (n) => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date(Date.now() + n * 864e5));
// The first and last day of this weekend: Friday to Sunday, or what is left of it on a Saturday or Sunday.
function weekendDays() {
  const dow = DOW[fmtDow.format(new Date())];
  if (dow === 0) return [dayAhead(0), dayAhead(0)];
  if (dow === 6) return [dayAhead(0), dayAhead(1)];
  return [dayAhead(5 - dow), dayAhead(7 - dow)];
}
// Is a show starting at `start` inside the chosen dates? `cut` is the section's own "already over" time, and
// `windowDays` its week ('window_days' in its data).
function inDates(start, cut, windowDays) {
  const t = new Date(start).getTime();
  if (!(t > cut)) return false;
  const week = (windowDays || 7) * 864e5;
  if (dateChoice === "month") return t <= Date.now() + dateAhead * 864e5;
  if (dateChoice === "next") return t > Date.now() + week && t <= Date.now() + 2 * week;
  if (dateChoice === "weekend") {
    const day = new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date(t));
    const [first, last] = weekendDays();
    return day >= first && day <= last;
  }
  return t <= Date.now() + week;
}
// The chosen dates in words, for "12 more next week" and "No comedy this weekend."
const DATE_WORDS = { week: "this week", weekend: "this weekend", next: "next week", month: "this month" };
const datePhrase = () => DATE_WORDS[dateChoice] || DATE_WORDS.week;
function dateMenu(key, root, d, redraw) {
  dateRedraws[key] = redraw;
  if (d && d.ahead_days > dateAhead) dateAhead = d.ahead_days;
  if (!(dateAhead > ((d && d.window_days) || 7))) return; // data from before the jobs kept more than a week: no menu
  const bar = filterBar(key, root);
  let menu = bar.querySelector("select.date-menu");
  if (!menu) {
    menu = document.createElement("select");
    menu.className = "date-menu";
    menu.setAttribute("aria-label", "Choose dates for Movies, Comedy and Live Music");
    menu.append(...DATE_CHOICES.map(([value, text]) => { const o = el("option", null, text); o.value = value; return o; }));
    bar.prepend(menu);
  }
  menu.onchange = () => {
    dateChoice = menu.value;
    for (const draw of Object.values(dateRedraws)) draw(); // each redraw sets its own menu to the new choice
    // The redraws close the lists' expanders, so let go of the spacing they pinned.
    for (const row of document.querySelectorAll(".split")) if (!row.querySelector("details.schedule[open]")) unpin(row);
  };
  menu.value = dateChoice;
}

// The drop-down above Movies (owner, December 27, 2026), Comedy and Live Music (owner, December 29, 2026): "All …",
// then each place with something in the chosen dates, alphabetical without a leading "The". One at a time; it works
// together with the neighborhood buttons and the date menu and, like them, is never stored, so every visit starts with
// all places. A place is a row's venue without its room ("Academy Museum · Ted Mann" is the Academy Museum). A chosen
// place stays chosen while the dates change, even with nothing on then. Returns the place chosen, or "".
const placeChoice = {}; // section → the place chosen in its drop-down
const placeOf = (s) => String(s.venue || "").split(" · ")[0];
// Comedy and Live Music show a venue without its leading "The" (owner, December 29, 2026), in the menu and on the rows.
// Display only: the data, the neighborhood lookup and the menu's own values keep the full name.
const noThe = (name) => String(name || "").replace(/^The /, "");
function placeMenu(key, root, list, { all, label }, redraw) {
  const names = new Set(list.map(placeOf));
  if (placeChoice[key]) names.add(placeChoice[key]);
  const places = [...names].filter(Boolean).sort((a, b) => noThe(a).localeCompare(noThe(b)));
  const bar = filterBar(key, root);
  let menu = bar.querySelector("select.place-menu");
  if (places.length < 2 && !placeChoice[key]) {
    if (menu) menu.remove();
    if (!bar.children.length) bar.remove();
    return "";
  }
  if (!menu) {
    menu = document.createElement("select");
    menu.className = "place-menu";
    menu.setAttribute("aria-label", label);
    bar.append(menu);
  }
  menu.onchange = () => {
    placeChoice[key] = menu.value;
    redraw();
    const row = root.closest(".split"); // the redraw closes this list's expander, so let go of the spacing it pinned
    if (row && !row.querySelector("details.schedule[open]")) unpin(row);
  };
  menu.replaceChildren(...[["", all], ...places.map((t) => [t, noThe(t)])].map(([value, text]) => {
    const o = el("option", null, text);
    o.value = value;
    return o;
  }));
  menu.value = placeChoice[key] || "";
  return placeChoice[key] || "";
}

// Every show the jobs found: JamBase and hand-entered (data/live_music.json) plus Eventbrite's
// (data/eventbrite_shows.json, built at deploy time), skipping an Eventbrite show already listed that
// night at that venue. Shared by Live music and Out tonight, so neither fetches anything of its own.
function allShows(d, ebFile) {
  const key = (s) => `${s.start.slice(0, 10)}|${s.venue}|${s.title.toLowerCase().replace(/[^a-z0-9]/g, "")}`;
  const nightVenue = (s) => `${s.start.slice(0, 10)}|${s.venue}`;
  const listed = new Set((d.shows || []).map(key));
  const listedNights = new Set((d.shows || []).filter((s) => s.source === "manual").map(nightVenue));
  const extra = ((ebFile && ebFile.data && ebFile.data.shows) || [])
    .filter((s) => s.section !== "comedy") // comedy clubs (Laugh Factory, Lyric Hyperion) belong to the Comedy list
    .filter((s) => !listed.has(key(s)) && !listedNights.has(nightVenue(s)));
  return (d.shows || []).concat(extra).sort((a, b) => new Date(a.start) - new Date(b.start));
}

// What kind of night a show is (music, comedy, karaoke, trivia, bingo, wrestling, event, talk) is decided once, by the
// daily job: classify_show in fetchers/common.py. The page only reads `kind`; it never looks at a title to guess.
//   - Comedy belongs only in the comedy sections (owner, December 1, 2026): Comedy, and Before/After Dinner's
//     Comedy filter.
//   - Karaoke and trivia nights are pop-in activities, not concerts (owner, same day): Before/After Dinner
//     (Misc.) but not Live music. Bingo wasn't part of that request, so it still shows in Live music.
//   - Misc. in Before/After Dinner: karaoke, trivia, bingo, other events, and venue-calendar rows not confirmed
//     as music (`unconfirmed`, from live_music.py's JamBase cross-check).
//   - An event (a mixed night such as a museum's late night; issue #17) is not a concert either: Before/After
//     Dinner (Misc.) at a pop-in venue, but not Live music. A tracked act's event still shows in My Picks.
//   - A talk (a lecture, artist talk, reading, panel or conversation; issue #56) is not a concert either: it
//     shows in Before/After Dinner under Talks, at any venue, and never in Live music.
const KIND_LABELS = { comedy: "Comedy", wrestling: "Wrestling", trivia: "Trivia", karaoke: "Karaoke", talk: "Talk" };
const NOT_CONCERTS = new Set(["comedy", "karaoke", "trivia", "talk", "event"]);
const MISC_KINDS = new Set(["karaoke", "trivia", "bingo", "event"]);
function isComedy(s) {
  return s.kind === "comedy";
}

// Watched artists' art shows in My Picks (owner, December 13, 2026): an event in config/galleries.json that
// names one of the owner's watched artists carries their names in 'picks' (art.py). An opening, talk or event
// is a row on its date; an exhibition that has opened and hasn't closed is a row at the top, "On view" until its
// last day. Its neighborhood is the gallery's, so the buttons narrow these rows like any other art.
function artPicks(artFile) {
  const ART = { opening: "Art opening", talk: "Art talk", event: "Art event", exhibition: "Art show opens" };
  const today = laDate(new Date());
  const rows = [];
  for (const e of (artFile && artFile.data && artFile.data.events) || []) {
    if (!e.picks || !e.picks.length) continue;
    const title = (e.title || "").toLowerCase();
    const row = {
      title: e.title,
      venue: [e.gallery, e.neighborhood].filter(Boolean).join(" · "),
      link: e.link,
      kind: "art",
      hood: e.hood,
      // The artist's name, unless the title already says it (a group show's title usually doesn't).
      performers: e.picks.filter((n) => !title.includes(n.toLowerCase())),
      tracked: e.picks,
    };
    if (e.date >= today) {
      rows.push({ ...row, start: zonedIso(e.date, e.time || "18:00"), noTime: !e.time,
        artLabel: [ART[e.kind] || "Art", e.ends ? `on view until ${dayLabel(e.ends)}` : null].filter(Boolean).join(" · ") });
    } else if (e.ends && e.ends >= today) {
      rows.push({ ...row, start: new Date().toISOString(), whenText: "On view", whenSub: e.ends === today ? "last day today" : `until ${dayLabel(e.ends)}`,
        artLabel: "Art show" });
    }
  }
  return rows;
}

function renderMusic(file, ebFile, artFile) {
  const mine = document.getElementById("picks-body");
  const whatsOn = document.getElementById("music-body");
  const credit = document.getElementById("music-credit");
  const d = file.data;
  if (!d) {
    for (const box of [mine, whatsOn]) box.replaceChildren(failureNote(file) || el("p", "note", "No live music data yet."));
    return;
  }
  // Two columns (owner's layout, November 29, 2026): your artists' shows on the left, about six months ahead
  // (each shown once, here; headed "My Picks"; it was "Your favorites in town" until December 7, 2026), and Live Music, headed "Who else is playing this week" until December 8, 2026 (all venues, next 7 days) on the right. They stack on
  // a phone.
  // Both lists follow the neighborhood buttons (owner, December 8, 2026): a show counts when its venue is in a
  // pressed neighborhood. A show at a venue that isn't on the owner's venue list has no neighborhood unless it was
  // entered by hand with one, so under the buttons it doesn't show.
  noteVenueHoods(d.venues);
  hoodRedraws.music = () => renderMusic(file, ebFile, artFile);
  const now = Date.now() - 3 * 36e5;
  const starred = (s) => s.tracked && s.tracked.length;
  const listed = allShows(d, ebFile).filter((s) => new Date(s.start).getTime() > now);
  const future = listed.filter((s) => inHoods(showHood(s)));
  const art = artPicks(artFile).filter((s) => inHoods(s.hood));
  // My Picks looks about six months ahead (the owner's choice): a tracked artist's show further out than
  // 'picks_window_days' stays in the data and appears once it comes inside the window. Watched artists' art
  // shows are not held to it.
  const picksDays = d.picks_window_days || 180;
  const picksEnd = Date.now() + picksDays * 864e5;
  const yours = future.filter((s) => starred(s) && new Date(s.start).getTime() <= picksEnd).concat(art).sort((a, b) => new Date(a.start) - new Date(b.start));
  // Concerts only: karaoke, trivia, comedy, talks and events are listed elsewhere (see NOT_CONCERTS above).
  const concerts = listed.filter((s) => !starred(s) && !NOT_CONCERTS.has(s.kind));

  // A failed update says so at the top of each list, above its last good data.
  mine.replaceChildren(...[failureNote(file)].filter(Boolean));
  if (yours.length) {
    appendShort(mine, yours, true, (n) => `${n} more picks`, true);
  } else {
    mine.append(el("p", "note", hoodFilter.size ? `No shows by your picks in ${hoodPhrase()}.` : `No shows in the next ${picksDays % 30 ? `${picksDays} days` : picksDays === 30 ? "month" : `${picksDays / 30} months`}.`));
  }

  // On its own, so choosing a venue or dates leaves My Picks beside it as it is (an open expander stays open).
  const drawWhatsOn = () => {
    dateMenu("music", whatsOn, d, drawWhatsOn);
    const week = concerts.filter((s) => inDates(s.start, now, d.window_days));
    const venue = placeMenu("music", whatsOn, week, { all: "All venues", label: "Show one venue's concerts" }, drawWhatsOn);
    const soon = week.filter((s) => (!venue || placeOf(s) === venue) && inHoods(showHood(s))).map((s) => ({ ...s, venue: noThe(s.venue) }));
    whatsOn.replaceChildren(...[failureNote(file)].filter(Boolean));
    if (soon.length) {
      appendShort(whatsOn, soon, false, (n) => `${n} more ${datePhrase()}`);
    } else {
      const at = venue ? ` at ${noThe(venue)}` : "";
      whatsOn.append(el("p", "note", hoodFilter.size || at || dateChoice !== "week" ? `Nothing listed${at}${hoodFilter.size ? ` in ${hoodPhrase()}` : ""} ${datePhrase()}.` : "Nothing listed for the next week yet."));
    }
  };
  drawWhatsOn();
  // No venue-calendar list: the owner asked to drop it once the search covered the venues (November 29, 2026).

  if (d.jambase) {
    // Required by JamBase's display terms: a visible credit linked to jambase.com, nofollow. It sits under both lists.
    credit.replaceChildren("Concert data by ");
    credit.hidden = false;
    const a = safeLink("https://www.jambase.com", "JamBase");
    a.rel = "noopener nofollow";
    credit.append(a);
    // The call count is no longer shown here (owner, December 8, 2026: less text on the page). It is still in
    // data/jambase.json and the job output, and the health check warns when it nears the stop.
    if (d.jambase.error) {
      // e.g. the trial ended or the monthly stop was reached: say so rather than let the list go quietly stale.
      const since = d.jambase.fetched_at ? `last updated ${fmtStamp.format(new Date(d.jambase.fetched_at))}` : "no data yet";
      credit.append(` · JamBase update failed (${since})`);
    }
  } else {
    credit.hidden = true;
  }
}

// ---------- Before/After Dinner (supports date night) ----------

const laDate = (d) => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(d);
const fmtShortDay = new Intl.DateTimeFormat("en-US", { timeZone: "UTC", weekday: "short", month: "short", day: "numeric" });
const dayLabel = (iso) => fmtShortDay.format(new Date(`${iso}T12:00:00Z`));

// Before/After Dinner (next to Date night): the next seven nights of drop-in options, grouped by day and in
// time order: shows at the venues marked pop_in (from the same merged data as Live music) and art openings,
// talks and events from config/galleries.json.
function artAsShows(artFile) {
  const ART = { opening: "Art opening", talk: "Art talk", event: "Art event", exhibition: "Art show opens" };
  return ((artFile && artFile.data && artFile.data.events) || [])
    // Before or after dinner means the evening: art events starting before 4 PM stay off this list (owner,
    // November 30, 2026). Openings with no listed time stay, since they're almost always evening receptions.
    .filter((e) => !e.time || e.time >= "16:00")
    .map((e) => ({
    title: e.title,
    venue: [e.gallery, e.neighborhood].filter(Boolean).join(" · "),
    // Wall-clock time in Los Angeles; an event with no time sorts at 6 PM and shows no time.
    start: zonedIso(e.date, e.time || "18:00"),
    noTime: !e.time,
    link: e.link,
    kind: "art",
    artKind: e.kind, // a gallery talk counts under Talks as well as Art (tonightBuckets)
    hood: e.hood,
    // The note stays in the data (Muse's checking notes) but not on the row.
    artLabel: [ART[e.kind] || "Art", e.ends ? `on view until ${dayLabel(e.ends)}` : null].filter(Boolean).join(" · "),
    tracked: [],
  }));
}

// "On view now" (owner, December 1, 2026): exhibitions that opened before today and haven't closed, closing
// soonest first, in one expander under the list so they never crowd the evening rows. An exhibition with no
// closing date ('ends') is left out, since nothing says it's still up.
function artOnView(artFile) {
  const today = laDate(new Date());
  const seen = new Set();
  return ((artFile && artFile.data && artFile.data.events) || [])
    .filter((e) => (e.kind === "exhibition" || e.kind === "opening") && e.ends && e.date < today && e.ends >= today)
    .filter((e) => { const k = `${e.gallery}|${e.title}`; return seen.has(k) ? false : seen.add(k); })
    .sort((x, y) => x.ends.localeCompare(y.ends) || x.gallery.localeCompare(y.gallery));
}

function onViewRows(list) {
  const today = laDate(new Date());
  return list.map((e) => {
    const li = el("li");
    const when = el("span", "rel-date", dayLabel(e.ends));
    when.append(el("span", "sub", e.ends === today ? "last day today" : "last day"));
    const main = el("span", "rel-main");
    const t = el("span", "rel-title");
    t.append(safeLink(e.link, e.title));
    main.append(t, el("span", "rel-artist", [e.gallery, e.neighborhood].filter(Boolean).join(" · ")));
    li.append(when, main);
    return li;
  });
}

// "2026-12-04" + "19:00" in Los Angeles → an ISO time with the right offset (PST or PDT).
function zonedIso(dateIso, hhmm) {
  const guess = new Date(`${dateIso}T${hhmm}:00Z`);
  const la = new Date(guess.toLocaleString("en-US", { timeZone: TZ }));
  const utc = new Date(guess.toLocaleString("en-US", { timeZone: "UTC" }));
  return new Date(guess.getTime() + (utc - la)).toISOString();
}

function renderOutTonight(musicFile, ebFile, artFile) {
  const d = musicFile && musicFile.data;
  noteVenueHoods(d && d.venues);
  const spots = ((d && d.venues) || []).filter((v) => v.pop_in).map((v) => v.name);
  const now = Date.now() - 3 * 36e5;
  // The next seven nights in Los Angeles, tonight first (owner, November 29, 2026).
  const days = [];
  for (let i = 0; i < 7; i++) days.push(laDate(new Date(Date.now() + i * 864e5)));
  // Museum nights follow the same evening-only rule as art (4 PM or later); a museum's daytime concerts stay
  // in Live music only.
  const laHour = (iso) => Number(new Intl.DateTimeFormat("en-US", { timeZone: TZ, hour: "numeric", hourCycle: "h23" }).format(new Date(iso)));
  // A talk is listed wherever it is, pop-in venue or not (issue #56), and only from 4 PM, as art is.
  const shows = (d ? allShows(d, ebFile).filter((s) => (s.kind === "talk" ? laHour(s.start) >= 16 : spots.includes(s.venue) && !(s.tag && laHour(s.start) < 16))) : [])
    .map((s) => ({ ...s, hood: showHood(s) }));
  const items = shows.concat(artAsShows(artFile))
    .filter((s) => new Date(s.start).getTime() > now && days.includes(laDate(new Date(s.start))))
    .sort((x, y) => new Date(x.start) - new Date(y.start));
  tonightState = { items, days, onView: artOnView(artFile), filters: tonightLoadFilters() };
  hoodRedraws.tonight = () => { drawTonightFilters(); fitTonight(); };
  hoodRedraws.tonight();
}

// The list is only as long as the card columns beside it, Restaurants and Drinks, whichever is taller (owner,
// November 29, 2026, for the Date night cards; Drinks joined the row on December 7, 2026); the rest of
// the week sits behind an expander. It refits when the Date night cards load or change size.
let tonightState = null;
const TONIGHT_MIN = 3;

// Filters (owner, December 1, 2026): Art, Comedy, Music and Misc. buttons above the list, and Talks (owner,
// December 23, 2026; issue #56). None pressed shows everything; pressing one or more shows only those kinds.
// Misc. is MISC_KINDS plus unconfirmed rows (see the note above isComedy); everything else that isn't art,
// comedy or a talk is music. A gallery talk is under both Art and Talks (the owner's choice), so a row can
// sit under two buttons and count in both. The choice is remembered in this browser.
const TONIGHT_FILTERS = [["art", "Art"], ["comedy", "Comedy"], ["music", "Music"], ["talks", "Talks"], ["misc", "Misc."]];
const TONIGHT_KEY = "tonight-filters";
function tonightBuckets(s) {
  if (s.kind === "art") return s.artKind === "talk" ? ["art", "talks"] : ["art"];
  if (s.kind === "talk") return ["talks"];
  if (s.kind === "comedy") return ["comedy"];
  if (MISC_KINDS.has(s.kind) || s.unconfirmed) return ["misc"];
  return ["music"];
}
function tonightLoadFilters() {
  try {
    const v = JSON.parse(localStorage.getItem(TONIGHT_KEY) || "[]");
    return new Set((Array.isArray(v) ? v : []).filter((k) => TONIGHT_FILTERS.some(([key]) => key === k)));
  } catch (e) { return new Set(); }
}
function tonightSaveFilters(set) {
  try { localStorage.setItem(TONIGHT_KEY, JSON.stringify([...set])); } catch (e) { /* storage unavailable */ }
}
// The week's rows in the chosen neighborhoods (all of them when none is pressed), before the kind filters.
function tonightInHoods() {
  return hoodFilter.size ? tonightState.items.filter((s) => inHoods(s.hood)) : tonightState.items;
}
function tonightItems() {
  const { filters } = tonightState;
  const items = tonightInHoods();
  return filters.size ? items.filter((s) => tonightBuckets(s).some((b) => filters.has(b))) : items;
}
// The buttons sit in their own bar above the list, so a redraw of the list never moves focus off them.
function drawTonightFilters() {
  const root = document.getElementById("tonight-body");
  let bar = document.getElementById("tonight-filters");
  if (!bar) {
    bar = el("div", "tonight-filters");
    bar.id = "tonight-filters";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Show only");
    root.before(bar);
  }
  const { filters } = tonightState;
  const items = tonightInHoods(); // the counts follow the neighborhood filter
  const counts = {};
  for (const s of items) for (const b of tonightBuckets(s)) counts[b] = (counts[b] || 0) + 1;
  // Art also counts the exhibitions on view that pressing it lists (owner, December 29, 2026).
  counts.art = (counts.art || 0) + tonightState.onView.filter((e) => inHoods(e.hood)).length;
  const buttons = TONIGHT_FILTERS.map(([key, label]) => {
    const b = el("button", "tonight-filter");
    b.type = "button";
    b.dataset.filter = key;
    b.setAttribute("aria-pressed", filters.has(key) ? "true" : "false");
    b.append(label, el("span", "count", String(counts[key] || 0)));
    b.addEventListener("click", () => {
      if (filters.has(key)) filters.delete(key); else filters.add(key);
      tonightSaveFilters(filters);
      for (const x of bar.querySelectorAll("button")) x.setAttribute("aria-pressed", filters.has(x.dataset.filter) ? "true" : "false");
      fitTonight();
    });
    return b;
  });
  bar.replaceChildren(...buttons);
}

function tonightGroups(list, days) {
  const nodes = [];
  days.forEach((day, i) => {
    const onDay = list.filter((s) => laDate(new Date(s.start)) === day);
    if (!onDay.length) return;
    nodes.push(el("h4", "sub-h", i === 0 ? "Tonight" : i === 1 ? "Tomorrow" : dayLabel(day)));
    const ul = el("ul", "rel-list");
    ul.append(...showRows(onDay, false, true, true)); // no star line here either (owner, November 29, 2026)
    nodes.push(ul);
  });
  return nodes;
}

// Exhibitions on view appear only while the Art button is pressed (owner, December 1, 2026).
function tonightOnView() {
  return tonightState.filters.has("art") ? tonightState.onView.filter((e) => inHoods(e.hood)) : [];
}
// With Art pressed and nothing to list this week (no openings, and nothing under any other pressed button), the
// exhibitions on view are the list, in place of a "nothing listed" line over a closed expander (owner,
// December 24, 2026). As soon as there is a row to list, they go back behind their "On view now" expander.
function tonightExhibitsOnly() {
  return !tonightItems().length && tonightOnView().length > 0;
}
// How many rows the list has to fit beside the restaurant cards.
function tonightTotal() {
  return tonightExhibitsOnly() ? tonightOnView().length : tonightItems().length;
}

function drawTonight(shownCount) {
  const root = document.getElementById("tonight-body");
  const { days, filters } = tonightState;
  const items = tonightItems();
  const onView = tonightOnView();
  if (tonightExhibitsOnly()) {
    const moreWasOpen = !!(root.querySelector("details.tonight-more") || {}).open;
    const first = el("ul", "rel-list");
    first.append(...onViewRows(onView.slice(0, shownCount)));
    const parts = [el("h4", "sub-h", "On view now"), first];
    const rest = onView.slice(shownCount);
    if (rest.length) {
      const more = el("details", "schedule tonight-more");
      more.open = moreWasOpen;
      more.append(el("summary", null, `${rest.length} more on view`));
      const ul = el("ul", "rel-list");
      ul.append(...onViewRows(rest));
      more.append(ul);
      parts.push(more);
    }
    root.replaceChildren(...parts);
    return;
  }
  // Keep an expander open across a redraw (the list refits whenever the cards beside it change size).
  const wasOpen = (cls) => { const d = root.querySelector(`details.${cls}`); return !!(d && d.open); };
  const moreOpen = wasOpen("tonight-more"), viewOpen = wasOpen("on-view");
  const shown = items.slice(0, shownCount);
  const rest = items.slice(shownCount);
  const NOUN = { art: "art", comedy: "comedy", music: "music", talks: "talks", misc: "karaoke, trivia or bingo" };
  const names = TONIGHT_FILTERS.filter(([key]) => filters.has(key)).map(([key]) => NOUN[key]);
  const where = hoodFilter.size ? ` in ${hoodPhrase()}` : "";
  // Art alone reads "No openings…" (owner, December 24, 2026): it shows only when no exhibition is on view either.
  const artOnly = filters.size === 1 && filters.has("art");
  const none = artOnly ? `No openings${where} this week.`
    : filters.size ? `No ${names.join(" or ")} listed${where} this week.` : `Nothing listed${where} this week.`;
  const parts = items.length ? tonightGroups(shown, days) : [el("p", "note", none)];
  if (rest.length) {
    const more = el("details", "schedule tonight-more");
    more.open = moreOpen;
    more.append(el("summary", null, `${rest.length} more this week`));
    more.append(...tonightGroups(rest, days));
    parts.push(more);
  }
  if (onView.length) {
    const view = el("details", "schedule on-view");
    view.open = viewOpen;
    view.append(el("summary", null, `On view now: ${onView.length} exhibition${onView.length === 1 ? "" : "s"}`));
    const ul = el("ul", "rel-list");
    ul.append(...onViewRows(onView));
    view.append(ul);
    parts.push(view);
  }
  root.replaceChildren(...parts);
}

function fitTonight() {
  if (!tonightState) return;
  const root = document.getElementById("tonight-body");
  const dn = document.getElementById("datenight-body");
  const total = tonightTotal();
  const bar = document.getElementById("tonight-filters");
  // The row's two columns are stretched to one height so their buttons line up (style.css); "fitting" turns that
  // off while measuring, so the cards and the list are each their own height.
  const row = root.closest(".split");
  if (row) row.classList.add("fitting");
  // Drawing every row first leaves no "more this week" expander, so remember here whether it was open.
  const before = root.querySelector("details.tonight-more");
  const moreOpen = !!(before && before.open);
  try {
    drawTonight(total);
    const hasView = !!root.querySelector("details.on-view");
    // The filter buttons sit above the list, so they come out of the height the restaurant cards allow.
    const height = (node) => (node ? node.getBoundingClientRect().height : 0);
    const limit = dn && dn.querySelector(".dn-cards") ? height(dn) - (bar ? height(bar) + 8 : 0) : 0;
    if (!limit || root.getBoundingClientRect().height <= limit) return; // the cards haven't loaded yet, or all fits
    const top = root.getBoundingClientRect().top;
    const room = limit - 48 - (hasView ? 54 : 0); // leave space for the "more this week" and "On view now" buttons
    const rows = [...root.querySelectorAll(":scope > ul > li")];
    const fits = rows.filter((li) => li.getBoundingClientRect().bottom - top <= room).length;
    drawTonight(Math.max(TONIGHT_MIN, Math.min(fits, total)));
  } finally {
    const more = root.querySelector("details.tonight-more");
    if (more && moreOpen) more.open = true;
    if (row) row.classList.remove("fitting");
  }
}

if (window.ResizeObserver) {
  let queued = false;
  const refit = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; fitTonight(); });
  };
  const watch = () => {
    const dn = document.getElementById("datenight-body");
    if (!dn) return;
    new ResizeObserver(refit).observe(dn);
    // The cards arriving or changing must refit the list too. A change of size alone misses it when this list drew
    // first: the row's columns share one height (style.css), so the cards' box is already as tall as the full list
    // and doesn't change size when the cards land in it (owner, December 24, 2026: the list stayed fully open).
    if (window.MutationObserver) new MutationObserver(refit).observe(dn, { childList: true });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watch);
  else watch();
}

// ---------- The buttons under the lists, even across a row ----------
// On a wide screen style.css lines up the two columns' buttons ("N more…", Refresh) while every expander in the row
// is closed (owner, December 24, 2026). Opening one lets both columns go back to their own heights, which would move
// the button out from under the pointer, so just before one opens the space above each button is pinned as it
// stands. It is let go once the row's expanders are all closed again, or when the window changes size.
const pinned = new Set();
const unpin = (row) => {
  for (const node of pinned) {
    if (row && node.isConnected && node.closest(".split") !== row) continue;
    node.style.minHeight = "";
    pinned.delete(node);
  }
};
document.addEventListener("click", (e) => {
  const summary = e.target.closest ? e.target.closest("details.schedule > summary") : null;
  const row = summary && summary.closest(".split");
  if (!row || summary.parentElement.open || row.querySelector("details.schedule[open]")) return;
  if (!window.matchMedia("(min-width: 700px)").matches) return; // one column: nothing is lined up
  for (const button of row.querySelectorAll(".dn-foot, details.schedule:not(.on-view)")) {
    const above = button.previousElementSibling;
    if (!above) continue;
    above.style.minHeight = `${above.getBoundingClientRect().height}px`;
    pinned.add(above);
  }
}, true);
document.addEventListener("toggle", (e) => { // toggle doesn't bubble, so it is caught on the way down
  const row = e.target.closest ? e.target.closest(".split") : null;
  if (row && e.target.matches("details.schedule") && !row.querySelector("details.schedule[open]")) unpin(row);
}, true);
window.addEventListener("resize", () => unpin(null));

// ---------- Comedy ----------

// One list of comedy for the next week (owner, November 29, 2026; first two weeks, then one): shows read from the clubs' own
// calendars (data/comedy_shows.json: The Comedy Store, The Ice House, Improv, The Upstairs, Dynasty Typewriter, The Elysian) and comedy
// from Eventbrite (Laugh Factory, Lyric Hyperion, Nico's, Peacock at Club Tee Gee), plus comedy nights at music
// venues from data/live_music.json (since December 1, 2026). A club with no readable calendar would stay as a
// link under the list.
function renderComedy(venuesFile, showsFile, ebFile, musicFile) {
  const root = document.getElementById("comedy-body");
  const venues = (venuesFile && venuesFile.data && venuesFile.data.venues) || [];
  noteVenueHoods(venues);
  noteVenueHoods(musicFile && musicFile.data && musicFile.data.venues);
  hoodRedraws.comedy = () => renderComedy(venuesFile, showsFile, ebFile, musicFile);
  const read = (showsFile && showsFile.data) || {};
  const now = Date.now() - 2 * 36e5;
  dateMenu("comedy", root, read, hoodRedraws.comedy);
  const fromEb = ((ebFile && ebFile.data && ebFile.data.shows) || []).filter((s) => s.kind === "comedy");
  // Comedy nights the music jobs found at music venues (the Roadhouse's calendar, hand-entered shows, JamBase), which
  // Live music no longer lists (owner, December 1, 2026). Skipped when the same show is already here.
  const key = (s) => `${s.start.slice(0, 10)}|${s.venue}|${s.title.toLowerCase().replace(/[^a-z0-9]/g, "")}`;
  const have = new Set((read.shows || []).concat(fromEb).map(key));
  const fromMusic = ((musicFile && musicFile.data && musicFile.data.shows) || []).filter((s) => isComedy(s) && !have.has(key(s)));
  const week = (read.shows || []).concat(fromEb, fromMusic)
    .filter((s) => inDates(s.start, now, read.window_days || 14));
  const club = placeMenu("comedy", root, week, { all: "All venues", label: "Show one venue's comedy" }, hoodRedraws.comedy);
  const all = week
    .filter((s) => !club || placeOf(s) === club)
    .filter((s) => inHoods(showHood(s)))
    .sort((x, y) => new Date(x.start) - new Date(y.start))
    // The section is all comedy, so no "Comedy" label; the room goes after the club's name.
    .map((s) => ({ ...s, kind: null, venue: [noThe(s.venue), s.room].filter(Boolean).join(" · ") }));

  const parts = [];
  if (all.length) {
    const box = el("div");
    appendShort(box, all, false, (n) => `${n} more ${datePhrase()}`, true);
    parts.push(box);
  } else {
    const at = club ? ` at ${noThe(club)}` : "";
    parts.push(el("p", "note", hoodFilter.size || at || dateChoice !== "week" ? `No comedy${at}${hoodFilter.size ? ` in ${hoodPhrase()}` : ""} ${datePhrase()}.` : "No comedy listed for the next week yet."));
  }

  // Clubs whose calendar couldn't be read this time: say so, so a stale list is visible.
  for (const [name, c] of Object.entries(read.clubs || {})) {
    if (!c.ok) {
      const since = c.last_ok ? `last read ${fmtStamp.format(new Date(c.last_ok))}` : "not read yet";
      parts.push(el("p", "note", `Couldn't read ${noThe(name)}'s calendar (${since}).`));
    }
  }

  // No "Calendars:" line of links to the clubs with no list here (owner, December 8, 2026: less text on the
  // page). Largo, Sid The Cat Auditorium and Don't Tell Comedy were on it; their comedy nights still show when
  // entered by hand.
  root.replaceChildren(...parts);
}

// ---------- Movies (repertory film) ----------

// The next week at seven cinemas (data/repertory.json, read daily from each cinema's schedule): film prints
// and guests (Q&A, introductions) marked, three shown and the rest behind an expander. The data also names the owner's
// directors, but the page doesn't show them (owner, November 30, 2026).
// Its theater drop-down is placeMenu; the Cinematheque's three theaters are listed apart.
function renderRepertory(file) {
  const root = document.getElementById("repertory-body");
  const d = (file && file.data) || {};
  hoodRedraws.repertory = () => renderRepertory(file);
  const now = Date.now() - 36e5;
  dateMenu("repertory", root, d, hoodRedraws.repertory);
  const week = (d.screenings || []).filter((s) => inDates(s.start, now, d.window_days));
  const theater = placeMenu("repertory", root, week, { all: "All theaters", label: "Show one theater's screenings" }, hoodRedraws.repertory);
  const list = week
    .filter((s) => !theater || placeOf(s) === theater)
    .filter((s) => inHoods(s.hood !== undefined ? s.hood : ((d.cinemas || {})[s.cinema] || {}).hood))
    .map((s) => ({
      ...s,
      status: s.sold_out ? "Sold out" : null,
      extra: [s.print, s.note || (s.guest ? "Guest in person" : null)],
    }));
  const parts = [];
  if (list.length) {
    const box = el("div");
    appendShort(box, list, false, (n) => `${n} more ${datePhrase()}`, true); // no star or director names (owner, November 30, 2026)
    parts.push(box);
  } else {
    const at = theater ? ` at ${theater}` : "";
    parts.push(el("p", "note", hoodFilter.size || at || dateChoice !== "week" ? `No screenings${at}${hoodFilter.size ? ` in ${hoodPhrase()}` : ""} ${datePhrase()}.` : "No screenings listed for the next week yet."));
  }
  const cinemas = Object.entries(d.cinemas || {});
  for (const [name, c] of cinemas) {
    if (!c.ok) {
      const since = c.last_ok ? `last read ${fmtStamp.format(new Date(c.last_ok))}` : "not read yet";
      parts.push(el("p", "note", `Couldn't read ${name}'s schedule (${since}).`));
    }
  }
  // No "Schedules:" line of links to the cinemas' own sites (owner, December 8, 2026: less text on the page).
  root.replaceChildren(...parts);
}

// ---------- Date night ----------

function dnCard(p) {
  const li = el("li", "dn-card");
  const name = el("span", "dn-name");
  name.append(safeLink(p.website || p.map, p.name));
  if (p.tag === "new") name.append(el("span", "dn-new", "New"));
  const metaLine = el("span", "dn-meta");
  metaLine.append(el("span", "hood", p.area ? `${p.area}, ${p.neighborhood}` : p.neighborhood));
  metaLine.append(` · ${[p.cuisine, p.price].filter(Boolean).join(" · ")}`);
  li.append(name, metaLine);
  if (p.note) li.append(el("p", "dn-note", p.note));
  const links = el("span", "dn-links");
  // How to book: a Reserve link where there is one, a phone number for call-only places,
  // or "Walk-ins only"; the website too when it isn't the booking page.
  if (p.booking) links.append(safeLink(p.booking, "Reserve"));
  else if (p.phone) {
    const tel = el("a", null, `Call ${p.phone}`);
    tel.href = "tel:" + p.phone.replace(/[^\d+]/g, "");
    links.append(tel);
  } else if (p.reservations === "walk-in") links.append(el("span", "dn-walkin", "Walk-ins only"));
  links.append(safeLink(p.map, "Map"));
  if (p.website && p.website !== p.booking) links.append(safeLink(p.website, "Website"));
  li.append(links);
  return li;
}

// "Refresh" button (owner, November 30, 2026; first labeled "Show 3 others"): cycles through other places on the candidate list, in this browser
// only. The week's picks stay as chosen; the other options come from data/date_night_pool.json, loaded on the first
// press. What's on screen is remembered for the week in this browser (if storage works), so a reload keeps it.
const DN_KEY = "restaurants-others";
let dnPool = null;
function dnLoadState(week) {
  try {
    const s = JSON.parse(localStorage.getItem(DN_KEY) || "null");
    return s && s.week === week ? s : null;
  } catch (e) { return null; }
}
function dnSaveState(state) {
  try { if (state) localStorage.setItem(DN_KEY, JSON.stringify(state)); else localStorage.removeItem(DN_KEY); } catch (e) { /* storage unavailable */ }
}
function dnPoolFor(week) {
  if (!dnPool) dnPool = loadData("date_night_pool").then((f) => (f && f.candidates) || []);
  return dnPool;
}
// Three places not yet seen this week: three neighborhoods and a new and a proven place where the list allows,
// as the weekly pick does.
function dnChoose(list) {
  const shuffled = list.slice().sort(() => Math.random() - 0.5);
  const tries = [];
  for (let i = 0; i < 300 && shuffled.length >= 3; i++) {
    const pick = shuffled.slice().sort(() => Math.random() - 0.5).slice(0, 3);
    const hoods = new Set(pick.map((p) => p.neighborhood)).size;
    const tags = new Set(pick.map((p) => p.tag)).size;
    if (hoods === 3 && tags === 2) return pick;
    tries.push([hoods * 2 + tags, pick]);
  }
  tries.sort((a, b) => b[0] - a[0]);
  return tries.length ? tries[0][1] : shuffled.slice(0, 3);
}

function renderDateNight(file) {
  const root = document.getElementById("datenight-body");
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No picks yet."));
    return;
  }
  const weekNames = (d.picks || []).map((p) => p.name);
  let state = dnLoadState(d.week); // { week, shown: [names on screen], seen: [names shown this week] }

  const draw = (cards) => {
    const ul = el("ul", "dn-cards");
    for (const p of cards) ul.append(dnCard(p));
    const foot = el("p", "dn-foot");
    const controls = el("span", "dn-controls");
    const more = el("button", "dn-refresh", "Refresh");
    more.type = "button";
    more.addEventListener("click", async () => {
      more.disabled = true;
      try {
        const pool = await dnPoolFor(d.week);
        if (hoodFilter.size) return; // a neighborhood was pressed while the list loaded
        const seen = new Set([...weekNames, ...((state && state.seen) || [])]);
        let left = pool.filter((p) => !seen.has(p.name));
        if (left.length < 3) { // everyone's been shown: start over, still skipping the week's picks and what's on screen
          const onScreen = new Set(cards.map((p) => p.name));
          left = pool.filter((p) => !weekNames.includes(p.name) && !onScreen.has(p.name));
          state = { week: d.week, shown: [], seen: [] };
        }
        const pick = dnChoose(left);
        state = { week: d.week, shown: pick.map((p) => p.name), seen: [...((state && state.seen) || []), ...pick.map((p) => p.name)] };
        dnSaveState(state);
        draw(pick);
      } catch (e) {
        dnPool = null; // try the file again on the next press
        more.disabled = false;
        more.textContent = "Couldn't load other places";
      }
    });
    controls.append(more);
    if (cards !== d.picks) {
      const back = el("button", "dn-back", "Back to this week's picks");
      back.type = "button";
      back.addEventListener("click", () => { state = null; dnSaveState(null); draw(d.picks || []); });
      controls.append(back);
    }
    // No line explaining the picks or the Refresh (owner, December 8, 2026: less text on the page).
    if (d.suggestions && d.suggestions.length) {
      const s = el("span", "dn-leads"); // above the button, which stays level with the one beside it
      s.append("On the Eastside, not on your list yet: ");
      d.suggestions.forEach((x, i) => {
        if (i) s.append("; ");
        s.append(safeLink(x.link, x.title), ` (${x.eastside.join(", ")})`);
      });
      foot.append(s);
    }
    foot.append(controls);
    const fail = failureNote(file);
    root.replaceChildren(...[fail, ul, foot].filter(Boolean));
  };

  // With no neighborhood pressed: the week's picks, or the other places shown earlier this week in this browser.
  const usual = () => {
    draw(d.picks || []);
    if (state && state.shown && state.shown.length) {
      dnPoolFor(d.week).then((pool) => {
        const cards = state.shown.map((n) => pool.find((p) => p.name === n)).filter(Boolean);
        if (cards.length && !hoodFilter.size) draw(cards);
      }).catch(() => {});
    }
  };

  // Neighborhood filter (issue #27): with one or more neighborhoods pressed, three places drawn at random from
  // every active candidate there, and Refresh draws three more. A new choice starts fresh; clearing it brings
  // back the week's picks. Nothing here is stored, and the weekly pick and its history are untouched.
  let hoodSel = "", hoodSeen = [], hoodShown = [];
  const drawHoods = (cards, list, repeats) => {
    const ul = el("ul", "dn-cards");
    for (const p of cards) ul.append(dnCard(p));
    const foot = el("p", "dn-foot");
    const where = hoodPhrase();
    if (list.length > cards.length) {
      const controls = el("span", "dn-controls");
      const more = el("button", "dn-refresh", "Refresh");
      more.type = "button";
      more.addEventListener("click", () => { more.disabled = true; pickHoods(); });
      controls.append(more);
      foot.append(controls);
    }
    // Only two things are said under the cards: that there is nothing, and that Refresh has come round again.
    let line = null;
    if (!list.length) line = `No places on your list in ${where}.`;
    else if (list.length > cards.length && repeats) line = `That's all ${list.length} in ${where}. Refresh starts again.`;
    if (line) foot.append(el("span", null, line));
    root.replaceChildren(...[failureNote(file), ul, foot].filter(Boolean));
  };
  const pickHoods = async () => {
    const sel = [...hoodFilter].sort().join("|");
    let pool;
    try { pool = await dnPoolFor(d.week); } catch (e) {
      dnPool = null; // try the file again on the next press
      root.replaceChildren(el("p", "err", "Couldn't load the full list of places."));
      return;
    }
    if (sel !== [...hoodFilter].sort().join("|")) return; // the choice changed while the list loaded; that press draws
    if (sel !== hoodSel) { hoodSel = sel; hoodSeen = []; hoodShown = []; }
    const list = pool.filter((p) => hoodFilter.has(p.neighborhood));
    const shuffle = (a) => a.slice().sort(() => Math.random() - 0.5);
    const want = Math.min(3, list.length);
    const left = list.filter((p) => !hoodSeen.includes(p.name));
    let pick, repeats = false;
    if (left.length > want) { // not what's on screen, where possible (the first draw of a new round)
      const fresh = left.filter((p) => !hoodShown.includes(p.name));
      pick = shuffle(fresh.length >= want ? fresh : left).slice(0, want);
    }
    else { // the last of them: fill up from the rest (not what's on screen, where possible) and start the round again
      const rest = list.filter((p) => !left.includes(p));
      const fresh = rest.filter((p) => !hoodShown.includes(p.name));
      pick = [...left, ...shuffle(fresh.length >= want - left.length ? fresh : rest).slice(0, want - left.length)];
      repeats = list.length > want;
    }
    hoodSeen = repeats ? [] : [...hoodSeen, ...pick.map((p) => p.name)];
    hoodShown = pick.map((p) => p.name);
    drawHoods(pick, list, repeats);
  };

  drawHoodFilters(d.neighborhoods);
  hoodRedraws.datenight = () => { if (hoodFilter.size) pickHoods(); else { hoodSel = ""; usual(); } };
  hoodRedraws.datenight();
}

// ---------- Drinks and Quick Bites ----------

// Two sections built the same way (renderPicks): three picks a week from one of the owner's lists, as cards, with
// Refresh and a way to narrow the list. Drinks (owner, December 7, 2026; issue #28) has four type buttons; Quick
// Bites (owner, December 8, 2026) has a search box for kinds of food. With nothing narrowing it a section shows the
// week's picks; otherwise three matching places drawn from the whole list (data/drinks_pool.json,
// data/quick_bites_pool.json, read on first use), and Refresh swaps in three others. Drinks' type choice and what
// each section has on screen this week are remembered in this browser; a search is not. Both follow the
// neighborhood buttons (issue #27): with any pressed, the three places come from those neighborhoods.
// In the buttons' order on the page: alphabetical (owner, December 9, 2026).
const DRINK_TYPES = [["bars", "Bars", "Bar"], ["beer", "Beer", "Beer"], ["cocktails", "Cocktails", "Cocktails"], ["wine", "Wine", "Wine bar"]];
const DRINKS_FILTER_KEY = "drinks-filters";
const QB_KINDS = [["tacos", "Tacos"], ["burgers", "Burgers"], ["pizza", "Pizza"], ["sandwiches", "Sandwiches"], ["noodles", "Noodles"]];
const picksPools = {};
function picksPool(file, key) {
  if (!picksPools[file]) picksPools[file] = loadData(file).then((f) => (f && f[key]) || []);
  return picksPools[file];
}
function picksLoad(key, fallback) {
  try { const v = JSON.parse(localStorage.getItem(key) || "null"); return v === null ? fallback : v; } catch (e) { return fallback; }
}
function picksSave(key, value) {
  try { if (value) localStorage.setItem(key, JSON.stringify(value)); else localStorage.removeItem(key); } catch (e) { /* storage unavailable */ }
}
// Up to three places from the list: three neighborhoods, and three types too when nothing narrows them.
function picksChoose(list, mixTypes) {
  if (list.length <= 3) return list.slice();
  let best = null;
  for (let i = 0; i < 300; i++) {
    const pick = list.slice().sort(() => Math.random() - 0.5).slice(0, 3);
    const hoods = new Set(pick.map((b) => b.neighborhood)).size;
    const types = mixTypes ? new Set(pick.map((b) => b.types[0])).size : 3;
    if (hoods === 3 && types === 3) return pick;
    if (!best || hoods * 2 + types > best[0]) best = [hoods * 2 + types, pick];
  }
  return best[1];
}
function picksCard(b, kinds) {
  const li = el("li", "dn-card");
  const name = el("span", "dn-name");
  name.append(safeLink(b.website || b.map, b.name));
  const metaLine = el("span", "dn-meta");
  metaLine.append(el("span", "hood", b.area ? `${b.area}, ${b.neighborhood}` : b.neighborhood));
  const facts = [...kinds, b.price].filter(Boolean);
  if (facts.length) metaLine.append(` · ${facts.join(" · ")}`);
  li.append(name, metaLine);
  if (b.note) li.append(el("p", "dn-note", b.note));
  const links = el("span", "dn-links");
  if (b.booking) links.append(safeLink(b.booking, "Reserve"));
  links.append(safeLink(b.map, "Map"));
  if (b.website && b.website !== b.booking) links.append(safeLink(b.website, "Website"));
  li.append(links);
  return li;
}
const typeLabels = (b, types, at) => (b.types || []).map((t) => (types.find(([key]) => key === t) || [])[at]).filter(Boolean);

// Each section's own way to narrow its list. Both build their control above the cards (so a redraw never moves
// focus off it), call `changed` when it's used, and return: sel (what's chosen, as text), on (is anything chosen),
// matches (does a place fit) and what (the words for it in the line under the cards).
function drinksFilter(d, root, changed) {
  const saved = picksLoad(DRINKS_FILTER_KEY, []);
  const filters = new Set((Array.isArray(saved) ? saved : []).filter((k) => DRINK_TYPES.some(([key]) => key === k)));
  let bar = document.getElementById("drinks-filters");
  if (!bar) {
    bar = el("div", "drinks-filters");
    bar.id = "drinks-filters";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Show only");
    root.before(bar);
  }
  bar.replaceChildren(...DRINK_TYPES.map(([key, label]) => {
    const b = el("button", "drinks-filter");
    b.type = "button";
    b.dataset.filter = key;
    b.setAttribute("aria-pressed", filters.has(key) ? "true" : "false");
    b.append(label); // no count of the list beside it (owner, December 8, 2026: less text on the page)
    b.addEventListener("click", () => {
      if (filters.has(key)) filters.delete(key); else filters.add(key);
      picksSave(DRINKS_FILTER_KEY, [...filters]);
      b.setAttribute("aria-pressed", filters.has(key) ? "true" : "false");
      changed();
    });
    return b;
  }));
  return {
    sel: () => [...filters].sort().join(","),
    on: () => filters.size > 0,
    matches: (b) => !filters.size || (b.types || []).some((t) => filters.has(t)),
    what: () => " of that kind",
  };
}

// Quick Bites' search: every word typed must appear in a place's kinds of food, its card label, name, note or
// neighborhood. Plurals are evened out ("burger" finds Burgers; "sandwiches" finds a sandwich shop), and the five
// kinds the owner named are offered as suggestions.
const plain = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
function quickBitesFilter(d, root, changed) {
  let query = "";
  let bar = document.getElementById("quickbites-filters");
  if (!bar) {
    bar = el("div", "qb-search");
    bar.id = "quickbites-filters";
    root.before(bar);
  }
  const input = document.createElement("input");
  input.type = "search";
  input.placeholder = "Search by food: tacos, pizza…";
  input.setAttribute("aria-label", "Search Quick Bites by kind of food");
  input.setAttribute("list", "quickbites-kinds");
  input.autocomplete = "off";
  const kinds = el("datalist");
  kinds.id = "quickbites-kinds";
  kinds.append(...QB_KINDS.map(([, label]) => { const o = el("option"); o.value = label; return o; }));
  let timer = 0;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const next = plain(input.value).replace(/[^a-z0-9]+/g, " ").trim();
      if (next !== query) { query = next; changed(); }
    }, 200);
  });
  bar.replaceChildren(input, kinds);
  const words = () => query.split(" ").map((w) => (w.length > 4 ? w.replace(/(es|s)$/, "") : w));
  const text = new Map();
  const about = (b) => {
    if (!text.has(b.name)) text.set(b.name, plain([b.name, b.cuisine, b.note, b.area, b.neighborhood, ...(b.types || []).filter((t) => t !== "other")].join(" ")));
    return text.get(b.name);
  };
  return {
    sel: () => query,
    on: () => !!query,
    matches: (b) => !query || words().every((w) => about(b).includes(w)),
    what: () => ` matching “${input.value.trim()}”`,
  };
}

const DRINKS = {
  id: "drinks", poolFile: "drinks_pool", poolKey: "bars", storeKey: "drinks-others", one: "bar", many: "bars",
  filter: drinksFilter, kinds: (b) => typeLabels(b, DRINK_TYPES, 2),
};
const QUICK_BITES = {
  id: "quickbites", poolFile: "quick_bites_pool", poolKey: "places", storeKey: "quick-bites-others", one: "place", many: "places",
  filter: quickBitesFilter, kinds: (b) => (b.cuisine ? [b.cuisine] : typeLabels(b, QB_KINDS, 1)),
};

function renderPicks(file, o) {
  const root = document.getElementById(`${o.id}-body`);
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No picks yet."));
    return;
  }
  if (!d.pool_size) { // an empty list: the heading stays and says so
    root.replaceChildren(...[failureNote(file), el("p", "note", `No ${o.many} on the list yet.`)].filter(Boolean));
    return;
  }
  const weekNames = (d.picks || []).map((b) => b.name);
  let state = picksLoad(o.storeKey, null); // { week, sel: what's chosen, shown: [names on screen], seen: [names shown this week] }
  if (!state || state.week !== d.week) state = null;
  let update = () => {};
  const f = o.filter(d, root, () => update(false));
  // What's chosen, the section's own control and the neighborhoods together: a change in either starts a fresh draw.
  const selection = () => [f.sel(), [...hoodFilter].sort().join(",")].filter(Boolean).join(" in ");
  const narrowed = () => f.on() || hoodFilter.size > 0;
  const matches = (b) => f.matches(b) && inHoods(b.neighborhood);
  let onScreen = [];

  // cards: what to show; list: every place matching what's chosen (null while the week's picks are up).
  const draw = (cards, list, problem) => {
    onScreen = cards.map((b) => b.name);
    const ul = el("ul", "dn-cards");
    for (const b of cards) ul.append(picksCard(b, o.kinds(b)));
    const foot = el("p", "dn-foot");
    const controls = el("span", "dn-controls");
    if (!list ? d.pool_size > cards.length : list.length > cards.length) {
      const more = el("button", "dn-refresh", "Refresh");
      more.type = "button";
      more.addEventListener("click", () => { more.disabled = true; update(true); });
      controls.append(more);
    }
    if (list && !narrowed()) {
      const back = el("button", "dn-back", "Back to this week's picks");
      back.type = "button";
      back.addEventListener("click", () => { state = null; picksSave(o.storeKey, null); draw(d.picks || [], null); });
      controls.append(back);
    }
    if (controls.childNodes.length) foot.append(controls);
    // Only what can't be seen from the cards is said under them (owner, December 8, 2026: less text on the page):
    // a problem, or that nothing matches.
    let line = null;
    if (problem) line = problem;
    else if (list && narrowed() && !list.length) {
      const what = `${f.on() ? f.what() : ""}${hoodFilter.size ? ` in ${hoodPhrase()}` : ""}`;
      line = `No ${o.many}${what} on your list yet.`;
    }
    if (line) foot.append(el("span", null, line));
    const fail = failureNote(file);
    root.replaceChildren(...[fail, ul, foot].filter(Boolean));
  };

  // Decide what the current choice shows. `refresh` asks for three places not yet shown this week.
  update = async (refresh) => {
    const sel = selection();
    const mine = state && state.sel === sel ? state : null;
    if (!narrowed() && !refresh && !(mine && mine.shown.length)) { draw(d.picks || [], null); return; }
    let pool;
    try { pool = await picksPool(o.poolFile, o.poolKey); } catch (e) {
      delete picksPools[o.poolFile]; // try the file again on the next press
      draw(d.picks || [], null, "Couldn't load the full list; showing this week's picks.");
      return;
    }
    if (sel !== selection()) return; // the choice changed while the list loaded; that change draws
    const list = pool.filter(matches);
    if (!refresh && mine && mine.shown.length) {
      const cards = mine.shown.map((n) => list.find((b) => b.name === n)).filter(Boolean);
      if (cards.length) { draw(cards, list); return; }
    }
    // With nothing chosen the week's picks never come up under Refresh, as with Restaurants.
    const skip = new Set(narrowed() ? [] : weekNames);
    const avail = list.filter((b) => !skip.has(b.name));
    const want = Math.min(3, avail.length);
    let seen = mine ? mine.seen.slice() : [];
    const left = avail.filter((b) => !seen.includes(b.name));
    let pick;
    if (left.length >= want) pick = picksChoose(left, !f.on());
    else { // everyone's been shown: finish with the leftovers, fill up from the rest (not what's on screen, where possible), start over
      const rest = avail.filter((b) => !left.includes(b));
      const fresh = rest.filter((b) => !onScreen.includes(b.name));
      const from = fresh.length >= want - left.length ? fresh : rest;
      pick = [...left, ...from.slice().sort(() => Math.random() - 0.5).slice(0, want - left.length)];
      seen = [];
    }
    state = { week: d.week, sel, shown: pick.map((b) => b.name), seen: [...seen, ...pick.map((b) => b.name)] };
    picksSave(o.storeKey, state);
    draw(pick, list);
  };

  draw(d.picks || [], null);
  hoodRedraws[o.id] = () => update(false);
  if (narrowed() || (state && state.sel === "" && state.shown.length)) update(false);
}

// ---------- New restaurants ----------

function storyRows(list) {
  return list.map((s) => {
    const li = el("li");
    const d = new Date(s.published);
    li.append(el("span", "rel-date", fmtDay.format(d)));
    const main = el("span", "rel-main");
    const t = el("span", "rel-title");
    t.append(safeLink(s.link, s.title));
    main.append(t);
    const sub = el("span", "rel-type");
    if (s.eastside && s.eastside.length) sub.append(el("span", "hood", s.eastside.join(", ")), " · ");
    sub.append(`${s.kind} · ${s.source}`);
    main.append(sub);
    li.append(main);
    return li;
  });
}

function renderRestaurants(file) {
  const root = document.getElementById("restaurants-body");
  const meta = document.getElementById("restaurants-meta");
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No restaurant news yet."));
    return;
  }
  const stories = d.stories || [];
  const isEast = (s) => s.eastside && s.eastside.length;
  const east = stories.filter(isEast);
  const other = stories.filter((s) => !isEast(s) && s.kind !== "Guide");
  const guides = stories.filter((s) => !isEast(s) && s.kind === "Guide");

  const eastBlock = el("div");
  eastBlock.append(el("h3", null, "Eastside"));
  if (east.length) {
    const ul = el("ul", "rel-list");
    ul.append(...storyRows(east));
    eastBlock.append(ul);
  } else {
    eastBlock.append(el("p", "note", `No Eastside openings in the last ${d.keep_days} days yet.`));
  }
  root.replaceChildren(eastBlock);

  for (const [label, list] of [["Other LA openings", other], ["Guides & roundups", guides]]) {
    if (!list.length) continue;
    const det = el("details", "schedule");
    det.append(el("summary", null, `${label} (${list.length})`));
    const ul = el("ul", "rel-list");
    ul.append(...storyRows(list));
    det.append(ul);
    root.append(det);
  }
  const more = el("p", "more-link");
  more.append(safeLink(d.roundup_url, `All new LA openings on ${d.source_name} →`));
  root.append(more);

  const fail = failureNote(file);
  if (fail) root.prepend(fail);
  if (file.fetched_at) meta.textContent = `Updated ${fmtStamp.format(new Date(file.fetched_at))}`;
}

// ---------- Data health ----------

// One line under the title when the daily health check (fetchers/health.py) finds a source that failed, went
// stale, or suddenly found far fewer items than usual (a redesigned page). Nothing shows when all is well.
function renderHealth(file) {
  const note = document.getElementById("health-note");
  const checks = ((file && file.data && file.data.checks) || []).filter((c) => c.status !== "ok");
  if (!checks.length) return;
  note.textContent = "Data check: " + checks.map((c) => `${c.label}: ${c.detail.replace(/; .*$/, "")}`).join(" · ");
  note.hidden = false;
}

// ---------- Keeping an open page current ----------

// The page is a browser homepage, so it can sit open for hours (issue #1). Weather is refreshed hourly by the
// fetch job. The open page re-reads each file named in HOURLY every few minutes and redraws its section when
// the file has changed. It never calls an outside site. It checks only while the tab is visible, and once when
// the tab is shown again. A tab shown again on a later day reloads, since every list on the page is dated.
// Sports is off the page (issue #53); assets/sports.js adds itself to HOURLY when a page loads it.
const RECHECK_MS = 5 * 60 * 1000;
const HOURLY = { weather: renderWeather };
const LOADED_ON = laDate(new Date());
const drawnStamp = {};
let lastRecheck = Date.now();
const fileStamp = (file) => `${file.fetched_at}|${file.last_attempt_at}`;

function drawHourly(name, file) {
  drawnStamp[name] = fileStamp(file);
  HOURLY[name](file);
}

async function recheckHourly() {
  if (document.hidden) return;
  lastRecheck = Date.now();
  for (const name of Object.keys(HOURLY)) {
    try {
      const file = await loadData(name);
      if (fileStamp(file) !== drawnStamp[name]) drawHourly(name, file);
    } catch (e) {
      // Offline or mid-deploy: keep what's on screen and try again next time.
    }
  }
}

// ---------- Boot ----------

function showLoadError(where, err) {
  console.error(err);
  if (!where) return; // a cached copy of the page from before a layout change may lack the section
  where.replaceChildren(el("p", "err", "Couldn't read this section's data file."));
}

// ---------- Easter egg ----------
// Entering the Konami code opens the owner's video (config/easter-egg.json, checked by fetchers/easter_egg.py)
// in a new window. The link is read from the page's own data file at load, so the window opens straight from the
// last key press (a browser blocks a window opened after waiting on a file). Nothing is requested from YouTube
// until then, and the page shows nothing about it.
const KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
const EGG_HOSTS = new Set(["youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"]);

function eggLink(href) {
  try {
    const u = new URL(href);
    return u.protocol === "https:" && EGG_HOSTS.has(u.hostname) && !u.port && !u.username ? u.href : null;
  } catch { return null; }
}

function watchForEgg(video) {
  const keys = [];
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    // Keys typed into the food search (or any field) and shortcuts never count.
    if (e.ctrlKey || e.metaKey || e.altKey || (t && t.closest && t.closest("input, textarea, select, [contenteditable]"))) { keys.length = 0; return; }
    keys.push(e.key.length === 1 ? e.key.toLowerCase() : e.key);
    if (keys.length > KONAMI.length) keys.shift();
    if (keys.length < KONAMI.length || keys.some((k, i) => k !== KONAMI[i])) return;
    keys.length = 0;
    window.open(video, "_blank", "popup,noopener,noreferrer,width=1024,height=640");
  });
}

loadData("health").then(renderHealth).catch(() => {});
loadData("easter_egg").then((f) => { const v = eggLink(f && f.data && f.data.video); if (v) watchForEgg(v); }).catch(() => {});
loadData("weather").then((f) => drawHourly("weather", f)).catch((e) => {
  const body = document.querySelector("#weather-tile .tile-body");
  showLoadError(body, e);
});
loadData("word_of_day").then(renderWord).catch((e) => showLoadError(document.querySelector("#word-tile .tile-body"), e));

Promise.all([loadData("comedy"), loadData("comedy_shows").catch(() => null), loadData("eventbrite_shows").catch(() => null),
             loadData("live_music").catch(() => null)])
  .then(([venues, shows, eb, music]) => renderComedy(venues, shows, eb, music))
  .catch((e) => showLoadError(document.getElementById("comedy-body"), e));
loadData("repertory").then(renderRepertory).catch((e) => showLoadError(document.getElementById("repertory-body"), e));
loadData("date_night").then(renderDateNight).catch((e) => showLoadError(document.getElementById("datenight-body"), e));
loadData("quick_bites").then((f) => renderPicks(f, QUICK_BITES)).catch((e) => showLoadError(document.getElementById("quickbites-body"), e));
loadData("drinks").then((f) => renderPicks(f, DRINKS)).catch((e) => showLoadError(document.getElementById("drinks-body"), e));
// New restaurants is off the page (owner, November 30, 2026); renderRestaurants is kept for reuse.
// loadData("restaurants").then(renderRestaurants).catch((e) => showLoadError(document.getElementById("restaurants-body"), e));
// Eventbrite shows (small venues) live in their own file, built at deploy time and never committed;
// it may not exist, and both sections work without it. The same data fills Live music and Out tonight.
Promise.all([loadData("live_music"), loadData("eventbrite_shows").catch(() => null), loadData("art").catch(() => null)])
  .then(([music, eb, art]) => {
    try { renderMusic(music, eb, art); } catch (e) { for (const id of ["picks-body", "music-body"]) showLoadError(document.getElementById(id), e); }
    try { renderOutTonight(music, eb, art); } catch (e) { showLoadError(document.getElementById("tonight-body"), e); }
  })
  .catch((e) => {
    for (const id of ["picks-body", "music-body"]) showLoadError(document.getElementById(id), e);
    showLoadError(document.getElementById("tonight-body"), e);
  });

setInterval(recheckHourly, RECHECK_MS);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  if (laDate(new Date()) !== LOADED_ON) location.reload(); // a new day: every list on the page is dated
  else if (Date.now() - lastRecheck >= RECHECK_MS) recheckHourly();
});
