"""Refuse one-letter names, and comments that name a person and a date, on changed lines only.

    uv run python scripts/style_check.py [--base REV] [FILE ...]

Exit 0 clean, 1 with findings, 2 when it could not look. Only lines the branch adds or
changes are judged, so existing code never fails it; a renamed line is a changed line.
"""

from __future__ import annotations

import argparse
import ast
import io
import os
import re
import subprocess
import sys
import tokenize

ALLOWED = {"i", "j", "_"}
SUFFIXES = (".py", ".js")

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
_DATE = r"(?:\d{4}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4})"
_WHO = r"(?:@[A-Za-z][\w-]+|\b(?:by|per|from|asked|requested|said)\s+[A-Z][a-z]+)"
_PERSON_DATE = re.compile(rf"(?=.*{_DATE})(?=.*{_WHO})")
_JS_STRING = re.compile(r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`""")
_JS_REGEX_LITERAL = re.compile(r"(?<=[(,=:!&|?{};])\s*/(?:[^/\\\n]|\\.)+/[a-z]*")
_JS_DECLARATION = re.compile(r"\b(?:var|let|const)\s+([^;]*)")
_JS_NAMES = (
    re.compile(r"\bcatch\s*\(\s*([A-Za-z$_][\w$]*)"),
    re.compile(r"\bfor\s*\(\s*(?:var|let|const)\s+([A-Za-z$_][\w$]*)\s+(?:in|of)\b"),
)
_JS_PARAMS = re.compile(r"\bfunction\b\s*[\w$]*\s*\(([^)]*)\)\s*\{\s*$")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def default_base():
    candidates = [ref for ref in ("main", "origin/main") if _exists(ref)]
    if not candidates:
        raise LookupError("no main or origin/main to diff against")
    newest = max(candidates, key=lambda ref: int(git("log", "-1", "--format=%ct", ref)))
    return git("merge-base", newest, "HEAD").strip()


def _exists(ref):
    return (
        subprocess.run(["git", "rev-parse", "--verify", "-q", ref], capture_output=True).returncode
        == 0
    )


def changed_lines(base, files=()):
    """{path: {line numbers added or changed}}, untracked files counted whole."""
    diff = git("diff", "-U0", base, "--", *(files or [f"*{s}" for s in SUFFIXES]))
    changed, path = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif path and (hunk := _HUNK.match(line)):
            start, count = int(hunk.group(1)), int(hunk.group(2) or 1)
            changed.setdefault(path, set()).update(range(start, start + count))
    untracked = git("ls-files", "--others", "--exclude-standard", "--", *files).split("\n")
    for path in filter(None, untracked):
        if path.endswith(SUFFIXES):
            with open(path, encoding="utf-8") as handle:
                changed[path] = set(range(1, sum(1 for _ in handle) + 1))
    return {path: lines for path, lines in changed.items() if path.endswith(SUFFIXES)}


def _short(name):
    return len(name) == 1 and name not in ALLOWED


def python_findings(source):
    """[(line, message)] over the whole file; the caller keeps the changed lines."""
    found = []
    tree = ast.parse(source)
    in_comprehension = {
        id(node)
        for comp in ast.walk(tree)
        if isinstance(comp, ast.comprehension)
        for node in ast.walk(comp.target)
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            if _short(node.id) and id(node) not in in_comprehension:
                found.append((node.lineno, f"one-letter name `{node.id}`"))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = node.args
            for arg in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]:
                if _short(arg.arg):
                    found.append((arg.lineno, f"one-letter parameter `{arg.arg}`"))
        elif isinstance(node, ast.ExceptHandler) and node.name and _short(node.name):
            found.append((node.lineno, f"one-letter exception name `{node.name}`"))
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT and _PERSON_DATE.search(token.string):
            found.append(
                (token.start[0], "comment names a person and a date; that belongs in the commit")
            )
    return found


def js_findings(source):
    found = []
    for number, line in enumerate(source.splitlines(), 1):
        code, _, comment = _JS_STRING.sub('""', line).partition("//")
        code = _JS_REGEX_LITERAL.sub(" /re/", code)
        names = [match.group(1) for pattern in _JS_NAMES for match in pattern.finditer(code)]
        for declaration in _JS_DECLARATION.finditer(code):
            names += [part.split("=")[0].strip() for part in _split_declarators(declaration[1])]
        if params := _JS_PARAMS.search(code):
            names += [part.strip() for part in params.group(1).split(",")]
        for name in names:
            if _short(name):
                found.append((number, f"one-letter name `{name}`"))
        if comment and _PERSON_DATE.search(comment):
            found.append((number, "comment names a person and a date; that belongs in the commit"))
    return found


def _split_declarators(text):
    parts, depth, start = [], 0, 0
    for index, char in enumerate(text):
        depth += char in "([{"
        depth -= char in ")]}"
        if char == "," and depth == 0:
            parts.append(text[start:index])
            start = index + 1
    return parts + [text[start:]]


def check(changed):
    report = []
    for path, lines in sorted(changed.items()):
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
        findings = python_findings(source) if path.endswith(".py") else js_findings(source)
        report += [
            f"{path}:{line}: {message}" for line, message in sorted(set(findings)) if line in lines
        ]
    return report


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--base",
        help="rev to diff against; CI passes HEAD^1, the merge's first parent. Default:"
        " the merge-base with the newer of main and origin/main",
    )
    parser.add_argument("files", nargs="*", help="limit the check to these files")
    args = parser.parse_args(argv)
    try:
        base = args.base or default_base()
        report = check(changed_lines(base, [os.path.relpath(path) for path in args.files]))
    except (subprocess.CalledProcessError, LookupError, OSError, SyntaxError) as error:
        print(f"style check could not look: {error}", file=sys.stderr)
        return 2
    if report:
        print("\n".join(report), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
