"""Write tools/i18n/segments.json: every translatable text of the ES pages."""
from __future__ import annotations
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import PAGES, load, segment_roots, attr_targets, root_attr_targets

out = {}
for src in PAGES:
    soup = load(src)
    roots = segment_roots(soup)
    for i, r in enumerate(roots):
        out[f"{src}#s{i}"] = r.decode_contents()
    for j, (el, a) in enumerate(attr_targets(soup, roots)):
        out[f"{src}#a{j}:{a}"] = el.get(a)
    for i, r, a in root_attr_targets(roots):
        out[f"{src}#r{i}:{a}"] = r.get(a)
json.dump(out, open("tools/i18n/segments.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
words = sum(len(v.split()) for v in out.values())
print(len(out), "segments,", words, "words (incl. markup tokens)")
