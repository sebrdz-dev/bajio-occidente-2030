"""Build /en/, /de/ and /ja/ pages from the Spanish pages and tools/i18n/<lang>.json.

Usage: python3 -I tools/i18n/build.py [en de ja]
Run it again after any change to a Spanish page: extract.py, translate the new
or changed segments, then build.py. Never edit the generated pages by hand.
"""
from __future__ import annotations
import json, os, sys
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.dirname(__file__))
from common import PAGES, LANGS, load, segment_roots, attr_targets, root_attr_targets

SITE = "https://bajio-occidente.com"
TRANSLATED = set(PAGES.values())
HTML_LANG = {"en": "en", "de": "de", "ja": "ja"}
PREVAILS = {
    "en": "This is a translation. If it differs from the Spanish version, the Spanish version prevails.",
    "de": "Dies ist eine Übersetzung. Bei Abweichungen von der spanischen Fassung ist die spanische Fassung maßgeblich.",
    "ja": "本ページは翻訳です。スペイン語版と内容が異なる場合は、スペイン語版が優先します。",
}
SKIP_SCHEMES = ("http:", "https:", "mailto:", "tel:", "data:", "javascript:")


def map_url(url: str, page_path: str, lang: str) -> str:
    if not url or url.startswith("#") or url.startswith(SKIP_SCHEMES):
        if url.startswith(SITE):
            parts = urlsplit(url)
            if parts.path in TRANSLATED:
                return SITE + "/" + lang + parts.path + (("#" + parts.fragment) if parts.fragment else "")
        return url
    if url.startswith("/"):
        return url  # root-relative links (language switcher, analytics) are already right
    abs_ = urlsplit(urljoin("https://x" + page_path, url))
    path = abs_.path
    if path in TRANSLATED:
        path = "/" + lang + path
    out = path
    if abs_.query:
        out += "?" + abs_.query
    if abs_.fragment:
        out += "#" + abs_.fragment
    return out


def build(lang: str) -> list[str]:
    tr = json.load(open(f"tools/i18n/{lang}.json", encoding="utf-8"))
    written = []
    for src, page_path in PAGES.items():
        soup = load(src)
        roots = segment_roots(soup)
        targets = attr_targets(soup, roots)
        root_attrs = root_attr_targets(roots)
        for i, r in enumerate(roots):
            frag = BeautifulSoup(tr[f"{src}#s{i}"], "html.parser")
            r.clear()
            for node in list(frag.contents):
                r.append(node)
        for j, (el, a) in enumerate(targets):
            el[a] = tr[f"{src}#a{j}:{a}"]
        for i, r, a in root_attrs:
            r[a] = tr[f"{src}#r{i}:{a}"]
        soup.html["lang"] = HTML_LANG[lang]
        for el in soup.find_all(True):
            for a in ("href", "src", "action"):
                if el.has_attr(a) and not (el.name == "link" and el.get("rel") == ["alternate"]):
                    el[a] = map_url(el[a], page_path, lang)
            # srcset holds several "URL width" pairs: map each URL the same way,
            # or the translated pages ask for /en/assets/... and get 404.
            for a in ("srcset", "imagesrcset"):
                if el.has_attr(a):
                    el[a] = ", ".join(
                        " ".join([map_url(p.split()[0], page_path, lang)] + p.split()[1:])
                        for p in el[a].split(",") if p.strip())
            if el.name == "meta" and el.get("property") in ("og:url", "og:image"):
                el["content"] = map_url(el["content"], page_path, lang)
        for sw in soup.select(".lang-switch a"):
            if sw.get("lang") == lang:
                sw["aria-current"] = "true"
            elif sw.has_attr("aria-current"):
                del sw["aria-current"]
        if src.endswith("terminos/index.html"):
            meta = soup.select_one(".hero .meta")
            note = soup.new_tag("p", attrs={"class": "meta"})
            note.string = PREVAILS[lang]
            meta.insert_after(note)
        out = os.path.join(lang, src)
        os.makedirs(os.path.dirname(out) or lang, exist_ok=True)
        html = str(soup)
        if not html.lstrip().lower().startswith("<!doctype"):
            html = "<!doctype html>\n" + html
        open(out, "w", encoding="utf-8").write(html)
        written.append(out)
    return written


def stamp_scripts() -> None:
    """Add ?v=<content hash> to the library script tag, so browsers fetch
    the new copy after each change (the translated pages copy the tag)."""
    import hashlib, re
    js = "documentos/biblioteca.js"
    v = hashlib.sha256(open(js, "rb").read()).hexdigest()[:10]
    page = "documentos/index.html"
    h = open(page, encoding="utf-8").read()
    h2 = re.sub(r'src="biblioteca\.js(\?v=[0-9a-f]+)?"', f'src="biblioteca.js?v={v}"', h)
    if h2 != h:
        open(page, "w", encoding="utf-8").write(h2)
    print(f"{js}: v={v}")


if __name__ == "__main__":
    stamp_scripts()
    for lang in (sys.argv[1:] or LANGS):
        if not os.path.exists(f"tools/i18n/{lang}.json"):
            print(f"skip {lang}: no tools/i18n/{lang}.json"); continue
        print(lang, build(lang))
