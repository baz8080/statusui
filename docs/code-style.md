# Code style: statusui

Adds to `.house/style/`. Everything there applies.

## Owner's rules

- **Owner's rule, javascript "`const` by default, `let` when the value changes, never `var`":**
  `src/statusui/ui.js`, `caption.js` and `freshness.js` stay ES5 (`var`, `function`, no arrows or
  template literals). The reason is in CLAUDE.md, under Constraints.
- **Owner's rule, general "Changing existing code":** a public name keeps its name even on a
  touched line that breaks general 1. CLAUDE.md, under Writing and names, says which names are
  public and why.

## Shared helpers

- Escaping: `esc` in `ui.js` for script, `html.escape` in Python.
- Colours: the custom properties on `:root` in `base.css` (`--ink`, `--muted`, `--good` to
  `--severe` and the rest), with their dark values below them. `--row-cols` and `--stats-cols`
  there are defaults each site sets for itself.
- The README's "What is shared and what is not" is the full inventory.

## Comments here

The ES5 and 3.11 floors are the usual reason a line here needs a comment: they make some lines
read as clumsy, and the comment stops a tidy-up that would break a consumer.

## What the style check misses

`scripts/style_check.py` reads `.py` and `.js` files only, line by line for JS. It does not see:

- CSS, HTML (including `demo/demo.html`) or YAML;
- in JS: parameters of a function whose `{` is not the last thing on its line, parameter lists
  over several lines, declarators after the first line of a multi-line `var`, destructured names,
  and a person and a date in a `/* */` comment;
- in Python: the variable of a comprehension that spans lines, and `lambda` parameters;
- two-letter codes, which general 1 also forbids.

It is stricter than general 1 in one place: it refuses `k` as a loop counter.
