import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

TAKE = Path(__file__).parents[1] / "scripts/take-statusui.sh"

PACKAGE = """[project]
name = "statusui"
version = "0.1.0"
requires-python = ">=3.11"
"""

SITE = """[project]
name = "site"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["statusui"]

[tool.uv.sources]
statusui = {{ git = "{url}" }}
"""


def run(folder, *command):
    result = subprocess.run(command, cwd=folder, env=ENV, capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(f"{command} failed:\n{result.stdout}{result.stderr}")
    return result.stdout.strip()


ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull,
    # nothing here needs a package index, so a lookup of one is a bug
    "UV_DEFAULT_INDEX": "http://127.0.0.1:9/simple",
}


def commit(folder, name, text):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    run(folder, "git", "add", name)
    run(folder, "git", "commit", "-q", "-m", f"Change {name}")
    return run(folder, "git", "rev-parse", "HEAD")


@unittest.skipUnless(shutil.which("uv"), "needs uv: https://docs.astral.sh/uv/")
class TakeStatusui(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)

        self.statusui = root / "statusui"
        run(root, "git", "init", "-q", "-b", "main", str(self.statusui))
        run(self.statusui, "git", "config", "uploadpack.allowFilter", "true")
        commit(self.statusui, "pyproject.toml", PACKAGE)
        self.old = commit(self.statusui, "src/base.css", "a {}\n")

        self.author = root / "author"
        run(root, "git", "init", "-q", "-b", "main", str(self.author))
        commit(self.author, "pyproject.toml", SITE.format(url=self.statusui.as_uri()))
        run(self.author, "uv", "lock", "-q")
        commit(self.author, "uv.lock", (self.author / "uv.lock").read_text())

        self.origin = root / "origin.git"
        run(root, "git", "clone", "-q", "--bare", str(self.author), str(self.origin))
        run(self.author, "git", "remote", "add", "origin", self.origin.as_uri())
        self.checkout = self.clone("checkout")

    def clone(self, name):
        folder = self.origin.parent / name
        run(self.origin.parent, "git", "clone", "-q", "--depth=1", self.origin.as_uri(), str(folder))
        return folder

    def take(self, check="true", checkout=None):
        return subprocess.run(
            [str(TAKE), check],
            cwd=checkout or self.checkout,
            env=ENV,
            capture_output=True,
            text=True,
        )

    def published_lock(self):
        return run(self.origin, "git", "show", "main:uv.lock")

    def test_a_changed_layer_moves_the_pin_on_main_and_in_the_checkout(self):
        new = commit(self.statusui, "src/base.css", "a { color: red }\n")
        result = self.take()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(new, self.published_lock())
        self.assertIn(new, (self.checkout / "uv.lock").read_text())
        message = run(self.origin, "git", "log", "-1", "--format=%B", "main")
        self.assertIn(f"Bump statusui to {new[:7]}", message)
        self.assertIn("Change src/base.css", message)

    def test_a_change_outside_src_leaves_the_pin(self):
        commit(self.statusui, "README.md", "words\n")
        before = run(self.origin, "git", "rev-parse", "main")
        result = self.take("false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(run(self.origin, "git", "rev-parse", "main"), before)

    def test_the_check_sees_the_new_pin(self):
        new = commit(self.statusui, "src/base.css", "a { color: red }\n")
        result = self.take(f"grep -q {new} uv.lock")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_failing_check_leaves_main_and_the_checkout_on_the_old_pin(self):
        commit(self.statusui, "src/base.css", "a { color: red }\n")
        result = self.take("false")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(self.old, self.published_lock())
        self.assertIn(self.old, (self.checkout / "uv.lock").read_text())
        self.assertEqual(run(self.checkout, "git", "status", "--porcelain"), "")

    def test_a_build_queued_before_the_pin_moved_takes_the_moved_pin(self):
        queued = self.clone("queued")
        new = commit(self.statusui, "src/base.css", "a { color: red }\n")
        self.assertEqual(self.take().returncode, 0)
        moved = run(self.origin, "git", "rev-parse", "main")
        result = self.take("false", queued)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(new, (queued / "uv.lock").read_text())
        self.assertEqual(run(self.origin, "git", "rev-parse", "main"), moved)

    def test_a_push_that_loses_a_race_leaves_the_checkout_on_the_old_pin(self):
        commit(self.statusui, "src/base.css", "a { color: red }\n")
        commit(self.author, "data.txt", "new\n")
        result = self.take(f"git -C {self.author} push -q origin main")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(self.old, (self.checkout / "uv.lock").read_text())
        self.assertIn(self.old, self.published_lock())

    def test_every_line_of_the_check_must_pass(self):
        commit(self.statusui, "src/base.css", "a { color: red }\n")
        self.assertNotEqual(self.take("false\ntrue").returncode, 0)
        self.assertIn(self.old, self.published_lock())

    def test_a_site_that_holds_its_statusui_stays_there(self):
        url = self.statusui.as_uri()
        held = SITE.format(url=url).replace(f'"{url}"', f'"{url}", rev = "{self.old}"')
        commit(self.author, "pyproject.toml", held)
        run(self.author, "uv", "lock", "-q")
        commit(self.author, "uv.lock", (self.author / "uv.lock").read_text())
        run(self.author, "git", "push", "-q", "origin", "main")
        commit(self.statusui, "src/base.css", "a { color: red }\n")
        result = self.take("false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("holds statusui", result.stdout)

    def test_a_lock_without_the_pin_is_an_error(self):
        (self.checkout / "uv.lock").write_text("version = 1\n")
        result = self.take()
        self.assertEqual(result.returncode, 1)
        self.assertIn("no statusui pin", result.stdout)


if __name__ == "__main__":
    unittest.main()
