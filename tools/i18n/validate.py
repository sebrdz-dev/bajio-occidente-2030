"""Check tools/i18n/<lang>.json against segments.json. Usage: validate.py en|de|ja"""
from __future__ import annotations
import json, sys
from bs4 import BeautifulSoup

lang = sys.argv[1]
src = json.load(open("tools/i18n/segments.json", encoding="utf-8"))
try:
    tr = json.load(open(f"tools/i18n/{lang}.json", encoding="utf-8"))
except Exception as e:
    sys.exit(f"FAIL cannot read tools/i18n/{lang}.json: {e}")

def shape(html: str):
    s = BeautifulSoup(html, "html.parser")
    return [(t.name, t.get("href"), t.get("src"), " ".join(t.get("class") or []), t.get("id"))
            for t in s.find_all(True)]

errors = []
missing = [k for k in src if k not in tr]
extra = [k for k in tr if k not in src]
if missing: errors.append(f"{len(missing)} missing keys, e.g. {missing[:3]}")
if extra: errors.append(f"{len(extra)} unknown keys, e.g. {extra[:3]}")
for k, v in src.items():
    t = tr.get(k)
    if t is None: continue
    if not isinstance(t, str) or not t.strip():
        errors.append(f"{k}: empty"); continue
    if k.endswith(":data-ed"):
        try:
            a, b = json.loads(v), json.loads(t)
            if len(a) != len(b): errors.append(f"{k}: list length {len(b)} != {len(a)}")
        except Exception as e:
            errors.append(f"{k}: not a JSON list ({e})")
        continue
    if shape(v) != shape(t):
        errors.append(f"{k}: tags/links/classes differ from source")
if errors:
    print("FAIL"); print("\n".join(errors[:40])); sys.exit(1)
print(f"OK {lang}: {len(tr)} segments")
