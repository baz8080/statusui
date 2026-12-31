/* statusui — shared browser helpers, inlined into each page by statusui.assemble().
   Plain globals, ES5, and nothing runs at load: the page calls what it needs.
   A site's own script must not redeclare any name defined here. */
"use strict";

var M3 = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
var MFULL = ["January","February","March","April","May","June",
             "July","August","September","October","November","December"];
var D3 = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
var PARTIAL_NOTE = " - only part of this day was recorded";

function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, function (symbol) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[symbol];
  });
}
function slug(text) { return text.toLowerCase().replace(/[^a-z0-9]+/g, "-"); }
function monthLabel(ym) { return M3[+ym.slice(5, 7) - 1] + " " + ym.slice(0, 4); }
function monthLabelLong(ym) { return MFULL[+ym.slice(5, 7) - 1] + " " + ym.slice(0, 4); }
function fmtDays(count) {
  if (count < 2) return "1 day";
  if (count < 60) return count + " days";
  return (count / 30.44).toFixed(1) + " months";
}
// `days` formats the whole-days branch; the default keeps days as days
function fmtHours(hours, days) {
  if (hours < 1) return Math.round(hours * 60) + " min";
  if (hours < 48) return hours.toFixed(hours < 10 ? 1 : 0) + " h";
  var wholeDays = Math.round(hours / 24);
  return days ? days(wholeDays) : wholeDays + (wholeDays === 1 ? " day" : " days");
}
// "2026-08-16T20:21" -> "16 Aug, 20:21", or "16 Aug 2026, 20:21" with the year
function when(ts, withYear) {
  if (!ts) return "";
  return +ts.slice(8, 10) + " " + M3[+ts.slice(5, 7) - 1] +
    (withYear ? " " + ts.slice(0, 4) : "") + ", " + ts.slice(11, 16);
}
// "2026-08-01" -> "Sat 1 Aug": a date the way a reader says one. The ISO
// string stays behind the scenes for sorting and comparisons.
function fmtDay(iso) {
  var day = new Date(iso.slice(0, 10) + "T00:00:00Z");
  return D3[day.getUTCDay()] + " " + day.getUTCDate() + " " + M3[day.getUTCMonth()];
}
// fmtDay plus the year, only when it isn't the year of `today` — the caller's
// clock as an ISO string, so a page rebuilt later renders the same.
function fmtDate(iso, today) {
  return fmtDay(iso) + (iso.slice(0, 4) === String(today).slice(0, 4) ? "" : " " + iso.slice(0, 4));
}

/* --- month tabs and day bars ------------------------------------------- */
// aria-pressed carries the .on state to screen readers, which otherwise hear
// five identical buttons with no way to tell which month is showing
function monthTabs(months, current, fn) {
  return months.map(function (month) {
    var on = month === current;
    return '<button class="' + (on ? "on" : "") + '" aria-pressed="' + on + '" onclick="' +
      fn + "('" + month + "')\">" + monthLabel(month) + "</button>";
  }).join("");
}

// scrollLeft rather than scrollIntoView(), which can scroll the page too.
function revealMonthTab(strip) {
  var on = strip && strip.querySelector("button.on");
  if (!on) return;
  var stripBox = strip.getBoundingClientRect();
  var tabBox = on.getBoundingClientRect();
  var pad = 16;
  if (tabBox.left < stripBox.left + pad) strip.scrollLeft += tabBox.left - stripBox.left - pad;
  else if (tabBox.right > stripBox.right - pad) strip.scrollLeft += tabBox.right - stripBox.right + pad;
}

// A rotate or window resize narrows the strip without re-rendering it, which
// leaves the selected tab stranded off the end. Hidden views measure zero, and
// re-render before they are shown anyway.
function bindMonthReveal() {
  window.addEventListener("resize", function () {
    var strips = document.querySelectorAll(".months");
    for (var i = 0; i < strips.length; i++) {
      if (strips[i].clientWidth) revealMonthTab(strips[i]);
    }
  });
}

// describe(cell, date) -> [cls, caption, qualify]; a day in `partial` gets the
// part-day suffix unless qualify is false. data-cap feeds the .daycap readout;
// no title — it would repeat that, late, and never on a phone.
function dayCells(cells, ym, describe, partial) {
  var out = "";
  for (var i = 0; i < cells.length; i++) {
    var date = ym + "-" + String(i + 1).padStart(2, "0");
    var described = describe(cells[i], date), cap = described[1];
    if (described[2] !== false && partial && partial.indexOf(date) !== -1) cap += PARTIAL_NOTE;
    out += '<i class="' + described[0] + '" data-cap="' + esc(cap) + '"></i>';
  }
  return out;
}

