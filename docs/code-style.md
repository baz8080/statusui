# Code style: statusui

Adds to `.house/style/`. Everything there applies.

## Owner's rules

- **Owner's rule, javascript "Rules particular to JavaScript" (`const` by default, `let` when the
  value changes, never `var`):** `src/statusui/ui.js`, `caption.js` and `freshness.js` are written
  in ES5 syntax: `var` and `function`, no arrows, no template literals, no `const` or `let`. The
  redeclaration guard in `tests/test_ui.py` sees only `var` and `function` names, and every global
  the bundle declares must be one it can see. The details are in CLAUDE.md, under Constraints.
- **Owner's rule, general "Changing existing code" (fix the lines a change touches that break
  general 1):** a public name keeps its name even on a touched line. The JS globals, CSS classes,
  `statusui.*` and its keyword arguments are the sites' API (CLAUDE.md, Writing and names), so
  renaming one is its own change, made in all four sites.

## Shared helpers

- Escaping: `esc` in `ui.js` for script, `html.escape` in Python.
- Colours and grid columns: the custom properties on `:root` in `base.css` (`--ink`, `--muted`,
  `--good` to `--severe`, `--row-cols`, `--stats-cols` and the rest), with their dark values
  below them. A site that needs a different value overrides the property, it does not add a rule.
- The README's "What is shared and what is not" is the full inventory of what the package offers.

## Comments here

The comments that earn their place in this repo are usually a consumer's constraint, the ES5 or
3.11 floor biting a line that would otherwise read as clumsy, or a trap like the `!important` on
`[hidden]` in `base.css`.

## What the style check misses

`scripts/style_check.py` reads `.py` and `.js` files only, line by line for JS. It does not see:

- CSS, HTML (including `demo/demo.html`) or YAML;
- in JS: parameters of a function whose `{` is not the last thing on its line, parameter lists
  over several lines, declarators after the first line of a multi-line `var`, destructured names,
  and a person and a date in a `/* */` comment;
- in Python: the variable of a comprehension that spans lines, and `lambda` parameters;
- two-letter codes, which general 1 also forbids.

It is stricter than general 1 in one place: it refuses `k` as a loop counter.
