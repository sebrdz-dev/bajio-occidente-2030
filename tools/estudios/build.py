"""Write one page per study: /estudios/<id>/ and /<lang>/estudios/<id>/.

Why: search engines index pages, not cards. The library (/documentos/) shows
every study on one page, so a search for one study finds only a title. Each
study page gives that study its own address, title, description and
structured data (schema.org Report).

The pages use ONLY the text that is already approved and published in the
library cards: type, title, summary, tags, open extract, citation and edition
line. This script adds no claims. Run it after tools/i18n/build.py, because it
reads the built /en/, /de/ and /ja/ library pages:

    python3 -I tools/llms/build.py      # updates the library JSON-LD
    python3 -I tools/i18n/build.py      # copies it to /en/, /de/ and /ja/
    python3 -I tools/estudios/build.py
    python3 -I tools/i18n/sitemap.py

The output is generated: do not edit it by hand.
"""
from __future__ import annotations
import html, json, os, re, shutil
from bs4 import BeautifulSoup, Comment
from urllib.parse import urljoin

SITE = "https://bajio-occidente.com"
LANGS = ["es", "en", "de", "ja"]
CODES = {"es": "es-MX", "en": "en", "de": "de", "ja": "ja"}
# The only new interface text. DE and JA need review by a native speaker.
UI = {
    "es": {"back": "← Biblioteca de estudios", "ext": "Extracto abierto"},
    "en": {"back": "← Library of studies", "ext": "Open extract"},
    "de": {"back": "← Studienbibliothek", "ext": "Offener Auszug"},
    "ja": {"back": "← 調査ライブラリー", "ext": "公開抜粋"},
}


def prefix(lang: str) -> str:
    return "/" if lang == "es" else f"/{lang}/"


def study_path(lang: str, sid: str) -> str:
    return f"{prefix(lang)}estudios/{sid}/"


