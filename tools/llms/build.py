"""Write /llms.txt and /llms-full.txt from the library pages (ES and EN).

llms.txt follows https://llmstxt.org: a short guide for AI assistants.
llms-full.txt adds the open extract of every study. Run after any change to
documentos/index.html (and after tools/i18n/build.py), then commit both files.
"""
from __future__ import annotations
import html, re

SITE = "https://bajio-occidente.com"


def text(x: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def cards(path: str) -> list[dict]:
    h = open(path, encoding="utf-8").read()
    out = []
    for cid, body in re.findall(r'<article class="doc" id="([^"]+)">(.*?)</article>', h, re.S):
        def first(pat):
            m = re.search(pat, body, re.S)
            return text(m.group(1)) if m else ""
        out.append({
            "id": cid,
            "anchor": (re.findall(r'id="(soc-[0-9]+)"', body) or [cid])[0],
            "type": first(r'<span class="doc-tag">(.*?)</span>'),
            "title": first(r"<h3>(.*?)</h3>"),
            "summary": first(r"</h3>(?:\s*<p[^>]*doc-alt[^>]*>.*?</p>)*\s*<p>(.*?)</p>"),
            "extract": [text(x) for x in re.findall(r"<li>(.*?)</li>", body, re.S)],
            "meta": first(r'<p class="doc-meta">(.*?)</p>'),
            "requestable": bool(re.search(r'data-doc="', body)),
            # Paid-only studies carry <span class="badge pay">: no free copy.
            "paid": 'class="badge pay"' in body,
        })
    return out


es = cards("documentos/index.html")
en = {c["id"]: c for c in cards("en/documentos/index.html")}

head = f"""# BAJÍO-OCCIDENTE 2030

> Regional initiative of Bajío Ventures (Guanajuato, Mexico) on energy, industry, talent and international cooperation in Aguascalientes, Guanajuato, Jalisco and Querétaro, with a forum in Guanajuato on 3 December 2026 and an open library of studies.

Languages: Spanish (source) at {SITE}/, English at {SITE}/en/, German at {SITE}/de/, Japanese at {SITE}/ja/. If a translation differs, the Spanish version prevails.

How to use this content:
- The extracts on this site are open under CC BY-NC 4.0. Cite as: Bajío Ventures (2026), *title*, version, {SITE}/documentos/
- Full documents are free for non-commercial use after sign-in at {SITE}/documentos/ (one request per study), except studies marked "paid access only".
- Commercial use, full datasets, updated data or API access: licences at {SITE}/documentos/licencias/ (Spanish) or contact@bajioinvest.com. Terms: {SITE}/documentos/terminos/
- Every figure in the studies states its source and status (confirmed, reported, estimated, missing). Missing is not zero. Not investment advice.
"""

lines = [head, "## Forum", f"- [BAJÍO-OCCIDENTE 2030 forum, 3 December 2026, Guanajuato]({SITE}/en/): programme, speakers, venue and registration ([Spanish]({SITE}/))", "",
         "## Library of studies", f"- [Library (English)]({SITE}/en/documentos/) · [Biblioteca (español)]({SITE}/documentos/)"]
for c in es:
    e = en.get(c["id"], {})
    lines.append(f"- [{e.get('title') or c['title']}]({SITE}/en/estudios/{c['id']}/): {e.get('summary') or c['summary']} (ES: {c['title']})")
lines += ["", "## Data", f"- [Water, energy and talent indicators for the four states]({SITE}/indicadores/) (Spanish)",
          "", "## Legal", f"- [Terms of use, licence and privacy notice of the library]({SITE}/en/documentos/terminos/)", f"- [Privacy notice of the forum and dinner, 2–3 December 2026 (Spanish)]({SITE}/aviso-de-privacidad/)", "",
          "## Optional", f"- [Full extracts of every study]({SITE}/llms-full.txt)", ""]
open("llms.txt", "w", encoding="utf-8").write("\n".join(lines))

full = [head, "## Studies (open extracts)", ""]
for c in es:
    e = en.get(c["id"], {})
    full += [f"### {e.get('title') or c['title']}", "",
             f"- Spanish title: {c['title']}", f"- Type: {e.get('type') or c['type']}",
             f"- Details: {e.get('meta') or c['meta']}", f"- Link: {SITE}/en/estudios/{c['id']}/ (Spanish: {SITE}/estudios/{c['id']}/)",
             f"- Full document: {('paid access only (MXN 7,500 + VAT); request at ' + SITE + '/documentos/licencias/') if c['paid'] else ('free for non-commercial use after sign-in at ' + SITE + '/documentos/') if c['requestable'] else ('open at ' + SITE + '/documentos/sankey/')}",
             "", e.get("summary") or c["summary"], ""]
    for x in (e.get("extract") or c["extract"]):
        full.append(f"- {x}")
    full += ["", ("Licence: extract under CC BY-NC 4.0; full document under a paid licence: " + SITE + "/documentos/licencias/") if c["paid"] else "Licence: CC BY-NC 4.0. Commercial use: contact@bajioinvest.com", ""]
open("llms-full.txt", "w", encoding="utf-8").write("\n".join(full))
print(f"llms.txt and llms-full.txt: {len(es)} studies")

# Structured data for the library page (schema.org CollectionPage + Report items).
import json
ld = {
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    "name": "Biblioteca de estudios · BAJÍO-OCCIDENTE 2030",
    "url": f"{SITE}/documentos/",
    "inLanguage": "es-MX",
    "isPartOf": {"@type": "WebSite", "name": "BAJÍO-OCCIDENTE 2030", "url": f"{SITE}/"},
    "publisher": {"@type": "Organization", "name": "Bajío Ventures", "url": "https://bajioventures.com"},
    "license": "https://creativecommons.org/licenses/by-nc/4.0/",
    "mainEntity": {"@type": "ItemList", "numberOfItems": len(es), "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "item": {
            "@type": "Report", "name": c["title"], "description": c["summary"],
            "url": f"{SITE}/estudios/{c['id']}/", "inLanguage": "es-MX",
            "author": {"@type": "Organization", "name": "Bajío Ventures"},
            "license": "https://creativecommons.org/licenses/by-nc/4.0/",
            "isAccessibleForFree": not c["paid"]}}
        for i, c in enumerate(es)]},
}
block = ("<!-- ld:biblioteca (generado por tools/llms/build.py; no editar) -->\n"
         '  <script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, indent=1)
         + "\n  </script>\n  <!-- /ld:biblioteca -->")
