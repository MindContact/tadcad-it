#!/usr/bin/env python3
"""Build the landing pages from page.html and texts.json.

Usage: python3 build.py

Writes site/index.html (Italian) and site/en/index.html
(English). Both are generated: edit page.html or texts.json and run this
again, never the output. Needs only the Python standard library.
"""

import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
SITE = HERE / "site"

# Line icons of the feature cards, drawn on a 24x24 grid.
ICONS = {
    "text": "M4 6h16M4 12h10M8 18h12",
    "tree": "M12 3v6M5 21v-6h14v6M12 9v6",
    "alert": "M12 4 3 20h18zM12 10v5M12 17.5v.5",
    "help": "M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17v.5M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18",
    "theme": "M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9",
    "file": "M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5",
    "send": "M4 12 20 4l-5 16-3.5-6.5zM11.5 13.5 20 4",
    "folder": "M3 7h6l2 2h10v10H3zM3 11h18",
}

# Where the site is published: every absolute address (canonical, share image, sitemap,
# llms.txt) starts here.
SITE_URL = "https://tadcad.it"
PAGES = {"it": f"{SITE_URL}/", "en": f"{SITE_URL}/en/"}
LOCALES = {"it": "it_IT", "en": "en_GB"}
# The day the promo video in site/assets was made, and how long it lasts: search engines ask for both.
VIDEO_DATE = "2026-12-15"
VIDEO_DURATION = "PT38S"
OWNER = {"@type": "Organization", "@id": "https://mindcontact.net/#organization", "name": "MindContact", "url": "https://mindcontact.net/"}


def plain(text: str) -> str:
    """Copy without its markup, for the places that take text only."""
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def schema(lang: str, texts: dict) -> str:
    """What the page is about, for search engines and assistants: no prices (they are copy on the page) and no ratings, there are none."""
    url = PAGES[lang]
    graph = [
        OWNER,
        {"@type": "WebSite", "@id": f"{SITE_URL}/#website", "url": f"{SITE_URL}/", "name": "TAD", "inLanguage": ["it", "en"], "publisher": {"@id": OWNER["@id"]}},
        {
            "@type": "SoftwareApplication",
            "@id": f"{SITE_URL}/#software",
            "name": "TAD",
            "url": url,
            "description": texts["about"],
            "applicationCategory": "DesignApplication",
            "applicationSubCategory": "Interior design CAD",
            "operatingSystem": "Web",
            "inLanguage": ["it", "en"],
            "image": f"{SITE_URL}/assets/og-{lang}.png",
            "featureList": [plain(title) for title, _ in texts["outputs"]],
            "publisher": {"@id": OWNER["@id"]},
        },
        {
            "@type": "VideoObject",
            "@id": f"{url}#video",
            "name": texts["video_label"],
            "description": texts["video_sub"],
            "thumbnailUrl": f"{SITE_URL}/assets/video-poster.jpg",
            "contentUrl": f"{SITE_URL}/assets/tad-promo.mp4",
            "uploadDate": VIDEO_DATE,
            "duration": VIDEO_DURATION,
            "inLanguage": "it",
        },
        {
            "@type": "FAQPage",
            "@id": f"{url}#faq",
            "inLanguage": lang,
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in texts["faq"]],
        },
    ]
    # "</" must not close the script element the data sits in.
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def llms(texts: dict, full: bool) -> str:
    """llms.txt (https://llmstxt.org): what TAD is, in plain text; the full one carries the whole page."""
    it, en = texts["it"], texts["en"]
    out = ["# TAD", "", f"> {it['about']}", "", plain(it["caution"]), ""]
    if full:
        for t in (it, en):
            out += [f"## {plain(t['outputs_h2'])}", ""] + [f"- {plain(a)}: {plain(b)}" for a, b in t["outputs"]] + [""]
            out += [f"## {plain(t['how_h2'])}", ""] + [f"{i}. {plain(a)}: {plain(b)}" for i, (a, b) in enumerate(t["steps"], 1)] + [""]
            out += [f"## {plain(t['features_h2'])}", ""]
            for _, title, items in t["groups"]:
                out += [f"### {plain(title)}", ""] + [f"- {plain(item)}" for item in items] + [""]
            out += [f"## {plain(t['plans_h2'])}", "", plain(t["plans_sub"]), ""]
            out += [f"- {p['name']}: {' '.join(x for x in (p['price'], p['per'], p['alt']) if x)}. {'; '.join(p['items'])}." for p in t["plans"]]
            out += ["", plain(t["plans_note"]), "", plain(t["plans_direct"]), ""]
            out += [f"## {plain(t['sign_h2'])}", "", plain(t["caution"]), ""]
            out += [f"## {t['faq_h2']}", ""]
            for q, a in t["faq"]:
                out += [f"### {q}", "", a, ""]
    else:
        out += ["## Pagine", "", f"- [TAD]({PAGES['it']}): {it['description']}", f"- [TAD, English]({PAGES['en']}): {en['description']}", ""]
        out += ["## Domande frequenti", ""] + [f"- {q} {a}" for q, a in it["faq"]] + [""]
        out += ["## Optional", "", f"- [Testo completo della pagina, in italiano e in inglese]({SITE_URL}/llms-full.txt)", ""]
    return "\n".join(out)


