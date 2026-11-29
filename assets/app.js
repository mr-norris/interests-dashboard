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

// ---------- S&P 500 (TradingView widget) ----------
// The one view-time third-party load on the page, chosen by the owner (see CLAUDE.md).
// TradingView's free widgets don't carry the S&P 500 index itself, so this shows SPY, an S&P 500 ETF.
// Loaded after everything else has rendered; a plain link replaces it if it fails or is blocked.

const SPX = {
  symbol: "AMEX:SPY",
  link: "https://www.tradingview.com/symbols/AMEX-SPY/",
  base: "https://s3.tradingview.com/external-embedding/",
  timeoutMs: 12000,
};

// One TradingView embed: a container div with the widget's settings in its script tag.
function tvEmbed(file, config, height, onError) {
  const container = el("div", "tradingview-widget-container");
  container.style.height = height;
  const inner = el("div", "tradingview-widget-container__widget");
  inner.style.height = "100%";
  const script = document.createElement("script");
  script.src = SPX.base + file;
  script.async = true;
  script.onerror = onError;
  script.textContent = JSON.stringify(config);
  container.append(inner, script);
  return container;
}

function loadSpxWidget() {
  const box = document.getElementById("spx-widget");
  const fallback = document.getElementById("spx-fallback");
  if (!box || box.dataset.loaded) return;
  box.dataset.loaded = "1";

  const fail = () => {
    if (box.querySelectorAll("iframe").length >= 2) return;
    box.hidden = true;
    fallback.hidden = false;
  };
  const theme = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";

  // Single ticker: price and the day's change in dollars and percent.
  box.append(tvEmbed("embed-widget-single-quote.js", {
    symbol: SPX.symbol, width: "100%", isTransparent: true, colorTheme: theme, locale: "en",
  }, "78px", fail));
  // Mini chart, chart only: the past month.
  box.append(tvEmbed("embed-widget-mini-symbol-overview.js", {
    symbol: SPX.symbol, width: "100%", height: "100%", locale: "en", dateRange: "1M",
    colorTheme: theme, isTransparent: true, autosize: true, largeChartUrl: "", chartOnly: true, noTimeScale: false,
  }, "100px", fail));
  setTimeout(fail, SPX.timeoutMs);
}

