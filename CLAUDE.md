# statusui

<!-- house-style:begin - managed by baz8080/baz8080-house-style; change it there, not here -->
@.house/CLAUDE.md
<!-- house-style:end -->

The design layer shared by three status sites, uisce, esb and lifts, and by rail-delays,
checked out beside this repo at `../uisce`, `../esb`, `../lifts`, `../rail-delays`. Each site
installs this repo as a **uv git dependency pinned in its `uv.lock`**, and inlines `base.css`
and `ui.js` into its pages at build via `statusui.assemble()`. A change here reaches a site
only when its pin moves; `./rollout.sh` moves all four pins in one command.

## To ship a change

1. Edit `src/statusui/*`. `uv run python -m unittest discover -s tests -t .`;
   `uv run python demo/build.py` and look at `demo/out/index.html` (light, dark, 375px).
   CI runs both on every push, with node installed so the mirror tests cannot skip —
   but only looking at the page catches a change that renders wrong rather than throws.
2. Commit and push here.
3. `./rollout.sh` — bumps each site's `uv.lock`, runs its tests, pushes a `bump-statusui`
   branch and opens the PR. Merge the four PRs.
4. If a site needed anything beyond the pin bump, that was a site change and belongs in that
   site's own `site.css` or inline block, not here.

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

## Writing conventions

Never hard-wrap prose in commit messages or PR descriptions: each paragraph is one line, and
the renderer does the wrapping. Line breaks only between paragraphs or list items.

**Comment sparingly.** Say **why**, not what - never a paraphrase of the line below, a heading
for an obviously-named block, or an explanation of a standard flag. Do not restate a design
decision at each site that follows it: state it once, in `README.md`, this file or the PR, and
let the code stand.

A comment earns its place only when it records something the reader cannot see: a consumer's
constraint, the ES5 or 3.11 floor biting a line that would otherwise read as clumsy, a
measurement, or a trap that would otherwise be refactored away - the `!important` on
`[hidden]` is the kind of line that has to say why it is there.

One line where one will do; if the reasoning needs a paragraph it belongs in the commit message
or the PR, not above the line. No docstring or JSDoc block on a test whose name already says
what it asserts. This covers CI YAML and CSS as much as Python and JS.

**Names say what a thing is.** No one-letter names outside a one-line callback, a comprehension
or an `i`/`j` counter. `scripts/style_check.py` refuses them on the lines a branch adds or
changes, in CI and from the edit hook, so touching a line means naming it properly. Public
names (the JS globals, CSS classes, `statusui.*` and its keyword arguments) are the sites'
API: renaming one is a change in all four sites, never a cleanup here.

## Punctuation

**No em dashes.** Not in the CSS or JS comments, the demo, `README.md`, commit messages, PR
bodies, issue bodies or the replies in a session. The house dash is a spaced hyphen - like this
one. Where a sentence reads better without one, write it out: "which is", "because", a colon, or
two sentences. En dashes go the same way outside a numeric range.

This binds new prose. It is not a licence for a bulk rewrite: as of 2026-08-29 this repo carries
29 em dashes and 2 en dashes across 6 files. Fix them on lines you are already editing.

## What goes here and what does not

A rule goes in `base.css` when at least two sites want it and none wants it different. The
moment one site needs a different value it becomes a CSS custom property here (like
`--row-cols`, `--stats-cols`) and a one-line override there. Data shapes, renderers, routes,
copy and every domain widget (uisce's health mark and towns table, esb's repeat-fault tag,
lifts' notice text) stay per site. The README carries the full inventory.