def text(x: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def first(pat: str, body: str) -> str:
    m = re.search(pat, body, re.S)
    return m.group(1).strip() if m else ""


def cards(page: str) -> list[dict]:
    out = []
    for sid, body in re.findall(r'<article class="doc" id="([^"]+)">(.*?)</article>', page, re.S):
        out.append({
            "id": sid,
            "anchor": (re.findall(r'id="(soc-[0-9]+)"', body) or [sid])[0],
            "type": first(r'<span class="doc-tag">(.*?)</span>', body),
            "title": first(r"<h3>(.*?)</h3>", body),
            "summary": first(r"</h3>(?:\s*<p[^>]*doc-alt[^>]*>.*?</p>)*\s*<p>(.*?)</p>", body),
            "tags": first(r'(<div class="tags">.*?</div>)', body),
            "extract": first(r"(<ul>.*?</ul>)", body),
            "cite": first(r'(<p class="ext-lic">.*?</p>)', body),
            "meta": first(r'(<p class="doc-meta">.*?</p>)', body),
            "badge": first(r'(<span class="badge[^"]*">.*?</span>)', body),
            "button": text(first(r'<(?:button|a) class="doc-btn"[^>]*>(.*?)</(?:button|a)>', body)),
            "href": first(r'<a class="doc-btn" href="([^"]+)"', body),
            "requestable": 'data-doc="' in body,
            "paid": 'class="badge pay"' in body,
        })
    return out


def page(lang: str, tpl: str, c: dict, ids: list[str]) -> str:
    sid, url = c["id"], SITE + study_path(lang, c["id"])
    title_txt, summary_txt = text(c["title"]), text(c["summary"])
    lib = f"{prefix(lang)}documentos/"
    if c["requestable"]:
        cta = f'{lib}?solicitar={sid}#{sid}'
    else:  # the interactive diagram has only a Spanish page
        cta = c["href"] if c["href"].startswith("/") else "/documentos/" + c["href"].lstrip("./")
    version = first(r"\b(v\d+\.\d+)\b", c["meta"])
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Report", "@id": url + "#report", "name": title_txt, "description": summary_txt,
             "url": url, "inLanguage": CODES[lang], "version": version or None,
             "genre": text(c["type"]), "keywords": ", ".join(text(t) for t in re.findall(r'<span class="tag">(.*?)</span>', c["tags"])),
             "author": {"@type": "Organization", "name": "Bajío Ventures", "url": "https://bajioventures.com"},
             "publisher": {"@type": "Organization", "name": "Bajío Ventures", "url": "https://bajioventures.com"},
             "license": "https://creativecommons.org/licenses/by-nc/4.0/", "isAccessibleForFree": not c["paid"],
             "isPartOf": {"@type": "CollectionPage", "url": SITE + lib}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "BAJÍO-OCCIDENTE 2030", "item": SITE + prefix(lang)},
                {"@type": "ListItem", "position": 2, "name": text(UI[lang]["back"].lstrip("← ")), "item": SITE + lib},
                {"@type": "ListItem", "position": 3, "name": title_txt, "item": url}]},
        ],
    }
    ld["@graph"][0] = {k: v for k, v in ld["@graph"][0].items() if v is not None}
    alts = "\n".join(f'<link href="{SITE}{study_path(l, sid)}" hreflang="{CODES[l]}" rel="alternate"/>' for l in LANGS)
    alts += f'\n<link href="{SITE}{study_path("es", sid)}" hreflang="x-default" rel="alternate"/>'
    esc = html.escape
    head = (f'<meta content="{esc(summary_txt)}" name="description"/>\n'
            f'<link href="{url}" rel="canonical"/>\n'
            f'<title>{esc(title_txt)} | BAJÍO-OCCIDENTE 2030</title>\n{alts}\n'
            f'<meta content="article" property="og:type"/>\n'
            f'<meta content="{esc(title_txt)}" property="og:title"/>\n'
            f'<meta content="{esc(summary_txt)}" property="og:description"/>\n'
            f'<meta content="{url}" property="og:url"/>\n'
            f'<meta content="BAJÍO-OCCIDENTE 2030 · Bajío Ventures" property="og:site_name"/>\n'
            f'<meta content="summary" name="twitter:card"/>')
    main = f"""<main>
<section class="hero">
<div class="container">
<p style="margin-bottom:10px"><a href="{lib}#{c['anchor']}" style="color:var(--gold)">{UI[lang]['back']}</a></p>
<span class="kicker light">{c['type']}</span>
<h1>{c['title']}</h1>
<p style="color:#c4d1dd;max-width:64ch">{c['summary']}</p>
</div>
</section>
<section class="docs">
<div class="container" style="max-width:820px">
<article class="doc" id="{sid}"><span id="{c['anchor']}" class="anc"></span>
{c['tags']}
<h2 style="margin-top:14px">{UI[lang]['ext']}</h2>
{c['extract']}
{c['cite']}
{c['meta']}
<div class="doc-foot">{c['badge']}<a class="doc-btn" href="{cta}">{esc(c['button'])}</a></div>
</article>
</div>
</section>
{{LIC}}
</main>"""
    soup = BeautifulSoup(tpl, "html.parser")
    # Relative links of the library page are relative to /documentos/: make them absolute.
    for el in soup.find_all(True):
        for att in ("href", "src"):
            v = el.get(att)
            if v and not re.match(r"^(/|#|[a-z]+:)", v):
                el[att] = urljoin(SITE + lib, v).replace(SITE, "", 1)
    hd = soup.head
    for el in hd.find_all("meta", attrs={"name": "description"}) + hd.find_all("title") \
            + hd.find_all("link", rel=lambda r: r and ("canonical" in r or "alternate" in r)):
        el.decompose()
    for s in hd.find_all("script", attrs={"type": "application/ld+json"}):
        s.decompose()
    for cm in hd.find_all(string=lambda t: isinstance(t, Comment) and "ld:biblioteca" in t):
        cm.extract()
    hd.find("meta", attrs={"name": "theme-color"}).insert_after(BeautifulSoup("\n" + head + "\n", "html.parser"))
    ld_tag = soup.new_tag("script", type="application/ld+json")
    ld_tag.string = "\n" + json.dumps(ld, ensure_ascii=False, indent=1) + "\n"
    hd.append(ld_tag)
    # Language switch: point each language to the same study.
    for a in soup.select("nav.lang-switch a[hreflang]"):
        l = next(k for k, v in CODES.items() if v == a["hreflang"])
        a["href"] = study_path(l, sid)
    lic = soup.find("section", id="licencia")
    lic_html = str(lic) if lic else ""
    soup.find("main").replace_with(BeautifulSoup(main.replace("{LIC}", lic_html), "html.parser"))
    # No request dialog or Firebase here: the button opens the request in the library.
    gate = soup.find(id="gate")
    if gate:
        gate.decompose()
    footer = soup.find("footer")
    for el in list(footer.find_next_siblings()):
        el.decompose()
    for cm in soup.body.find_all(string=lambda t: isinstance(t, Comment) and "Firebase" in t):
        cm.extract()
    h = str(soup)
    return h


def main() -> None:
    built = {}
    for lang in LANGS:
        p = f"{prefix(lang).lstrip('/')}documentos/index.html"
        built[lang] = open(p, encoding="utf-8").read()
    es_ids = [c["id"] for c in cards(built["es"])]
    total = 0
    for lang in LANGS:
        root = f"{prefix(lang).lstrip('/')}estudios"
        cs = cards(built[lang])
        assert [c["id"] for c in cs] == es_ids, f"{lang}: the cards differ from the Spanish library"
        for c in cs:
            d = os.path.join(root, c["id"])
            os.makedirs(d, exist_ok=True)
            out = page(lang, built[lang], c, es_ids)
            assert "gate-title" not in out and "firebase" not in out.lower(), f"{lang}/{c['id']}: template strip failed"
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)
            total += 1
        # Remove pages of studies that left the library.
        for name in os.listdir(root):
            if os.path.isdir(os.path.join(root, name)) and name not in es_ids:
                shutil.rmtree(os.path.join(root, name))
    print(f"study pages: {total} ({len(es_ids)} studies x {len(LANGS)} languages)")


if __name__ == "__main__":
    main()
