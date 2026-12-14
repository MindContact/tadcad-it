#!/usr/bin/env python3
"""Make the images of the "what you get" section from real output of the app.

Usage: TAD_EMAIL=… TAD_PASSWORD=… scripts/shots.py [-n] [-h]

  -n  dry run: asks the app and says what it would write, writes nothing
  -h  show this help

For each language the sample text of texts.json (`code`) is sent to a running
TAD API, signed in as a development account, and these are written to
site/assets/:

  plan-<lang>.svg        the floor plan, as the app exports it
  shot-rooms-<lang>.png  lists of rooms and of doors and windows
  shot-items-<lang>.png  list of items
  shot-pdf-<lang>.png    first sheet of the document to print, with the title block

The account's workspace is given example firm data, a project is saved for the
time of the run and deleted at the end: use an account made for this, never a
real one.

Configuration, from the environment:

  TAD_API       address of the API (default http://localhost:4332)
  TAD_EMAIL     the development account
  TAD_PASSWORD  its password
  CHROME        the browser that takes the pictures (default google-chrome-stable)

Needs Python 3 with Pillow and a Chrome that runs headless.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent.parent
ASSETS = HERE / "site" / "assets"
API = os.environ.get("TAD_API", "http://localhost:4332").rstrip("/")
CHROME = os.environ.get("CHROME", "google-chrome-stable")
# An A4 landscape sheet less its margins, at 96 px per inch: what the app's print page uses.
SHEET_PX = (1047, 718)
# Pixels of image per pixel of page: sharp on dense screens without heavy files.
SCALE = 1.5

FIRM = {
    "it": {"name": "La tua impresa", "taxId": "P.IVA 00000000000", "address": "Via Esempio 1 · 00100 Città", "phone": "000 0000000", "email": "", "website": ""},
    "en": {"name": "Your firm", "taxId": "VAT 00000000000", "address": "1 Example Street · Town", "phone": "000 0000000", "email": "", "website": ""},
}
PROJECT = {
    "it": {"name": "Bilocale", "customer": "Committente d’esempio", "site": "Via Esempio 3"},
    "en": {"name": "One-bedroom flat", "customer": "Example customer", "site": "3 Example Road"},
}

def call(method: str, path: str, token: str | None = None, body: dict | None = None):
    request = urllib.request.Request(
        f"{API}{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"content-type": "application/json", **({"authorization": f"Bearer {token}"} if token else {})},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        return json.loads(raw) if raw and response.headers.get_content_type() == "application/json" else raw.decode()


def shoot(html: str, target: Path, size: tuple[int, int], trim: bool) -> None:
    """A picture of a page of HTML; with `trim`, cut to what is drawn plus a little air."""
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        shot = Path(tmp) / "shot.png"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--force-device-scale-factor={SCALE}",
             f"--window-size={size[0]},{size[1]}", f"--screenshot={shot}", page.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        image = Image.open(shot).convert("RGB")
        if trim:
            box = ImageChops.difference(image, Image.new("RGB", image.size, "#ffffff")).getbbox()
            if box:
                pad = round(12 * SCALE)
                image = image.crop((0, 0, image.width, min(image.height, box[3] + pad)))
        image.save(target, optimize=True)


def fragment(css: str, body: str, lang: str) -> str:
    """Part of one of the app's printable pages on a clean white sheet."""
    clean = ".bar { display: none !important; } html { background: #fff !important; } .sheet { margin: 0 !important; box-shadow: none !important; }"
    return f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>{css}{clean}</style></head><body>{body}</body></html>'


def main() -> None:
    if "-h" in sys.argv[1:]:
        print(__doc__.strip())
        return
    dry = "-n" in sys.argv[1:]
    email, password = os.environ.get("TAD_EMAIL"), os.environ.get("TAD_PASSWORD")
    if not email or not password:
        sys.exit("TAD_EMAIL and TAD_PASSWORD are needed: see -h.")
    texts = json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    token = call("POST", "/auth/login", body={"email": email, "password": password})["access_token"]

    for lang in ("it", "en"):
        source = texts[lang]["code"]
        call("PUT", "/company", token, FIRM[lang])
        project = call("POST", "/projects", token, {**PROJECT[lang], "source": source})
        try:
            printed = call("POST", "/design/print", token, {"source": source, "lang": lang, "projectId": project["id"]})["html"]
            plan = call("POST", "/design/export", token, {"source": source, "lang": lang, "view": "plan"})
        finally:
            call("DELETE", f"/projects/{project['id']}", token)
            call("DELETE", f"/projects/{project['id']}/forever", token)
        css = re.search(r"<style>(.*?)</style>", printed, re.S).group(1)
        sheets = re.findall(r'<section class="sheet.*?</section>', printed, re.S)
        # Rooms, openings, items: the tables of the second sheet, in that order.
        tables = re.findall(r'<table class="list">.*?</table>(?:<p class="note">.*?</p>)?', sheets[1], re.S)
        wide = f'<div style="width:{SHEET_PX[0]}px;padding:16px 16px 0">'
        shots = {
            "pdf": (fragment(css, sheets[0], lang), SHEET_PX, False),
            "rooms": (fragment(css, f"{wide}{''.join(tables[:2])}</div>", lang), (SHEET_PX[0] + 32, 1400), True),
            "items": (fragment(css, f"{wide}{tables[2]}</div>", lang), (SHEET_PX[0] + 32, 1400), True),
        }
        for name, (html, size, trim) in shots.items():
            target = ASSETS / f"shot-{name}-{lang}.png"
            print(("would write " if dry else "wrote ") + str(target.relative_to(HERE)))
            if not dry:
                shoot(html, target, size, trim)
        target = ASSETS / f"plan-{lang}.svg"
        print(("would write " if dry else "wrote ") + str(target.relative_to(HERE)))
        if not dry:
            target.write_text(plan, encoding="utf-8")


if __name__ == "__main__":
    main()
