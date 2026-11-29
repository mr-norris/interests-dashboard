// Renders the dashboard from the JSON files in data/. The page never calls an outside service:
// GitHub Actions refreshes data/*.json on a schedule (see .github/workflows).
"use strict";

const TZ = "America/Los_Angeles";
const fmt = (opts) => new Intl.DateTimeFormat("en-US", { timeZone: TZ, ...opts });
const fmtLongDay = fmt({ weekday: "long", month: "long", day: "numeric" });
const fmtDay = fmt({ weekday: "short", month: "short", day: "numeric" });
const fmtDayET = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", weekday: "short", month: "short", day: "numeric" });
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

  const asOf = el("span", "meta", `as of ${fmtTime.format(new Date(c.time))}`);
  if (hoursSince(c.time) > (w.stale_after_hours || 3)) {
    asOf.append(" ", el("span", "chip", ageText(c.time)));
  }
  body.append(asOf);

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

function showRows(list, withYear) {
  return list.map((s) => {
    const li = el("li");
    const d = new Date(s.start);
    // Shows abroad (Despacio) are given in local time there, with its zone; everything else in LA time.
    const zone = s.tz && s.tz !== TZ ? { timeZone: s.tz } : null;
    const day = zone ? new Intl.DateTimeFormat("en-US", { ...zone, weekday: "short", month: "short", day: "numeric" }) : fmtDay;
    const time = zone ? new Intl.DateTimeFormat("en-US", { ...zone, hour: "numeric", minute: "2-digit", timeZoneName: "short" }) : fmtTime;
    const when = el("span", "rel-date", day.format(d) + (withYear && fmtYear.format(d) !== fmtYear.format(new Date()) ? `, ${fmtYear.format(d)}` : ""));
    when.append(el("span", "sub", zone ? time.format(d) + " local" : time.format(d).replace(/ (PST|PDT)$/, "")));
    const main = el("span", "rel-main");
    const t = el("span", "rel-title");
    const a = safeLink(s.link, s.title);
    if (s.source === "jambase" && a.tagName === "A") a.rel = "noopener nofollow"; // JamBase display terms
    t.append(a);
    if (s.status) t.append(el("span", "dn-new", s.status));
    main.append(t, el("span", "rel-artist", s.venue + (s.recurring ? " · weekly" : "")));
    const bits = [];
    if (s.kind === "comedy") bits.push("Comedy");
    if (s.kind === "wrestling") bits.push("Wrestling");
    if (s.cover) bits.push(s.cover === "Free" ? "Free" : `Cover ${s.cover}`);
    const clock = new Intl.DateTimeFormat("en-US", { timeZone: zone ? s.tz : TZ, hour: "numeric", minute: "2-digit" });
    if (s.doors) bits.push(`Doors ${clock.format(new Date(s.doors))}`);
    if (s.performers && s.performers.length) bits.push(s.performers.join(", "));
    if (bits.length) main.append(el("span", "rel-type", bits.join(" · ")));
    if (s.tracked && s.tracked.length) main.append(el("span", "star", `★ ${s.tracked.join(", ")}`));
    li.append(when, main);
    return li;
  });
}

// The next few shows, then the rest behind an expander (owner: three per list, November 29, 2026).
const MUSIC_FIRST = 3;
function appendShort(box, list, withYear, moreLabel) {
  const ul = el("ul", "rel-list");
  ul.append(...showRows(list.slice(0, MUSIC_FIRST), withYear));
  box.append(ul);
  if (list.length > MUSIC_FIRST) {
    const more = el("details", "schedule");
    more.append(el("summary", null, moreLabel(list.length - MUSIC_FIRST)));
    const ul2 = el("ul", "rel-list");
    ul2.append(...showRows(list.slice(MUSIC_FIRST), withYear));
    more.append(ul2);
    box.append(more);
  }
}

