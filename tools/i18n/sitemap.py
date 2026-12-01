"""Write sitemap.xml with every page and its language versions (hreflang)."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import PAGES, LANGS

SITE = "https://bajio-occidente.com"
DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-11-29"
langs = [l for l in LANGS if os.path.exists(f"tools/i18n/{l}.json")]
codes = {"es": "es-MX", "en": "en", "de": "de", "ja": "ja"}
rows = []
for path in PAGES.values():
    versions = [("es", path)] + [(l, f"/{l}{path}") for l in langs]
    alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{codes[l]}" href="{SITE}{p}"/>' for l, p in versions)
    alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{path}"/>'
    for l, p in versions:
        rows.append(f"  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{DATE}</lastmod>{alts}\n  </url>")
# One page per study (tools/estudios/build.py), in every language.
for sid in sorted(d for d in os.listdir("estudios") if os.path.isdir(os.path.join("estudios", d))):
    path = f"/estudios/{sid}/"
    versions = [("es", path)] + [(l, f"/{l}{path}") for l in langs if os.path.exists(f"{l}{path}index.html")]
    alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{codes[l]}" href="{SITE}{p}"/>' for l, p in versions)
    alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{path}"/>'
    for l, p in versions:
        rows.append(f"  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{DATE}</lastmod>{alts}\n  </url>")
rows.append(f"  <url>\n    <loc>{SITE}/indicadores/</loc>\n    <lastmod>2026-11-24</lastmod>\n  </url>")
rows.append(f"  <url>\n    <loc>{SITE}/aviso-de-privacidad/</loc>\n    <lastmod>2026-11-30</lastmod>\n  </url>")
rows.append(f"  <url>\n    <loc>{SITE}/documentos/licencias/</loc>\n    <lastmod>2026-11-30</lastmod>\n  </url>")
xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
       + "\n".join(rows) + "\n</urlset>\n")
open("sitemap.xml", "w", encoding="utf-8").write(xml)
print(f"sitemap.xml: {len(rows)} URLs, languages es + {langs}")
