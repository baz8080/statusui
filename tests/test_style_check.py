import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import style_check  # noqa: E402


def names(findings):
    return sorted(message.split("`")[1] for _, message in findings if "`" in message)


class TestPython(unittest.TestCase):
    def test_flags_assignments_parameters_and_exception_names(self):
        source = (
            "def f(a, items):\n    x = 1\n    try:\n"
            "        pass\n    except E as e:\n        pass\n"
        )
        self.assertEqual(names(style_check.python_findings(source)), ["a", "e", "x"])

    def test_allows_counters_comprehensions_and_lambdas(self):
        source = "for i in r:\n    pass\nys = [y for y in r]\nkey = lambda p: p.size\n_ = 1\n"
        self.assertEqual(style_check.python_findings(source), [])

    def test_flags_a_loop_statement_over_a_short_name(self):
        self.assertEqual(names(style_check.python_findings("for x in r:\n    pass\n")), ["x"])

    def test_flags_a_comment_naming_a_person_and_a_date(self):
        found = style_check.python_findings("total = 1  # per Barry, 2026-08-29\n")
        self.assertEqual([line for line, _ in found], [1])

    def test_a_string_that_looks_like_a_comment_is_fine(self):
        self.assertEqual(style_check.python_findings('note = "# per Barry, 2026-08-29"\n'), [])

    def test_a_date_alone_is_fine(self):
        self.assertEqual(style_check.python_findings("total = 1  # since 2026-08-29\n"), [])


class TestJs(unittest.TestCase):
    def test_flags_declarations_catch_and_for_in(self):
        source = "var a = 1, total = f(x, y), b;\ntry {} catch (e) {}\nfor (var k in o) {}\n"
        self.assertEqual(names(style_check.js_findings(source)), ["a", "b", "e", "k"])

    def test_flags_parameters_of_a_block_opening_at_line_end(self):
        self.assertEqual(names(style_check.js_findings("function esc(s) {\n")), ["s"])
        self.assertEqual(names(style_check.js_findings("el.on('x', function (e) {\n")), ["e"])

    def test_allows_a_one_line_callback_and_counters(self):
        source = "xs.map(function (x) { return x.id; });\nfor (var i = 0; i < n; i++) {}\n"
        self.assertEqual(style_check.js_findings(source), [])

    def test_ignores_names_inside_strings_and_comments(self):
        source = "var text = 'var a = 1';\n// var b = 2\n"
        self.assertEqual(style_check.js_findings(source), [])


class TestChangedLines(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, self.cwd)
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"]):
            self.git(*args)
        self.git("config", "user.name", "test")
        Path("app.py").write_text("x = 1\nok = 2\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True)

    def test_judges_only_changed_and_untracked_lines(self):
        Path("app.py").write_text("x = 1\nok = 2\ny = 3\n")
        Path("new.js").write_text("var z = 1;\n")
        report = style_check.check(style_check.changed_lines("main"))
        self.assertEqual(report, ["app.py:3: one-letter name `y`", "new.js:1: one-letter name `z`"])

    def test_exit_codes(self):
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))
        self.assertEqual(style_check.main(["--base", "main"]), 0)
        Path("app.py").write_text("x = 1\nok = 2\ny = 3\n")
        self.assertEqual(style_check.main(["--base", "main"]), 1)
        self.assertEqual(style_check.main(["--base", "no-such-rev"]), 2)
