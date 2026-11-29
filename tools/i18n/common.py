"""Shared helpers for the language build (ES source -> EN/DE/JA pages)."""
from __future__ import annotations
import re
from bs4 import BeautifulSoup, NavigableString, Tag, Comment, Doctype

PAGES = {  # source file -> public path
    "index.html": "/",
    "documentos/index.html": "/documentos/",
    "documentos/terminos/index.html": "/documentos/terminos/",
}
LANGS = ["en", "de", "ja"]
INLINE = {"a", "b", "strong", "em", "i", "span", "br", "small", "sup", "sub",
          "code", "time", "abbr", "img", "svg", "path", "u", "mark", "s"}
SKIP = {"script", "style", "noscript", "svg"}
ATTRS = ["alt", "aria-label", "title", "placeholder", "data-title"]
LETTER = re.compile(r"[A-Za-zÁÉÍÓÚÑáéíóúñü]")


def load(path: str) -> BeautifulSoup:
    with open(path, encoding="utf-8") as f:
        return BeautifulSoup(f.read(), "html.parser")


def skipped(el: Tag) -> bool:
    """True if el or an ancestor must not be translated."""
    for a in [el, *el.parents]:
        if not isinstance(a, Tag):
            continue
        if a.name in SKIP:
            return True
        if a.get("translate") == "no":
            return True
        lang = a.get("lang")
        if lang and not lang.lower().startswith("es") and a.name != "html":
            return True
    return False


def segment_roots(soup: BeautifulSoup) -> list[Tag]:
    """Smallest elements whose content is text plus inline tags only."""
    roots, seen = [], set()
    for node in soup.find_all(string=True):
        if isinstance(node, (Comment, Doctype)) or not LETTER.search(node):
            continue
        el = node.parent
        if el is None or skipped(el):
            continue
        while (el.name in INLINE and el.parent is not None
               and el.parent.name not in ("body", "html", "head", "[document]")
               and all(isinstance(c, NavigableString) or (isinstance(c, Tag) and c.name in INLINE)
                       for c in el.parent.children)):
            el = el.parent
        if id(el) not in seen:
            seen.add(id(el))
            roots.append(el)
    return roots


def attr_targets(soup: BeautifulSoup, roots: list[Tag]):
    """(element, attribute) pairs outside segment roots, plus meta content."""
    inside = set()
    for r in roots:
        inside.add(id(r))
        inside.update(id(d) for d in r.find_all(True))
    out = []
    for el in soup.find_all(True):
        if id(el) in inside or skipped(el):
            continue
        for a in ATTRS:
            v = el.get(a)
            if isinstance(v, str) and LETTER.search(v):
                out.append((el, a))
        if el.name == "meta" and el.get("name") == "description" or \
           el.name == "meta" and el.get("property") in ("og:title", "og:description"):
            out.append((el, "content"))
        if el.get("data-ed"):
            out.append((el, "data-ed"))
    return out


def root_attr_targets(roots: list[Tag]):
    """Human-readable attributes on the segment roots themselves.

    decode_contents() of a root does not include the root's own attributes, so
    they get their own keys: <src>#r<root index>:<attribute>.
    """
    out = []
    for i, r in enumerate(roots):
        for a in ATTRS + ["data-ed"]:
            v = r.get(a)
            if isinstance(v, str) and LETTER.search(v):
                out.append((i, r, a))
    return out
