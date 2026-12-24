"""Build the demo pages into demo/out/: `python3 demo/build.py`, then open index.html or privacy.html."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import statusui  # noqa: E402

out = ROOT / "demo" / "out"
out.mkdir(exist_ok=True)
(out / "index.html").write_text(
    statusui.assemble((ROOT / "demo" / "demo.html").read_text(encoding="utf-8")),
    encoding="utf-8",
)
(out / "privacy.html").write_text(
    statusui.privacy_page(
        {
            "SITE-NAME": "Demo status",
            "SITE-CSS": "",
            "CANONICAL": "https://example.org/privacy.html",
            "BEACON": statusui.beacon(""),
            "SUMMARY": "The outages it shows are made up.",
            "UPDATED": "1 August 2026",
            "VISIT": "  <li>Links out are plain links.</li>",
            "DATA": "<h2>The outage data</h2>\n<p>There isn't any. This is the demo.</p>",
            "CHANGES": "  <li>1 August 2026. First version.</li>",
            "FOOTER": statusui.footer_line("https://github.com/baz8080/statusui", "not affiliated with anyone."),
        }
    ),
    encoding="utf-8",
)
print(out / "index.html")
print(out / "privacy.html")
