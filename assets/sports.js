// Sports: three teams side by side, each with its record, its next game, and its full schedule behind an
// expander. Off the page since December 9, 2026 (issue #53); kept here to bring back or to use on another page.
// No page loads this file, and nothing fetches its data, while Sports is off.
//
// To put Sports back on a page:
//   1. In the page, where the section should sit:
//        <section class="section" id="sports" aria-labelledby="sports-h">
//          <div class="section-head"><h2 id="sports-h">Sports</h2></div>
//          <div class="teams" id="teams"><p class="note">Loading schedules…</p></div>
//        </section>
//      and in the footer, the credit: <span>Schedules from <a href="https://www.espn.com/">ESPN</a></span>
//   2. In the page's <head>, after app.js and style.css:
//        <link rel="stylesheet" href="assets/sports.css">
//        <script src="assets/sports.js" defer></script>
//   3. In .github/workflows/hourly.yml, a step that runs `python sports.py` (fetchers/sports.py, config/teams.json),
//      and in fetchers/health.py, ("sports", "Sports", 6) in FRESHNESS. Do both in one commit.
//
// It needs these from app.js, which must load first: el, safeLink, failureNote, loadData, showLoadError,
// fmtDay, fmtTime, fmtYear, and HOURLY with drawHourly (the open page's five-minute refresh). On a page without
// app.js, bring those along.
"use strict";

const fmtDayET = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", weekday: "short", month: "short", day: "numeric" });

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
  sec.dataset.team = t.title;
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
  const teams = (file.data && file.data.teams) || [];
  // This runs again when the open page re-reads the file (see "Keeping an open page current" in app.js), so remember
  // which full schedules are open and how far each is scrolled, and put them back after the redraw.
  const open = new Map();
  root.querySelectorAll("article.team").forEach((a) => {
    const det = a.querySelector("details.schedule");
    if (det && det.open) open.set(a.dataset.team, det.querySelector("ul.games").scrollTop);
  });
  document.querySelectorAll("#sports .sports-fail").forEach((n) => n.remove());
  root.replaceChildren(...teams.map(renderTeam));
  root.querySelectorAll("article.team").forEach((a) => {
    const det = a.querySelector("details.schedule");
    if (!det || !open.has(a.dataset.team)) return;
    const list = det.querySelector("ul.games");
    const top = open.get(a.dataset.team);
    // Added after renderTeam's own toggle handler (which jumps to the next game), so this one has the last word.
    det.addEventListener("toggle", () => { list.scrollTop = top; }, { once: true });
    det.open = true;
  });
  if (!teams.length) root.append(failureNote(file) || el("p", "note", "No schedule data yet."));
  else {
    const fail = failureNote(file);
    if (fail) {
      fail.classList.add("sports-fail");
      root.before(fail);
    }
  }
}

// Draw the section, and join the open page's five-minute refresh.
HOURLY.sports = renderSports;
loadData("sports").then((f) => drawHourly("sports", f)).catch((e) => showLoadError(document.getElementById("teams"), e));
