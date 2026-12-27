#!/usr/bin/env python3
"""Hectáreas de regadío de cada municipio y año: data/regadio.json.

Es una copia de la que prepara Concentra CyL (scripts/regadio.py de su repositorio)
con «Superficies de cultivos municipales», datos abiertos de la Junta de Castilla
y León (CC BY 4.0). Así las dos webs enseñan siempre la misma cifra.

Uso: python3 scripts/regadio.py [ARCHIVO.json]
Si algo no encaja, no toca el archivo y termina con error.
"""
import json
import os
import sys
import urllib.request

ORIGEN = "https://raw.githubusercontent.com/marpozal/concentracyl/main/data/regadio.json"
DATOS = os.path.join(os.path.dirname(__file__), "..", "data")

if len(sys.argv) > 1:
    with open(sys.argv[1], encoding="utf-8") as f:
        d = json.load(f)
else:
    with urllib.request.urlopen(ORIGEN, timeout=60) as r:
        d = json.load(r)

with open(os.path.join(DATOS, "municipios.json"), encoding="utf-8") as f:
    conocidos = {m[0] for m in json.load(f)}
anios, mun = d["anios"], d["municipios"]
total = sum(v[0][-1] or 0 for v in mun.values())
if (len(mun) < 2200 or anios != sorted(anios) or not 300_000 <= total <= 1_000_000
        or len(set(mun) & conocidos) < 2200
        or any(len(s) != len(anios) or len(reparto) != len(d["grupos"]) for s, reparto, _ in mun.values())):
    sys.exit(f"ERROR: el regadío no tiene la forma esperada: {len(mun)} municipios, {total} ha")

with open(os.path.join(DATOS, "regadio.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
print(f"data/regadio.json: {len(mun)} municipios, {anios[0]}-{anios[-1]}, {total} ha en el último año")