// Every show the jobs found: JamBase and hand-entered (data/live_music.json) plus Eventbrite's
// (data/eventbrite_shows.json, built at deploy time), skipping an Eventbrite show already listed that
// night at that venue. Shared by Live music and Out tonight, so neither fetches anything of its own.
function allShows(d, ebFile) {
  const key = (s) => `${s.start.slice(0, 10)}|${s.venue}|${s.title.toLowerCase().replace(/[^a-z0-9]/g, "")}`;
  const nightVenue = (s) => `${s.start.slice(0, 10)}|${s.venue}`;
  const listed = new Set((d.shows || []).map(key));
  const listedNights = new Set((d.shows || []).filter((s) => s.source === "manual").map(nightVenue));
  const extra = ((ebFile && ebFile.data && ebFile.data.shows) || []).filter((s) => !listed.has(key(s)) && !listedNights.has(nightVenue(s)));
  return (d.shows || []).concat(extra).sort((a, b) => new Date(a.start) - new Date(b.start));
}

function renderMusic(file, ebFile) {
  const root = document.getElementById("music-body");
  const meta = document.getElementById("music-meta");
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No live music data yet."));
    return;
  }
  // Two columns (owner's layout, November 29, 2026): your artists' shows on the left, however far ahead
  // (each shown once, here), and What's on at all venues in the next two weeks on the right. They stack on
  // a phone.
  const now = Date.now() - 3 * 36e5;
  const soonEnd = Date.now() + d.window_days * 864e5;
  const starred = (s) => s.tracked && s.tracked.length;
  const future = allShows(d, ebFile).filter((s) => new Date(s.start).getTime() > now);
  const yours = future.filter(starred);
  const soon = future.filter((s) => new Date(s.start).getTime() <= soonEnd && !starred(s));

  const parts = [];
  const cols = el("div", "split music-split");

  const mine = el("div");
  mine.append(el("h3", null, "Coming up: your artists"));
  if (yours.length) {
    appendShort(mine, yours, true, (n) => `${n} more by your artists`);
  } else {
    mine.append(el("p", "note", "No dates announced yet."));
  }

  const whatsOn = el("div");
  whatsOn.append(el("h3", null, "What's on"));
  if (soon.length) {
    appendShort(whatsOn, soon, false, (n) => `${n} more in the next two weeks`);
  } else {
    whatsOn.append(el("p", "note", "Nothing listed for the next two weeks yet."));
  }
  cols.append(mine, whatsOn);
  parts.push(cols);

  // No venue-calendar list: the owner asked to drop it once the search covered the venues (November 29, 2026).

  if (d.jambase) {
    // Required by JamBase's display terms: a visible credit linked to jambase.com, nofollow.
    const credit = el("p", "note", "Concert data by ");
    const a = safeLink("https://www.jambase.com", "JamBase");
    a.rel = "noopener nofollow";
    credit.append(a);
    const u = d.jambase.usage;
    if (u && u.stop_at) {
      // The owner's no-cost rule: the job stops at stop_at calls a period, well under JamBase's free 1,000.
      const resets = u.period_end ? ` (resets ${fmtDay.format(new Date(u.period_end))})` : "";
      credit.append(` · ${u.used} of ${u.stop_at} calls used${resets}`);
    }
    if (d.jambase.error) {
      // e.g. the trial ended or the monthly stop was reached: say so rather than let the list go quietly stale.
      const since = d.jambase.fetched_at ? `last updated ${fmtStamp.format(new Date(d.jambase.fetched_at))}` : "no data yet";
      credit.append(` · JamBase update failed (${since})`);
    }
    parts.push(credit);
  }

  root.replaceChildren(...parts);
  const fail = failureNote(file);
  if (fail) root.prepend(fail);
  if (file.fetched_at) meta.textContent = `Updated ${fmtStamp.format(new Date(file.fetched_at))}`;
}

// ---------- Out tonight (supports date night) ----------

const laDate = (d) => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(d);
const plusDays = (iso, n) => {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};
const fmtShortDay = new Intl.DateTimeFormat("en-US", { timeZone: "UTC", weekday: "short", month: "short", day: "numeric" });
const dayLabel = (iso) => fmtShortDay.format(new Date(`${iso}T12:00:00Z`));

