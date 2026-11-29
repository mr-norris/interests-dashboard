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
loadData("sports").then(renderSports).catch((e) => showLoadError(document.getElementById("teams"), e));
