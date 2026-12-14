#!/usr/bin/env bash
# Verification gate: run before every commit.
#
# Usage: scripts/test.sh [-u] [-h]
#
#   -u  accept the regenerated pages instead of failing when they were stale
#   -h  show this help
#
# Rebuilds site/index.html and site/en/index.html from page.html and
# texts.json, fails if the committed pages were stale, and fails if a page
# contains an email address (contact goes through the form only), or lacks
# what search engines read (canonical, hreflang, share image, structured data).
# robots.txt, sitemap.xml, llms.txt and llms-full.txt are generated too.
# Needs Python 3 only.
set -euo pipefail

update=0
while getopts "uh" opt; do
  case "$opt" in
    u) update=1 ;;
    h) sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) exit 2 ;;
  esac
done

cd "$(dirname "$0")/.."

generated="site/index.html site/en/index.html site/robots.txt site/sitemap.xml site/llms.txt site/llms-full.txt"
# shellcheck disable=SC2086
before="$(cat $generated 2>/dev/null | sha256sum)"
python3 build.py
# shellcheck disable=SC2086
after="$(cat $generated | sha256sum)"
if [ "$update" -eq 0 ] && [ "$before" != "$after" ]; then
  echo "site/ was stale and has been rebuilt: review and commit it." >&2
  exit 1
fi

if grep -rqE 'mailto:|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(it|net|com|org|io|app|cc|dev|cloud)\b' site --include=*.html; then
  echo "email address found in the pages" >&2
  exit 1
fi

# What search engines and assistants read: the structured data must be valid JSON,
# each page must name itself and its twin, and the share images must be there.
python3 - <<'PY'
import json, re, sys
from pathlib import Path
for page, lang in (("site/index.html", "it"), ("site/en/index.html", "en")):
    text = Path(page).read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S).group(1))
    kinds = {node["@type"] for node in data["@graph"]}
    missing = {"Organization", "WebSite", "SoftwareApplication", "FAQPage"} - kinds
    for needed in ('rel="canonical"', 'hreflang="it"', 'hreflang="en"', 'hreflang="x-default"', 'property="og:image"'):
        if needed not in text:
            sys.exit(f"{page}: {needed} is missing")
    if missing:
        sys.exit(f"{page}: structured data without {missing}")
    if not Path(f"site/assets/og-{lang}.png").is_file():
        sys.exit(f"site/assets/og-{lang}.png is missing: scripts/og.py makes it")
PY

echo "OK"