// Left: tonight's shows at the venues marked pop_in (drop-in places), from the same data as Live music.
// Right: art openings and shows on view this week, and the gallery list, from config/galleries.json.
function renderOutTonight(musicFile, ebFile, artFile) {
  const root = document.getElementById("tonight-body");
  const d = musicFile && musicFile.data;
  const cols = el("div", "split music-split");

  const left = el("div");
  left.append(el("h3", null, "Pop-in tonight"));
  const spots = ((d && d.venues) || []).filter((v) => v.pop_in).map((v) => v.name);
  const today = laDate(new Date());
  const now = Date.now() - 3 * 36e5;
  const atSpots = d ? allShows(d, ebFile).filter((s) => spots.includes(s.venue) && new Date(s.start).getTime() > now) : [];
  const tonight = atSpots.filter((s) => laDate(new Date(s.start)) === today);
  if (tonight.length) {
    const ul = el("ul", "rel-list");
    ul.append(...showRows(tonight, false));
    left.append(ul);
  } else {
    left.append(el("p", "note", "Nothing listed at your pop-in spots tonight."));
    const next = atSpots.slice(0, 3);
    if (next.length) {
      left.append(el("h4", "sub-h", "Next up"));
      const ul = el("ul", "rel-list");
      ul.append(...showRows(next, false));
      left.append(ul);
    }
  }
  if (spots.length) left.append(el("p", "note spots", `Pop-in spots: ${spots.join(" · ")}`));

  const right = el("div");
  right.append(el("h3", null, "Art"));
  const art = artFile && artFile.data;
  const weekEnd = plusDays(today, 7);
  // Openings and one-day events in the next week; exhibitions already on view.
  const events = ((art && art.events) || []).filter((e) =>
    (e.date >= today && e.date <= weekEnd) || (e.ends && e.date <= today && e.ends >= today))
    // Openings and events coming up first, by date; shows already on view after them.
    .sort((x, y) => (x.date < today) - (y.date < today) || x.date.localeCompare(y.date));
  if (events.length) {
    const ul = el("ul", "rel-list");
    for (const e of events) {
      const li = el("li");
      const onView = e.ends && e.date < today;
      const when = el("span", "rel-date", onView ? `Until ${dayLabel(e.ends)}` : e.date === today ? "Tonight" : dayLabel(e.date));
      if (!onView && e.time) {
        const [h, m] = e.time.split(":").map(Number);
        when.append(el("span", "sub", `${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`));
      }
      const main = el("span", "rel-main");
      const t = el("span", "rel-title");
      t.append(safeLink(e.link, e.title));
      main.append(t, el("span", "rel-artist", [e.gallery, e.neighborhood].filter(Boolean).join(" · ")));
      const kind = { opening: "Opening", exhibition: "On view", talk: "Talk", event: "Event" }[e.kind] || "";
      const bits = [kind, e.note].filter(Boolean);
      if (bits.length) main.append(el("span", "rel-type", bits.join(" · ")));
      li.append(when, main);
      ul.append(li);
    }
    right.append(ul);
  } else {
    right.append(el("p", "note", "No openings listed this week."));
  }
  const galleries = (art && art.galleries) || [];
  if (galleries.length) {
    right.append(el("h4", "sub-h", "Galleries"));
    const ul = el("ul", "gallery-list");
    for (const g of galleries) {
      const li = el("li");
      li.append(safeLink(g.link, g.name));
      if (g.neighborhood) li.append(el("span", "vc-sub", ` ${g.neighborhood}`));
      ul.append(li);
    }
    right.append(ul);
  } else {
    right.append(el("p", "note", "Muse will add galleries here."));
  }

  cols.append(left, right);
  root.replaceChildren(cols);
}

// ---------- Album releases ----------

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// MusicBrainz dates can be partial ("2027", "2027-03"); show them at the precision given.
function relDate(d) {
  const [y, m, day] = d.split("-");
  if (!m) return y;
  const thisYear = String(new Date().getFullYear());
  if (!day) return `${MONTHS[+m - 1]} ${y}`;
  const date = new Date(`${d}T12:00:00Z`);
  const s = `${fmtWeekday.format(date)}, ${MONTHS[+m - 1]} ${+day}`;
  return y === thisYear ? s : `${s}, ${y}`;
}
// Earliest day a partial date could mean, for deciding upcoming vs recent.
const earliest = (d) => (d.length === 4 ? `${d}-01-01` : d.length === 7 ? `${d}-01` : d);
const laToday = () => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date());