// Wait for the page (and its data) to finish, then for an idle moment, so the widget never delays the rest.
function scheduleSpx() {
  const go = () => ("requestIdleCallback" in window ? requestIdleCallback(loadSpxWidget, { timeout: 2000 }) : setTimeout(loadSpxWidget, 300));
  if (document.readyState === "complete") go();
  else window.addEventListener("load", go, { once: true });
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

// ---------- Marine tiles (sailing, surfing): measurements only, no verdicts ----------

const DASH = "–";
const fmtHM = fmt({ hour: "numeric", minute: "2-digit" });
const fmtHour = fmt({ hour: "numeric" });
const fmtShortDate = fmt({ month: "short", day: "numeric" });
const fmtDayKey = fmt({ year: "numeric", month: "2-digit", day: "2-digit" });
const dayKey = (d) => fmtDayKey.format(new Date(d));

function windText(kn, gust, dir) {
  if (kn == null) return DASH;
  let s = `${dir ? dir + " " : ""}${Math.round(kn)} kn`;
  if (gust != null && Math.round(gust) > Math.round(kn)) s += `, gusts ${Math.round(gust)}`;
  return s;
}
function waveText(ft, period, dir) {
  if (ft == null) return DASH;
  return [`${ft.toFixed(1)} ft`, period != null ? `${Math.round(period)} s` : null, dir].filter(Boolean).join(" · ");
}
const signedFt = (v) => `${v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)} ft`;
const tideText = (e) => `${e.type} ${signedFt(e.height_ft)}, ${fmtHM.format(new Date(e.time))}`;
const upcomingTides = (tides) => ((tides && tides.events) || []).filter((e) => new Date(e.time).getTime() > Date.now());

// "fresh" | "stale" | "offline" for an observation time.
function freshness(iso, d) {
  if (!iso) return "offline";
  const h = hoursSince(iso);
  if (h > (d.offline_after_hours || 24)) return "offline";
  if (h > (d.stale_after_hours || 3)) return "stale";
  return "fresh";
}

function kv(k, v, sub) {
  const row = el("span", "kv");
  const val = el("span", "v");
  if (v instanceof Node) val.append(v); else val.textContent = v;
  if (sub) val.append(el("span", "sub meta", sub));
  row.append(el("span", "k", k), val);
  return row;
}
function withAge(text, iso, d) {
  const span = el("span", null, text);
  if (freshness(iso, d) === "stale") span.append(" ", el("span", "chip", ageText(iso)));
  return span;
}

function zoneAlerts(zoneFile) {
  const z = zoneFile && zoneFile.data;
  if (!z || !z.alerts) return [];
  return z.alerts.map((a) => {
    const now = Date.now();
    let when = "";
    if (a.onset && new Date(a.onset).getTime() > now) when = ` from ${fmtStamp.format(new Date(a.onset))}`;
    else if (a.ends) when = ` until ${fmtStamp.format(new Date(a.ends))}`;
    return el("span", "wx-alert", `${a.event}${when}`);
  });
}

function zoneBlock(zoneFile) {
  const block = el("div", "mx-block");
  block.append(el("h4", null, "NWS marine forecast"));
  const z = zoneFile && zoneFile.data;
  if (!z) {
    block.append(el("p", "note", "Marine forecast not available."));
    return block;
  }
  for (const h of z.headlines || []) block.append(el("p", "mx-text", `...${h}...`));
  const p = (z.periods || [])[0];
  if (p) {
    const t = el("p", "mx-text");
    t.append(el("b", null, p.name + ": "), p.text);
    block.append(t);
  }
  const expired = z.expires && new Date(z.expires).getTime() < Date.now();
  block.append(el("span", "meta", `Zone ${z.zone}, issued ${z.issued || "?"}${expired ? " (expired)" : ""}`));
  if (z.alerts && z.alerts.length) {
    for (const a of z.alerts) if (a.headline) block.append(el("span", "meta", a.headline));
  } else if (z.alerts_error) {
    block.append(el("span", "meta", "Marine alerts couldn't be checked on the last update."));
  }
  block.append(safeLink(z.link, "Full marine forecast"));
  return block;
}

function tideBlock(tides, n) {
  const block = el("div", "mx-block");
  block.append(el("h4", null, `Tides, ${(tides && tides.station) || ""}`));
  const ul = el("ul", "mx-rows");
  for (const e of upcomingTides(tides).slice(0, n)) {
    const d = new Date(e.time);
    const li = el("li");
    li.append(el("span", "t", dayKey(d) === dayKey(Date.now()) ? fmtHM.format(d) : `${fmtWeekday.format(d)} ${fmtHM.format(d)}`), el("span", null, `${e.type} ${signedFt(e.height_ft)}`));
    ul.append(li);
  }
  if (!ul.children.length) block.append(el("p", "note", "No tide predictions available."));
  else block.append(ul);
  return block;
}

function tileShell(id, label) {
  const tile = document.getElementById(id);
  const summary = el("summary");
  summary.append(el("span", "tile-label", label));
  const body = el("span", "tile-body");
  summary.append(body);
  const detail = el("div", "tile-detail");
  tile.replaceChildren(summary, detail);
  return { body, detail };
}

// Hours to show for "the rest of the day": the remaining hours today, or the next 6 if few remain.
function restOfDay(hourly) {
  const now = Date.now();
  let rows = (hourly || []).filter((h) => new Date(h.time).getTime() >= now - 30 * 60e3);
  const today = rows.filter((h) => dayKey(h.time) === dayKey(now));
  rows = today.length >= 4 ? today : rows.slice(0, 6);
  if (rows.length > 8) rows = rows.filter((_, i) => i % 2 === 0);
  return rows;
}
const currentHour = (hourly) =>
  (hourly || []).filter((h) => new Date(h.time).getTime() <= Date.now()).pop() || (hourly || [])[0];

function renderSailing(file, zoneFile) {
  const d = file.data;
  const { body, detail } = tileShell("sailing-tile", (d && d.label) || "San Pedro sailing");
  if (!d) {
    body.append(failureNote(file) || el("span", "note", "No sailing data yet."));
    return;
  }

  // Wind now: the harbor-entrance station; a dash when it's offline.
  const w = d.wind_obs;
  const wState = freshness(w && w.time, d);
  const offlineNote = w && w.time ? `${w.station} offline since ${fmtShortDate.format(new Date(w.time))}` : "Station offline";
  if (wState === "offline") body.append(kv("Wind", DASH, offlineNote));
  else body.append(kv("Wind", withAge(windText(w.wind_kn, w.gust_kn, w.wind_dir), w.time, d)));

  const wv = d.waves;
  if (wv && freshness(wv.time, d) !== "offline") body.append(kv("Waves", withAge(waveText(wv.wave_ft, wv.dominant_period_s, wv.wave_dir), wv.time, d)));
  else body.append(kv("Waves", DASH, "Buoys offline"));

  const next = upcomingTides(d.tides)[0];
  body.append(kv("Tide", next ? tideText(next) : DASH));

  const shown = [wState !== "offline" && w.time, wv && freshness(wv.time, d) !== "offline" && wv.time].filter(Boolean);
  if (shown.length) body.append(el("span", "meta", `as of ${fmtHM.format(new Date(shown.sort()[0]))}`));
  body.append(...zoneAlerts(zoneFile));
  const fail = failureNote(file);
  if (fail) body.append(fail);

  // Expanded detail.
  const windBlock = el("div", "mx-block");
  windBlock.append(el("h4", null, `Wind at ${(w && w.station) || "Angels Gate"}`));
  if (wState === "offline") {
    windBlock.append(el("p", "note", w && w.time
      ? `No reading since ${fmtStamp.format(new Date(w.time))}. The station appears to be offline.`
      : "No recent reading. The station appears to be offline."));
  } else {
    windBlock.append(el("span", null, `${windText(w.wind_kn, w.gust_kn, w.wind_dir)}, ${fmtHM.format(new Date(w.time))}`));
  }
  detail.append(windBlock);

  const fc = d.forecast;
  const fcBlock = el("div", "mx-block");
  fcBlock.append(el("h4", null, "Wind forecast (Open-Meteo)"));
  const rows = fc ? restOfDay(fc.hourly) : [];
  if (rows.length) {
    const ul = el("ul", "mx-rows");
    for (const h of rows) {
      const li = el("li");
      li.append(el("span", "t", fmtHour.format(new Date(h.time))), el("span", null, windText(h.wind_kn, h.gust_kn, h.wind_dir)));
      ul.append(li);
    }
    fcBlock.append(ul);
  } else fcBlock.append(el("p", "note", "Wind forecast not available."));
  detail.append(fcBlock);

  const wvBlock = el("div", "mx-block");
  wvBlock.append(el("h4", null, wv ? `Waves at ${wv.buoy} (${wv.id})` : "Waves"));
  if (wv) {
    const bits = [
      wv.wave_ft != null ? `${wv.wave_ft.toFixed(1)} ft` : null,
      wv.dominant_period_s != null ? `dominant period ${Math.round(wv.dominant_period_s)} s` : null,
      wv.average_period_s != null ? `average ${Math.round(wv.average_period_s)} s` : null,
      wv.wave_dir ? `from ${wv.wave_dir}` : null,
    ].filter(Boolean);
    wvBlock.append(el("span", null, bits.join(", ") || DASH));
    if (wv.water_f != null) wvBlock.append(el("span", null, `Water ${Math.round(wv.water_f)}°F`));
    wvBlock.append(el("span", "meta", fmtStamp.format(new Date(wv.time))));
  } else wvBlock.append(el("p", "note", "No buoy reading available."));
  detail.append(wvBlock, tideBlock(d.tides, 4), zoneBlock(zoneFile));
}

function renderSurfing(file, zoneFile) {
  const d = file.data;
  const { body, detail } = tileShell("surf-tile", (d && d.label) || "County Line surf");
  if (!d) {
    body.append(failureNote(file) || el("span", "note", "No surf data yet."));
    return;
  }

  // Collapsed: this hour's forecast at the break. Offshore swell, not surf height.
  const h = currentHour(d.hourly);
  if (h) {
    body.append(
      kv("Swell", waveText(h.swell_ft, h.swell_period_s, h.swell_dir)),
      kv("Wind", windText(h.wind_kn, h.gust_kn, h.wind_dir)),
    );
  } else body.append(kv("Swell", DASH));
  const next = upcomingTides(d.tides)[0];
  body.append(kv("Tide", next ? tideText(next) : DASH));
  if (h && h.water_f != null) body.append(kv("Water", `${Math.round(h.water_f)}°F`));
  if (h) {
    const age = file.fetched_at && hoursSince(file.fetched_at) > (d.stale_after_hours || 3);
    const m = el("span", "meta", `forecast for ${fmtHour.format(new Date(h.time))}`);
    if (age) m.append(" ", el("span", "chip", `updated ${ageText(file.fetched_at)}`));
    body.append(m);
  }
  body.append(...zoneAlerts(zoneFile));
  const fail = failureNote(file);
  if (fail) body.append(fail);

  // Expanded: today and the next two days at a few daylight hours, plus sun and tides.
  const SNAP_HOURS = ["7 AM", "10 AM", "1 PM", "4 PM"];
  const byDay = new Map();
  for (const x of d.hourly || []) {
    const k = dayKey(x.time);
    if (!byDay.has(k)) byDay.set(k, []);
    byDay.get(k).push(x);
  }
  const fcBlock = el("div", "mx-block");
  fcBlock.append(el("h4", null, "Swell and wind forecast (Open-Meteo)"));
  [...byDay.entries()].forEach(([k, hrs], i) => {
    const first = new Date(hrs[0].time);
    const sun = (d.sun || [])[i];
    const head = el("div", "mx-day");
    head.append(el("span", null, i === 0 ? "Today" : fmtLongDay.format(first).split(",")[0]));
    if (sun) head.append(el("span", "meta", `Sunrise ${fmtHM.format(new Date(sun.sunrise))} · Sunset ${fmtHM.format(new Date(sun.sunset))}`));
    fcBlock.append(head);

    let snaps = hrs.filter((x) => SNAP_HOURS.includes(fmtHour.format(new Date(x.time))));
    if (i === 0) snaps = snaps.filter((x) => new Date(x.time).getTime() > Date.now() - 36e5);
    const ul = el("ul", "mx-rows");
    for (const x of snaps) {
      const li = el("li");
      li.append(
        el("span", "t", fmtHour.format(new Date(x.time))),
        el("span", null, `Swell ${waveText(x.swell_ft, x.swell_period_s, x.swell_dir)} · Wind ${windText(x.wind_kn, null, x.wind_dir)}`),
      );
      ul.append(li);
    }
    const tides = upcomingTides(d.tides).filter((e) => dayKey(e.time) === k);
    if (tides.length) {
      const li = el("li");
      li.append(el("span", "t", "Tides"), el("span", null, tides.map((e) => `${e.type} ${signedFt(e.height_ft)} ${fmtHM.format(new Date(e.time))}`).join(" · ")));
      ul.append(li);
    }
    if (ul.children.length) fcBlock.append(ul);
    else fcBlock.append(el("p", "note", "No more daylight forecast hours today."));
  });
  detail.append(fcBlock);

  const bBlock = el("div", "mx-block");
  bBlock.append(el("h4", null, "Buoys (observed, about 20–30 miles away)"));
  const ul = el("ul", "mx-rows");
  for (const b of d.buoys || []) {
    const li = el("li");
    const ok = b.time && freshness(b.time, d) !== "offline";
    const val = el("span");
    val.append(`${b.buoy} (${b.id}): `);
    if (ok) {
      val.append(withAge(waveText(b.wave_ft, b.dominant_period_s ?? b.average_period_s, b.wave_dir), b.time, d));
      if (b.water_f != null) val.append(`, water ${Math.round(b.water_f)}°F`);
    } else val.append(DASH);
    li.append(el("span", "t", ok ? fmtHM.format(new Date(b.time)) : "offline"), val);
    ul.append(li);
  }
  bBlock.append(ul);
  detail.append(bBlock, zoneBlock(zoneFile));
  const note = el("p", "wx-extra");
  note.append(el("span", null, "Swell is the offshore forecast, not wave height at the break."));
  detail.append(note);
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

  const col = (title, list, newestFirst, empty) => {
    const c = el("div");
    c.append(el("h3", null, title));
    if (list.length) {
      const ul = el("ul", "rel-list");
      ul.append(...releaseRows(list, newestFirst));
      c.append(ul);
    } else c.append(el("p", "note", empty));
    return c;
  };
  root.replaceChildren(
    col("Upcoming", upcoming, false, "Nothing announced yet."),
    col(`Last ${d.lookback_days} days`, recent, true, "No releases in this window."),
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
  if (file.fetched_at) meta.textContent = `${d.tracked_count} artists · updated ${fmtStamp.format(new Date(file.fetched_at))}`;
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
    upcoming.slice(0, 3).forEach((g) => ul.append(gameRow(g)));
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
scheduleSpx();
loadData("word_of_day").then(renderWord).catch((e) => showLoadError(document.querySelector("#word-tile .tile-body"), e));

// The marine zone file is shared by both marine tiles; a missing zone file doesn't block them.
const zonePromise = loadData("marine_zone").catch((e) => { console.error(e); return null; });
for (const [name, id, render] of [["sailing", "sailing-tile", renderSailing], ["surfing", "surf-tile", renderSurfing]]) {
  Promise.all([loadData(name), zonePromise])
    .then(([file, zone]) => render(file, zone))
    .catch((e) => showLoadError(document.querySelector(`#${id} .tile-body`), e));
}
loadData("albums").then(renderAlbums).catch((e) => showLoadError(document.getElementById("albums-body"), e));
loadData("sports").then(renderSports).catch((e) => showLoadError(document.getElementById("teams"), e));