def sitemap() -> str:
    links = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{code}" href="{PAGES[lang]}"/>' for code, lang in (("it", "it"), ("en", "en"), ("x-default", "it")))
    urls = "".join(f"\n  <url>\n    <loc>{url}</loc>{links}\n  </url>" for url in PAGES.values())
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">{urls}\n</urlset>\n'


ROBOTS = f"""# Every page of this site is public and may be crawled, by search engines and
# AI assistants alike. Index for assistants: {SITE_URL}/llms.txt
User-agent: *
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
"""


# The pictures of the "what you get" list, in the order of `outputs` in texts.json.
# The plan comes from the app as SVG, the rest from scripts/shots.py.
OUTPUT_IMAGES = [
    "plan-{lang}.svg",
    "shot-rooms-{lang}.png",
    "shot-items-{lang}.png",
    "shot-pdf-{lang}.png",
]


def image_size(path: Path) -> tuple[int, int]:
    """Width and height of an SVG or PNG, read from the file: the page reserves the room before it loads."""
    if path.suffix == ".png":
        header = path.read_bytes()[16:24]
        return int.from_bytes(header[:4], "big"), int.from_bytes(header[4:], "big")
    size = re.search(r'<svg[^>]*\swidth="([\d.]+)"[^>]*\sheight="([\d.]+)"', path.read_text(encoding="utf-8"))
    return round(float(size.group(1))), round(float(size.group(2)))


def image_tag(name: str, base: str, index: int, alt: str) -> str:
    width, height = image_size(SITE / "assets" / name)
    # Only the first is shown at the start: the page script swaps them.
    hidden = "" if index == 0 else " hidden"
    return f'<img data-output-image="{index}" src="{base}assets/{name}" width="{width}" height="{height}" alt="{html.escape(alt)}" loading="lazy"{hidden}>'


# The words that open a line and the other words of the language, as the app's GET /language lists them.
HEADS = "progetto|project|muri|walls|piano|floor|stanza|room|porta|door|finestra|window|varco|opening|letto|bed|comodino|nightstand|armadio|wardrobe|divano|sofa|poltrona|armchair|tavolo|table|sedia|chair|scrivania|desk|libreria|bookcase|mobile|cabinet|tv|top|counter|fornelli|hob|lavello|sink|frigo|fridge|lavatrice|washer|lavabo|basin|wc|toilet|bidet|doccia|shower|vasca|bathtub|pianta|plant|tappeto|rug|arredo|item"
WORDS = "nord|n|north|est|e|east|sud|s|south|ovest|o|west|w|su|al|on|a|at|centro|center|centre|di|of|sposta|shift|ruota|rotate|rot|@|sx|left|dx|right|dentro|in|fuori|out|davanzale|sill"
TOKEN = re.compile(r'(#.*$)|("[^"]*")|(\S+)')


def highlight(code: str) -> str:
    """Colour the sample the way the editor does: by position in the line."""
    out = []
    for line in code.split("\n"):
        index = 0
        parts = []
        last = 0
        for m in TOKEN.finditer(line):
            parts.append(html.escape(line[last : m.start()]))
            last = m.end()
            text = html.escape(m.group(0))
            if m.group(1):
                parts.append(f'<span class="c">{text}</span>')
            elif m.group(2):
                parts.append(f'<span class="s">{text}</span>')
            else:
                if index == 0:
                    css = "k" if re.fullmatch(HEADS, m.group(0)) else ""
                elif re.fullmatch(WORDS, m.group(0)):
                    css = "t"
                else:
                    css = "n" if re.match(r"-?\d|h\d", m.group(0)) else ""
                parts.append(f'<span class="{css}">{text}</span>' if css else text)
                index += 1
        out.append("".join(parts))
    return "\n".join(out)