function releaseMain(r) {
  const main = el("span", "rel-main");
  const t = el("span", "rel-title");
  t.append(safeLink(r.link, r.title));
  main.append(t, el("span", "rel-artist", r.artists));
  main.append(el("span", "rel-type" + (r.studio ? " studio" : ""), r.type + (r.source === "manual" ? " · added by hand" : "")));
  return main;
}

// Archival runs (Grateful Dead's daily show releases, for example) collapse into one row per artist
// so a new studio album still stands out.
const GROUP_AT = 4;
function releaseRows(list, newestFirst) {
  const rows = [];
  const byArtist = new Map();
  for (const r of list) {
    if (r.studio) continue;
    const k = r.artists;
    byArtist.set(k, (byArtist.get(k) || 0) + 1);
  }
  const grouped = new Map();
  for (const r of list) {
    if (!r.studio && byArtist.get(r.artists) >= GROUP_AT) {
      if (!grouped.has(r.artists)) {
        const g = { artists: r.artists, items: [] };
        grouped.set(r.artists, g);
        rows.push({ group: g });
      }
      grouped.get(r.artists).items.push(r);
    } else rows.push({ release: r });
  }
  return rows.map(({ release, group }) => {
    const li = el("li");
    if (release) {
      li.append(el("span", "rel-date", relDate(release.date)), releaseMain(release));
      return li;
    }
    const items = group.items;
    const first = items[0]; // newest in the recent list, soonest in the upcoming list
    const short = (r) => relDate(r.date).replace(/^\w+, /, "");
    const dates = items.map((r) => r.date).sort();
    const range = `${short({ date: dates[0] })} – ${short({ date: dates[dates.length - 1] })}`;
    const det = el("details", "rel-group");
    const sum = el("summary");
    const main = el("span", "rel-main");
    main.append(
      el("span", "rel-title", `${items.length} releases`),
      el("span", "rel-artist", group.artists),
      el("span", "rel-type", `${[...new Set(items.map((x) => x.type))].join(", ")}, ${range}`),
    );
    sum.append(main);
    const ul = el("ul");
    for (const r of items) {
      const row = el("li");
      row.append(el("span", "rel-date", relDate(r.date).replace(/^\w+, /, "")), safeLink(r.link, r.title));
      ul.append(row);
    }
    det.append(sum, ul);
    li.classList.add("has-group");
    li.append(el("span", "rel-date", relDate(first.date)), det);
    return li;
  });
}

function renderAlbums(file) {
  const root = document.getElementById("albums-body");
  const meta = document.getElementById("albums-meta");
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No release data yet."));
    return;
  }
  const today = laToday();
  const all = d.releases || [];
  const upcoming = all.filter((r) => earliest(r.date) > today);
  const recent = all.filter((r) => earliest(r.date) <= today).reverse();

  // `limit`: show only the first few rows, with the full list behind an expander (like the sports schedules).
  const col = (title, list, newestFirst, empty, limit) => {
    const c = el("div");
    c.append(el("h3", null, title));
    if (!list.length) {
      c.append(el("p", "note", empty));
      return c;
    }
    // The preview shows exactly `limit` releases, one per row; grouping only applies in the full list.
    const ul = el("ul", "rel-list");
    ul.append(...releaseRows(limit ? list.slice(0, limit) : list, newestFirst));
    c.append(ul);
    if (limit && list.length > limit) {
      const det = el("details", "schedule");
      det.append(el("summary", null, `All releases, last ${d.lookback_days} days (${list.length})`));
      const all = el("ul", "rel-list");
      all.append(...releaseRows(list, newestFirst));
      det.append(all);
      c.append(det);
    }
    return c;
  };
  root.replaceChildren(
    col("Upcoming", upcoming, false, "Nothing announced yet."),
    col(`Last ${d.lookback_days} days`, recent, true, "No releases in this window.", 3),
  );

  if (d.needs_attention && d.needs_attention.length) {
    const p = el("p", "attn");
    const names = d.needs_attention.map((a) => a.name).join(", ");
    p.append(`Not tracked until matched: ${names}. Several artists share ${d.needs_attention.length > 1 ? "these names" : "this name"}; add a "hint" or "mbid" in `);
    p.append(safeLink("https://github.com/mr-norris/interests-dashboard/blob/main/config/album-artists.json", "config/album-artists.json"), ".");
    root.append(p);
  }
  const fail = failureNote(file);
  if (fail) root.prepend(fail);
  if (file.fetched_at) meta.textContent = `Updated ${fmtStamp.format(new Date(file.fetched_at))}`;
}