/* --- loading a per-place shard ------------------------------------------ */
// A query string on a file:// URL is part of the path, so cache-busting there
// would 404 the shard this mechanism exists to keep loadable.
function cacheBust(data) {
  return location.protocol === "file:" ? "" : "?v=" + encodeURIComponent(data.generated);
}

// Injected <script>, not fetch: the site has to work opened straight off disk,
// and fetch cannot read a file:// URL. state[key] goes "loading" -> "ok" |
// "error", and "error" -> "ok" when a timed-out script lands late, calling done
// again; isLoaded() is the truth, because onload alone is not success: a
// file served but blocked, or truncated, loads without assigning anything.
var SHARD_TIMEOUT_MS = 10000;

function loadShard(state, key, src, isLoaded, done) {
  if (isLoaded()) state[key] = "ok";
  if (state[key] === "ok" || state[key] === "loading") return done();
  state[key] = "loading";
  var script = document.createElement("script");
  script.src = src;
  var settled = false;
  var timer = setTimeout(finish, SHARD_TIMEOUT_MS);
  function finish() {
    if (settled) {
      // landing after the timeout is still the data, and the page is showing an error
      if (state[key] !== "ok" && isLoaded()) { state[key] = "ok"; done(); }
      return;
    }
    settled = true;
    clearTimeout(timer);
    state[key] = isLoaded() ? "ok" : "error";
    done();
  }
  script.onload = finish;
  script.onerror = finish;
  document.head.appendChild(script);
}

// A hold that is never released would blank the page, so each one gives up, but only
// after a shard's own timeout has had its chance to release it with the error drawn.
function pending(on) {
  var root = document.documentElement;
  pending.owned = true;
  clearTimeout(pending.timer);
  root.classList.toggle("wait", !!on);
  if (on) {
    pending.timer = setTimeout(function () { root.classList.remove("wait"); }, SHARD_TIMEOUT_MS + 2000);
  }
}

