#!/usr/bin/env python3
"""Make the share images (Open Graph, 1200x630) of the two pages.

Usage: scripts/og.py [-n] [-h]

  -n  dry run: says what it would write, writes nothing
  -h  show this help

Writes site/assets/og-it.png and site/assets/og-en.png: the mark, the name,
the first headline of texts.json and the sample plan of that language.
Run it again when the headline or the sample plan changes.

Configuration, from the environment:
  CHROME  the browser that takes the pictures (default google-chrome-stable)

Needs Python 3 and a Chrome that runs headless.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ASSETS = HERE / "site" / "assets"
CHROME = os.environ.get("CHROME", "google-chrome-stable")
SIZE = (1200, 630)

PAGE = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'IBM Plex Sans'; src: url('{fonts}/ibm-plex-sans-latin-var.woff2') format('woff2'); font-weight: 100 700; }}
* {{ box-sizing: border-box; margin: 0; }}
body {{ width: {w}px; height: {h}px; display: grid; grid-template-columns: 1fr 520px; gap: 48px; align-items: center; padding: 64px;
  background: #0b1017; color: #e3e8ef; font-family: 'IBM Plex Sans', sans-serif; overflow: hidden; }}
.brand {{ display: flex; align-items: center; gap: 16px; font-size: 40px; font-weight: 600; }}
.brand svg rect {{ fill: #1d4ed8; }} .brand svg path {{ stroke: #fff; }}
h1 {{ margin-top: 44px; font-size: 62px; line-height: 1.08; font-weight: 600; letter-spacing: -0.01em; }}
h1 em {{ display: block; font-style: normal; color: #7aa5ff; }}
p {{ margin-top: 28px; font-size: 26px; color: #93a0b2; }}
.card {{ height: 502px; padding: 20px; border-radius: 16px; background: #fff; display: grid; place-items: center; }}
.card img {{ max-width: 100%; max-height: 462px; }}
</style></head><body>
<div>
  <div class="brand"><svg viewBox="0 0 32 32" width="64" height="64"><rect width="32" height="32" rx="7"/><path d="M8 24V8h16v16h-6" fill="none" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/><path d="M8 24h4a6 6 0 0 0 6-6" fill="none" stroke-width="1.6" stroke-linecap="round"/></svg>TAD</div>
  <h1>{claim}</h1>
  <p>{eyebrow}</p>
</div>
<div class="card"><img src="{diagram}" alt=""></div>
</body></html>"""


def main() -> None:
    if "-h" in sys.argv[1:]:
        print(__doc__.strip())
        return
    dry = "-n" in sys.argv[1:]
    texts = json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    for lang in ("it", "en"):
        target = ASSETS / f"og-{lang}.png"
        print(("would write " if dry else "wrote ") + str(target.relative_to(HERE)))
        if dry:
            continue
        html = PAGE.format(
            lang=lang, w=SIZE[0], h=SIZE[1], fonts=(ASSETS / "fonts").as_uri(), claim=texts[lang]["claims"][0],
            eyebrow=texts[lang]["eyebrow"], diagram=(ASSETS / f"plan-{lang}.svg").as_uri(),
        )
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "og.html"
            page.write_text(html, encoding="utf-8")
            subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files",
                 f"--window-size={SIZE[0]},{SIZE[1]}", f"--screenshot={target}", page.as_uri()],
                check=True, capture_output=True, timeout=120,
            )


if __name__ == "__main__":
    main()