// ---------- Comedy ----------

// Links only (owner's choice): one card per venue, pointing at its own calendar.
function renderComedy(file) {
  const root = document.getElementById("comedy-body");
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No venues yet."));
    return;
  }
  const ul = el("ul", "venue-cards");
  for (const v of d.venues || []) {
    const li = el("li");
    const a = safeLink(v.calendar_url, null);
    a.append(el("span", "vc-name", v.only_show || v.name));
    a.append(el("span", "vc-sub", v.only_show ? `${v.name} · ${v.neighborhood || ""}` : v.neighborhood || ""));
    li.append(a);
    ul.append(li);
  }
  root.replaceChildren(ul);
}

// ---------- Date night ----------

function renderDateNight(file) {
  const root = document.getElementById("datenight-body");
  const meta = document.getElementById("datenight-meta");
  const d = file.data;
  if (!d) {
    root.replaceChildren(failureNote(file) || el("p", "note", "No picks yet."));
    return;
  }
  const ul = el("ul", "dn-cards");
  for (const p of d.picks || []) {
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
    ul.append(li);
  }
  root.replaceChildren(ul);

  const foot = el("p", "dn-foot");
  foot.append(el("span", null, `New picks every Monday. ${d.left_this_cycle} of ${d.pool_size} places left before any repeat.`));
  if (d.suggestions && d.suggestions.length) {
    const s = el("span");
    s.append("New on the Eastside, not on your list yet: ");
    d.suggestions.forEach((x, i) => {
      if (i) s.append("; ");
      s.append(safeLink(x.link, x.title), ` (${x.eastside.join(", ")})`);
    });
    foot.append(s);
  }
  root.append(foot);
  const fail = failureNote(file);
  if (fail) root.prepend(fail);
  if (d.week) meta.textContent = `Week of ${fmtLongDay.format(new Date(d.week + "T12:00:00Z")).replace(/^\w+, /, "")}`;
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

// ---------- Sports ----------

function gameRow(g, opts = {}) {
  const li = el("li");
  const date = new Date(g.date);
  if (g.state === "post") li.classList.add("past");
  if (opts.next) li.classList.add("next");

  const when = el("span", "when");
  const showYear = fmtYear.format(date) !== fmtYear.format(new Date());
  // ESPN stores games with no set time as midnight Eastern, so read their date in Eastern.
  const day = g.time_valid ? fmtDay.format(date) : fmtDayET.format(date);
  when.append(day + (showYear ? ", " + fmtYear.format(date) : ""));
  if (g.state !== "post") when.append(el("span", "sub", g.time_valid ? fmtTime.format(date) : "Time TBD"));
  li.append(when);

  const opp = el("span", "opp");
  const label = safeLink(g.link, null);
  label.append(g.prefix + " ");
  if (g.rank) label.append(el("span", "rank", "#" + g.rank));
  label.append(g.opponent);
  opp.append(label);
  li.append(opp);

  let right;
  if (g.state === "in") right = el("span", "result live", "In progress");
  else if (g.result && !g.canceled) right = el("span", "result " + g.result.wl, `${g.result.wl} ${g.result.us}–${g.result.them}`);
  else if (g.canceled) right = el("span", "tv", g.status || "Postponed");
  else right = el("span", "tv", g.tv || "");
  li.append(right);
  return li;
}

function renderTeam(t) {
  const sec = el("article", "team");
  if (t.color && /^#[0-9a-f]{3,8}$/i.test(t.color)) sec.style.setProperty("--team", t.color);

  const head = el("div", "team-head");
  const h3 = el("h3");
  h3.append(safeLink(t.link, t.title));
  head.append(h3);

  // Overall win–loss record (wins–losses, plus ties when there are any), on its own labeled line.
  const rec = el("div", "team-record");
  if (t.record) {
    rec.append(el("span", "record", t.record.replace(/-/g, "–")));
    rec.append(el("span", "record-label", t.record_note ? t.record_note.replace(/record$/, "W–L") : "Overall W–L"));
  } else {
    rec.append(el("span", "record-label", "No record yet"));
  }
  if (t.standing) rec.append(el("span", "meta", t.standing));
  head.append(rec);
  sec.append(head);
  if (t.error) sec.append(el("p", "err", "This team's last update failed; showing older data."));

  const games = t.games || [];
  // Data can be up to an hour old, so also treat long-past start times as finished.
  const cutoff = Date.now() - 5 * 36e5;
  const isUpcoming = (g) => g.state !== "post" && new Date(g.date).getTime() > cutoff;
  const upcoming = games.filter(isUpcoming);
  const nextIdx = games.findIndex(isUpcoming);

  if (upcoming.length) {
    const ul = el("ul", "games");
    upcoming.slice(0, 1).forEach((g) => ul.append(gameRow(g)));
    sec.append(ul);
  } else {
    sec.append(el("p", "note", "No upcoming games on the schedule yet."));
  }

  if (games.length) {
    const det = el("details", "schedule");
    det.append(el("summary", null, `Full schedule (${games.length} games)`));
    const all = el("ul", "games");
    games.forEach((g, i) => all.append(gameRow(g, { next: i === nextIdx })));
    det.append(all);
    det.addEventListener("toggle", () => {
      if (det.open && nextIdx > 2) all.scrollTop = all.children[nextIdx - 1].offsetTop;
    }, { once: true });
    sec.append(det);
  }
  return sec;
}

function renderSports(file) {
  const root = document.getElementById("teams");
  const meta = document.getElementById("sports-meta");
  const teams = (file.data && file.data.teams) || [];
  root.replaceChildren(...teams.map(renderTeam));
  if (!teams.length) root.append(failureNote(file) || el("p", "note", "No schedule data yet."));
  else {
    const fail = failureNote(file);
    if (fail) root.before(fail);
  }
  if (file.fetched_at) meta.textContent = `Updated ${fmtStamp.format(new Date(file.fetched_at))}`;
}

// ---------- Boot ----------

function showLoadError(where, err) {
  console.error(err);
  where.replaceChildren(el("p", "err", "Couldn't read this section's data file."));
}

document.getElementById("today").textContent = fmtLongDay.format(new Date());

loadData("weather").then(renderWeather).catch((e) => {
  const body = document.querySelector("#weather-tile .tile-body");
  showLoadError(body, e);
});
loadData("word_of_day").then(renderWord).catch((e) => showLoadError(document.querySelector("#word-tile .tile-body"), e));

loadData("comedy").then(renderComedy).catch((e) => showLoadError(document.getElementById("comedy-body"), e));
loadData("date_night").then(renderDateNight).catch((e) => showLoadError(document.getElementById("datenight-body"), e));
loadData("restaurants").then(renderRestaurants).catch((e) => showLoadError(document.getElementById("restaurants-body"), e));
// Eventbrite shows (small venues) live in their own file, built at deploy time and never committed;
// it may not exist, and both sections work without it. The same data fills Live music and Out tonight.
Promise.all([loadData("live_music"), loadData("eventbrite_shows").catch(() => null), loadData("art").catch(() => null)])
  .then(([music, eb, art]) => {
    try { renderMusic(music, eb); } catch (e) { showLoadError(document.getElementById("music-body"), e); }
    try { renderOutTonight(music, eb, art); } catch (e) { showLoadError(document.getElementById("tonight-body"), e); }
  })
  .catch((e) => {
    showLoadError(document.getElementById("music-body"), e);
    showLoadError(document.getElementById("tonight-body"), e);
  });
loadData("albums").then(renderAlbums).catch((e) => showLoadError(document.getElementById("albums-body"), e));
loadData("sports").then(renderSports).catch((e) => showLoadError(document.getElementById("teams"), e));
