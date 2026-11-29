"""Fill the root-attribute keys (#r…) of <lang>.json from translations it already has.

data-title repeats the card heading: reuse the translated heading.
data-ed lists edition labels: translate the Spanish labels, keep the others.
Usage: complete.py en|de|ja
"""
from __future__ import annotations
import json, sys, re
from bs4 import BeautifulSoup

lang = sys.argv[1]
src = json.load(open("tools/i18n/segments.json", encoding="utf-8"))
p = f"tools/i18n/{lang}.json"
tr = json.load(open(p, encoding="utf-8"))
ED = {
    "en": {"Español": "Spanish", "Edición completa · Español": "Full edition · Spanish", "Resumen · Español": "Summary · Spanish"},
    "de": {"Español": "Spanisch", "Edición completa · Español": "Vollständige Ausgabe · Spanisch", "Resumen · Español": "Zusammenfassung · Spanisch"},
    "ja": {"Español": "スペイン語", "Edición completa · Español": "完全版 · スペイン語", "Resumen · Español": "概要 · スペイン語"},
}[lang]
LABELS = {
    "en": {"Navegación principal": "Main navigation",
           "Confirmar asistencia mediante registro en Luma (abre otra pestaña)": "Confirm attendance by registering on Luma (opens a new tab)"},
    "de": {"Navegación principal": "Hauptnavigation",
           "Confirmar asistencia mediante registro en Luma (abre otra pestaña)": "Teilnahme über die Registrierung bei Luma bestätigen (öffnet einen neuen Tab)"},
    "ja": {"Navegación principal": "メインナビゲーション",
           "Confirmar asistencia mediante registro en Luma (abre otra pestaña)": "Lumaで参加登録する（新しいタブで開きます）"},
}[lang]

def text(html: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text()).strip()

by_text = {}
for k, v in src.items():
    if "#s" in k and k in tr:
        by_text.setdefault(text(v), text(tr[k]))
filled = 0
for k, v in src.items():
    if "#r" not in k or k in tr:
        continue
    if k.endswith(":data-ed"):
        tr[k] = json.dumps([ED.get(x, x) for x in json.loads(v)], ensure_ascii=False)
    elif k.endswith(":data-title"):
        if v not in by_text:
            sys.exit(f"FAIL no translated heading for {k}: {v}")
        tr[k] = by_text[v]
    elif v in LABELS:
        tr[k] = LABELS[v]
    else:
        sys.exit(f"FAIL no rule for {k}: {v}")
    filled += 1
json.dump(tr, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{lang}: filled {filled} keys")