p = "documentos/index.html"
h = open(p, encoding="utf-8").read()
if "<!-- ld:biblioteca" in h:
    h = re.sub(r"<!-- ld:biblioteca.*?<!-- /ld:biblioteca -->", lambda m: block, h, flags=re.S)
else:
    h = h.replace("</head>", "  " + block + "\n</head>", 1)
open(p, "w", encoding="utf-8").write(h)
print("documentos/index.html: JSON-LD updated")

# Study list of the licences page (/documentos/licencias/): one link per
# requestable study, opening the request with commercial use preselected.
items = "\n".join(
    f'<li><a href="../?solicitar={c["id"]}&amp;uso=comercial#{c["id"]}">{html.escape(c["title"])}</a> '
    f'<span class="muted">· {html.escape(c["type"])} · '
    f'{"MXN 15,000" if "Producto de datos" in c["type"] else "MXN 7,500"} + IVA</span></li>'
    for c in es if c["requestable"])
p = "documentos/licencias/index.html"
h = open(p, encoding="utf-8").read()
h2 = re.sub(r'(<ul class="studies">\n).*?(\n</ul>)', lambda m: m.group(1) + items + m.group(2), h, flags=re.S)
if h2 != h:
    open(p, "w", encoding="utf-8").write(h2)
print(f"{p}: {items.count('<li>')} studies")