/* --- the place search ---------------------------------------------------- */
// Typing "dun laoghaire" has to find Dún Laoghaire.
function foldAccents(text) {
  return text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

// Ranked hits for a place query against {county: [entry]}, where an entry is a
// name or a [name, target] pair: counties whose own name starts with `query` come
// first, then indexed names by how early they match, alphabetical within a
// rank, capped at 40 so one keystroke cannot render a thousand buttons. Pure,
// and callers can pass `query` as typed.
//
// A hit is [name, county], or [name, county, target] when the entry carried
// one. The target is shipped by the site rather than derived here because the
// slug above is not statusui.slug: it leaves a fada as a dash, which would send
// 20 of Ireland's place names to a URL that does not exist.
function searchHits(query, counties, index) {
  query = foldAccents(query);
  var hits = [];
  // Counties first, so typing a county name never buries it under the places
  // inside it.
  counties.forEach(function (county) {
    if (foldAccents(county).indexOf(query) === 0) {
      hits.push({ name: county, county: county, rank: 0, target: null });
    }
  });
  counties.forEach(function (county) {
    (index[county] || []).forEach(function (entry) {
      var plain = typeof entry === "string";
      var name = plain ? entry : entry[0];
      var at = foldAccents(name).indexOf(query);
      if (at !== -1) {
        hits.push({ name: name, county: county, rank: at + 1, target: plain ? null : entry[1] });
      }
    });
  });
  hits.sort(function (a, b) { return a.rank - b.rank || a.name.localeCompare(b.name); });
  // keyed on the target too: a targeted entry named for its county is a
  // different destination, a bare one (lifts indexes each station under
  // itself) is still the county's own row
  var seen = {}, out = [];
  for (var i = 0; i < hits.length && out.length < 40; i++) {
    var hit = hits[i];
    var key = hit.name + "|" + hit.county + "|" + (hit.target == null ? "" : hit.target);
    if (!seen[key]) {
      seen[key] = true;
      // the pair stays a pair when there is no target, so a site that indexes
      // plain names sees exactly the shape it saw before
      out.push(hit.target == null ? [hit.name, hit.county] : [hit.name, hit.county, hit.target]);
    }
  }
  return out;
}

// The search box. The name index is the one payload that grows with the number
// of distinct places rather than with time, so it is fetched on the first
// keystroke instead of loading for every reader who never searches.
// opts: input and results are elements, counties an array of county names,
// src the index URL (already cache-busted), loaded() returns the
// {county: [entry]} index or falsy, pick(county, target) navigates.
// note(name, county, target), optional, returns the annotation shown beside a
// hit; the default is the county, dropped when the hit is the county itself.
// A targeted hit named for its county keeps the county, so it never renders
// as a twin of the county's row above it; a site will want its own word there.
// href(county, target), optional, makes each hit a real link to that URL - a
// search hit is an entry point rather than a drill-down, so it should be
// something a reader can middle-click, copy and share. pick() returning true
// means it was handled in the app and the link is suppressed; anything else
// lets the browser follow it. Without href the hits stay buttons.
function bindSearch(opts) {
  var state = null, waiting = [];
  function ensure(then) {
    // an index already in place (preloaded, or from a prior bind) needs no fetch
    if (state !== "ok" && opts.loaded()) state = "ok";
    if (state === "ok") return then();
    // Queue rather than call straight back: a second keystroke arriving while
    // the index is still in flight would otherwise run the callback against
    // an index that has not landed and report the search as permanently
    // broken. loaded() is the truth, not onload — a file served but blocked,
    // or truncated, loads without assigning anything.
    waiting.push(then);
    if (state === "loading") return;
    state = "loading";
    var script = document.createElement("script");
    script.src = opts.src;
    // settled, as in loadShard: a timed-out script's late onload must not
    // re-run finish against a retry's state and flush its queue early
    var settled = false;
    var timer = setTimeout(finish, SHARD_TIMEOUT_MS);
    function finish() {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      state = opts.loaded() ? "ok" : "error";
      var queued = waiting;
      waiting = [];
      queued.forEach(function (fn) { fn(); });
    }
    script.onload = finish;
    script.onerror = finish;
    document.head.appendChild(script);
  }
  function show() {
    // The query is re-read rather than captured: a callback queued behind the
    // index load fires after the reader has typed more, and the newest query
    // is the one they are waiting on.
    var query = opts.input.value.trim();
    if (query.length < 2) { opts.results.hidden = true; return; }
    // A callback queued behind the fetch must not reopen a dropdown the
    // reader dismissed while it was in flight; focus still on the box means
    // they are typing, not dismissing.
    if (opts.results.hidden && document.activeElement !== opts.input) return;
    var idx = opts.loaded();
    opts.results.hidden = false;
    if (!idx) {
      opts.results.innerHTML = '<div class="none">Search is unavailable - try reloading.</div>';
      return;
    }
    var hits = searchHits(query, opts.counties, idx);
    opts.results.innerHTML = hits.length
      ? hits.map(function (hit) {
          var name = hit[0], county = hit[1], target = hit[2];
          var hitNote = opts.note ? opts.note(name, county, target)
            : (name === county && target == null ? "" : county);
          var attrs = ' data-c="' + esc(county) + '"' +
            (target == null ? "" : ' data-t="' + esc(target) + '"');
          var body = esc(name) + (hitNote ? ' <span class="rc">' + esc(hitNote) + "</span>" : "");
          return opts.href
            ? '<a href="' + esc(opts.href(county, target)) + '"' + attrs + ">" + body + "</a>"
            : "<button" + attrs + ">" + body + "</button>";
        }).join("")
      : '<div class="none">Nothing matching “' + esc(query) + '”</div>';
  }
  opts.input.addEventListener("input", function () {
    if (opts.input.value.trim().length < 2) { opts.results.hidden = true; return; }
    if (state !== "ok") {
      opts.results.hidden = false;
      opts.results.innerHTML = '<div class="none">Searching…</div>';
    }
    ensure(show);
  });
  // data-c rather than an inline onclick: a name with an apostrophe would need
  // escaping twice over, and one delegated listener survives every re-render.
  opts.results.addEventListener("click", function (event) {
    var choice = event.target.closest("[data-c]");
    // bounded to the dropdown: the selector lost its `button` qualifier when
    // hits became links, so an unmatched click would otherwise climb out of
    // the box and pick up any ancestor a site happens to mark with data-c
    if (!choice || !opts.results.contains(choice)) return;
    // a modified click on a real link is the reader asking for a new tab, so
    // it is the browser's to handle. Only when there is a link: without href a
    // hit is a button, nothing would follow it, and the pick still has to run.
    if (opts.href &&
        (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button)) return;
    opts.input.value = "";
    opts.results.hidden = true;
    if (opts.pick(choice.dataset.c, choice.dataset.t) === true) event.preventDefault();
  });
  document.addEventListener("click", function (event) {
    if (!event.target.closest(".search")) opts.results.hidden = true;
  });
}

/* --- the build stamp ----------------------------------------------------- */
// How far the data behind this page reaches. The build clock (D.generated)
// stays out of it: a reader cares where the record stops, not when the site
// was assembled. Past the threshold the date itself goes red, which says the
// record is not current without claiming to know why it is not.
function stampLine(data) {
  return "Data to " + (data.stale ? '<span class="stale">' : "<span>") + esc(data.observed) + "</span>.";
}