def render(template: str, lang: str, texts: dict) -> str:
    values = {k: v for k, v in texts.items() if isinstance(v, str)}
    values["name"] = "TAD"
    values["lang"] = lang
    values["base"] = "" if lang == "it" else "../"
    values["lang_switch"] = (
        '<strong>IT</strong><a href="en/" hreflang="en" lang="en">EN</a>'
        if lang == "it"
        else '<a href="../" hreflang="it" lang="it">IT</a><strong>EN</strong>'
    )
    values["code"] = highlight(texts["code"])
    # The headline is the first claim; the page script rotates the others in.
    values["h1"] = texts["claims"][0]
    values["claims"] = html.escape(json.dumps(texts["claims"], ensure_ascii=False))
    other = "en" if lang == "it" else "it"
    values["url"], values["url_it"], values["url_en"] = PAGES[lang], PAGES["it"], PAGES["en"]
    values["og_locale"], values["og_locale_other"] = LOCALES[lang], LOCALES[other]
    values["og_title"] = html.escape(plain(texts["claims"][0]))
    values["og_image"] = f"{SITE_URL}/assets/og-{lang}.png"
    # The plan of the sample text, in the hero: the page reserves its room.
    demo_width, demo_height = image_size(SITE / "assets" / f"plan-{lang}.svg")
    values["demo_width"], values["demo_height"] = str(demo_width), str(demo_height)
    values["schema"] = schema(lang, texts)
    values["faq"] = "\n".join(f"          <details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>" for q, a in texts["faq"])
    for key in ("eyebrow", "description", "demo_alt", "og_alt", "video_label"):
        values[key] = html.escape(texts[key])
    values["steps"] = "\n".join(
        f"          <li><b>{i}</b><h3>{title}</h3><p>{text}</p></li>"
        for i, (title, text) in enumerate(texts["steps"], 1)
    )
    # Each document of the list with its picture: real output of the app for the sample text.
    images = [image_tag(name.format(lang=lang), values["base"], index, texts["outputs"][index][0]) for index, name in enumerate(OUTPUT_IMAGES)]
    values["outputs"] = "\n".join(
        f'          <li><button type="button" data-output="{index}" aria-pressed="{"true" if index == 0 else "false"}">'
        f"<h3>{title}</h3><p>{text}</p></button></li>"
        for index, (title, text) in enumerate(texts["outputs"])
    )
    values["output_images"] = "\n".join(f"              {image}" for image in images)
    values["output_title"] = html.escape(texts["outputs"][0][0])
    # A group of features: an icon, a verb, and what it means in a few lines.
    values["groups"] = "\n".join(
        f'          <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[icon]}"/></svg>'
        f"<h3>{title}</h3><ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul></li>"
        for icon, title, items in texts["groups"]
    )
    # A plan: its name, what it costs, what it holds, and where its button goes (the app, or the contact form).
    # The plans that are bought (not the one asked by writing) are marked: they are not on sale while founder seats are left.
    values["plans"] = "\n".join(
        f'          <article class="plan-card{" main" if plan.get("main") else ""}"{" data-plan-sold" if plan["to"] == "signup" else ""}><p class="offer-tag">{plan["name"]}</p>'
        f'<h3>{plan["price"]}{" <small>" + plan["per"] + "</small>" if plan["per"] else ""}</h3><p>{plan["alt"]}</p>'
        "<ul>" + "".join(f"<li>{item}</li>" for item in plan["items"]) + "</ul>"
        '<p class="actions"><a class="button'
        + ("" if plan.get("main") else " ghost")
        + '" href="#contact"'
        + (' data-app-link data-app-path="signup"' if plan["to"] == "signup" else "")
        + f'>{plan["cta"]}</a></p>'
        # Shown by the page script in place of the button while the founders' offer has seats left.
        + (f'<p class="plan-wait" data-plan-wait hidden>{texts["plans_wait"]} <a href="#offer">{texts["plans_wait_link"]}</a>.</p>' if plan["to"] == "signup" else "")
        + "</article>"
        for plan in texts["plans"]
    )

    def fill(match: re.Match) -> str:
        return values[match.group(1)]  # A missing text must stop the build.

    return re.sub(r"\{\{(\w+)\}\}", fill, template)


def main() -> None:
    template = (HERE / "page.html").read_text(encoding="utf-8")
    texts = json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    for lang, target in (("it", SITE / "index.html"), ("en", SITE / "en" / "index.html")):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(template, lang, texts[lang]), encoding="utf-8")
        print(f"wrote {target.relative_to(HERE)}")
    for name, content in (("robots.txt", ROBOTS), ("sitemap.xml", sitemap()), ("llms.txt", llms(texts, False)), ("llms-full.txt", llms(texts, True))):
        (SITE / name).write_text(content, encoding="utf-8")
        print(f"wrote site/{name}")


if __name__ == "__main__":
    main()
