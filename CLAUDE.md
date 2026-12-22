# statusui

<!-- house-style:begin - managed by baz8080/baz8080-house-style; change it there, not here -->
@.house/CLAUDE.md
<!-- house-style:end -->

The design layer shared by three status sites, uisce, esb and lifts, and by rail-delays,
checked out beside this repo at `../uisce`, `../esb`, `../lifts`, `../rail-delays`. Each site
installs this repo as a **uv git dependency pinned in its `uv.lock`**, and inlines `base.css`
and `ui.js` into its pages at build via `statusui.assemble()`. A change here reaches a site
only when its pin moves, and each site moves its own the next time it builds.

## To ship a change

1. Edit `src/statusui/*`. `uv run python -m unittest discover -s tests -t .`;
   `uv run python demo/build.py` and look at `demo/out/index.html` (light, dark, 375px).
   CI runs both on every push, with node installed so the mirror tests cannot skip —
   but only looking at the page catches a change that renders wrong rather than throws.
2. Open a PR here. Once it is ready, CI tests and builds all four sites with the change and
   keeps the built pages as artifacts. Look at them now. Nobody is asked again before they go
   live.
3. Merge. After each deploy, a site's Build site workflow runs `scripts/take-statusui.sh`. It
   moves the pin if the site's tests and build pass. If they fail, the site stays on its old pin
   and the run ends red. See the README, "The sites move their own pins".
4. A site must work both before and after it takes a change. If a site has to change too, merge
   the statusui part first. No site should be using it yet.

To test an **unpushed** change against a site, run its build with the local checkout overlaid:
`uv run --with-editable ../statusui <build-cmd>` from that site's directory.

## Constraints

- `src/statusui/__init__.py`: standard library only, and never a floor above the
  consumers' - 3.11, which is what esb's Raspberry Pi runs; ruff here targets it.
  `src/statusui/ui.js`: ES5 *syntax* (`var`, `function`, no arrows or template literals),
  because the redeclaration guard below only sees `var` and `function` names. It is not a
  browser floor: built-ins every current browser has, like `padStart`, are fine. Nothing runs
  at load; pages call what they need. Both guarded by `tests/test_ui.py`.
- Every global the bundle declares is listed in `tests/test_ui.py::JS_GLOBALS`; adding one is
  a deliberate act, because no site script may redeclare it. `caption.js` and `freshness.js`
  are part of that bundle and part of that list: one holds `bindDayCaption` alone, the other
  `freshness` and the two helpers only it calls, so a static page can inline either without
  the app, and a test keeps each that size. Consumers get the set from
  `statusui.js_globals()`; a site that parses `ui.js` itself sees only part of it.
- `[hidden] { display: none !important }` is the only `!important` display rule in
  `base.css`; that is the invariant that keeps the sites' view switching working.
  It leaves out `hidden="until-found"`, which the browser hides with
  `content-visibility` so that find-in-page can still reveal it.
- No page ships a CSS or JS comment: `assemble()` strips them, so nothing a page needs may
  live in one. And no shared file may name a marker, even in a comment - each is inlined
  before the markers are filled, so `<!--UI-WAIT-->` written in `ui.js` would land a
  `</script>` in the middle of it.

## Writing and names

The house pages under `.house/style/` hold the rules for comments, names and punctuation; this
repo's additions to them are in `docs/code-style.md`.

Public names (the JS globals, CSS classes, `statusui.*` and its keyword arguments) are the sites'
API: renaming one is a change in all four sites, never a cleanup here.

## What goes here and what does not

A rule goes in `base.css` when at least two sites want it and none wants it different. The
moment one site needs a different value it becomes a CSS custom property here (like
`--row-cols`, `--stats-cols`) and a one-line override there. Data shapes, renderers, routes,
copy and every domain widget (uisce's health mark and towns table, esb's repeat-fault tag,
lifts' notice text) stay per site. The README carries the full inventory.
