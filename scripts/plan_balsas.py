#!/usr/bin/env python3
"""Convierte el listado de priorización del Plan de Balsas (Excel de la Consejería) en
data/plan-balsas.json. Se ejecuta a mano, solo cuando salga un listado nuevo.

Uso: python3 scripts/plan_balsas.py LISTADO.xlsx 2024-05-07

Del Excel se lee la hoja de municipios admitidos: orden, provincia, municipio promotor y los demás
municipios que se benefician. No se guarda nada más del archivo.
"""
import json, os, re, sys, unicodedata, zipfile
import xml.etree.ElementTree as ET

DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
PROV = {"AVILA": "05", "BURGOS": "09", "LEON": "24", "PALENCIA": "34", "SALAMANCA": "37", "SEGOVIA": "40", "SORIA": "42", "VALLADOLID": "47", "ZAMORA": "49"}


def llano(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    s = re.sub(r"^(.*?), *(el|la|los|las)$", r"\2 \1", s.strip())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def hoja(ruta):
    z = zipfile.ZipFile(ruta)
    textos = ["".join(t.text or "" for t in si.iter(N + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    for f in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(N + "row"):
        r = {}
        for c in f:
            v = c.find(N + "v")
            if v is not None:
                r[re.sub(r"\d", "", c.get("r"))] = textos[int(v.text)] if c.get("t") == "s" else v.text
        yield r


def main():
    ruta, fecha = sys.argv[1:3]
    munis = json.load(open(os.path.join(DATOS, "municipios.json"), encoding="utf-8"))
    por, nombre = {}, {m[0]: m[1] for m in munis}
    for m in munis:
        por.setdefault(llano(m[1]), []).append(m[0])
    out, avisos = [], []
    for r in hoja(ruta):
        if not re.match(r"\d+(\.0)?$", r.get("A", "")) or not r.get("C"):
            continue
        n, pr = int(float(r["A"])), PROV[llano(r["B"]).upper()]

        def codigo(t):
            c = por.get(llano(t), [])
            c = [i for i in c if i[:2] == pr] or c
            if len(c) != 1:
                sys.exit("ERROR: fila %d, no sé qué municipio es «%s» (%s)" % (n, t, ", ".join(c) or "ninguno"))
            return c[0]

        q = codigo(r["C"])
        if q[:2] != pr:
            avisos.append(n)
        out.append([n, q, [codigo(r[k]) for k in "EFG" if r.get(k, "").strip()]])
    if [f[0] for f in out] != list(range(1, len(out) + 1)):
        sys.exit("ERROR: el orden de prioridad no es correlativo")
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(DATOS, "plan-balsas.json"), "w", encoding="utf-8") as f:
        f.write('{"fecha":"%s","provincia":%s,"filas":[\n%s\n]}\n' % (fecha, js(avisos), ",\n".join(js(x) for x in out)))
    todos = {f[1] for f in out} | {i for f in out for i in f[2]}
    print(len(out), "solicitudes ·", len(todos), "municipios · provincia distinta de la real en", [(n, nombre[out[n - 1][1]]) for n in avisos])


main()
