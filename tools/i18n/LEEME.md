# Versiones en inglés, alemán y japonés

El español es la fuente. `/en/`, `/de/` y `/ja/` se **generan**: no se editan a mano.

Páginas traducidas: portada (`/`), biblioteca (`/documentos/`) y términos (`/documentos/terminos/`).
Las páginas de cada estudio (`/estudios/<id>/`) se generan en los 4 idiomas con `tools/estudios/build.py`, solo con el texto de las tarjetas. Las demás páginas (indicadores, diagrama, el atajo `/estudios/`) quedan en español y se enlazan desde las versiones traducidas.

## Cuando cambie una página en español

```bash
python3 -I tools/i18n/extract.py        # 1. vuelve a extraer los textos → segments.json
# 2. traduzca las claves nuevas o cambiadas en tools/i18n/en.json, de.json y ja.json
python3 -I tools/i18n/complete.py en    # 3. completa títulos y ediciones de las tarjetas (repita con de y ja)
python3 -I tools/i18n/validate.py en    # 4. debe decir OK (repita con de y ja)
python3 -I tools/i18n/build.py          # 5. genera /en/, /de/ y /ja/
python3 -I tools/llms/build.py          # 6. actualiza llms.txt y los datos estructurados de la biblioteca
python3 -I tools/i18n/build.py          # 7. copia esos datos a /en/, /de/ y /ja/
python3 -I tools/estudios/build.py      # 8. regenera una página por estudio (/estudios/<id>/) en los 4 idiomas
python3 -I tools/i18n/sitemap.py        # 9. actualiza sitemap.xml con todas las versiones
```

Un cambio no está terminado hasta que las tres versiones están actualizadas o el pull request dice cuáles quedan pendientes.

## Archivos

| Archivo | Qué hace |
|---|---|
| `common.py` | Qué páginas se traducen y cómo se localizan los textos |
| `extract.py` | Escribe `segments.json` con cada texto traducible del español |
| `en.json`, `de.json`, `ja.json` | Traducciones, con las mismas claves que `segments.json` |
| `complete.py` | Llena los atributos de las tarjetas (título y ediciones) desde las traducciones existentes |
| `validate.py` | Revisa que cada traducción conserve etiquetas, enlaces y clases |
| `build.py` | Genera las páginas por idioma, con selector de idioma y etiquetas `hreflang` |
| `sitemap.py` | Escribe `sitemap.xml` con todas las versiones |

## Reglas

- Alemán y japonés requieren revisión de una persona nativa antes de publicarse.
- En los términos traducidos se agrega: «si difiere de la versión en español, prevalece la versión en español».
- Las solicitudes de documentos guardan `lang:` en el registro para saber en qué idioma responder.
