#!/usr/bin/env python3
"""Comprueba en qué años hay ortofoto oficial del IGN sobre cada infraestructura y lo
guarda en data/ortofotos.json. Solo pide lo que falta: años nuevos o infraestructuras nuevas.

Servicio: PNOA histórico del Instituto Geográfico Nacional (CC BY 4.0 scne.es)
https://www.ign.es/wms/pnoa-historico

Uso: python3 scripts/ortofotos.py [--todo]
"""
import json, math, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

WMS = "https://www.ign.es/wms/pnoa-historico"
UA = "balsasderiegocyl (https://github.com/marpozal/balsasderiegocyl)"
DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
VACIA = 900  # bytes: una imagen lisa (sin cobertura) de 64x64 en PNG ocupa mucho menos que una foto


def pide(url, intentos=4):
    for i in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return r.headers.get("Content-Type", ""), r.read()
        except Exception as e:
            if i == intentos - 1:
                raise
            time.sleep(3 * (i + 1))


def capas():
    """Capas anuales que ofrece hoy el servicio: {'2017': 'PNOA2017', ...}"""
    t = pide(WMS + "?request=GetCapabilities&service=WMS")[1].decode("utf-8", "replace")
    c = {m[1]: m[0] for m in re.finditer(r"PNOA(\d{4})\b", t)}
    for m in re.finditer(r"OrtoExpeditaLIDAR(\d{4})\b", t):  # vuelos LiDAR: rellenan los años sin PNOA
        c.setdefault(m[1], m[0])
    return dict(sorted(c.items()))


def cubre(capa, lat, lon):
    a, o = 150 / 111200, 150 / (111200 * math.cos(math.radians(lat)))
    u = (f"{WMS}?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS={capa}&STYLES=&SRS=EPSG:4326"
         f"&BBOX={lon-o:.6f},{lat-a:.6f},{lon+o:.6f},{lat+a:.6f}&WIDTH=64&HEIGHT=64&FORMAT=image/png")
    tipo, b = pide(u)
    if "image" not in tipo:
        raise RuntimeError("respuesta inesperada de %s: %s" % (capa, b[:120]))
    return len(b) > VACIA, len(b)


def main():
    ruta = os.path.join(DATOS, "ortofotos.json")
    inv = json.load(open(os.path.join(DATOS, "inventario.json"), encoding="utf-8"))
    viejo = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) and "--todo" not in sys.argv else {}
    hoy, prev, vistos = capas(), viejo.get("capas", {}), viejo.get("anios", {})
    if len(hoy) < 10:
        sys.exit("ERROR: el servicio del IGN solo declara %d capas anuales" % len(hoy))
    faltan = [(d, a) for d in inv for a in hoy if d["id"] not in vistos or prev.get(a) != hoy[a]]
    print("%d capas anuales · %d comprobaciones" % (len(hoy), len(faltan)), flush=True)
    tam = []

    def uno(x):
        d, a = x
        ok, n = cubre(hoy[a], d["lat"], d["lon"])
        tam.append(n)
        return d["id"], a, ok

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(uno, faltan))
    ids = {d["id"] for d in inv}
    nuevo = {i: [a for a in vistos.get(i, []) if a in hoy and prev.get(a) == hoy[a]] for i in ids}
    for i, a, ok in res:
        if ok:
            nuevo[i].append(a)
    nuevo = {i: sorted(set(v)) for i, v in sorted(nuevo.items())}
    if tam:
        print("bytes por imagen:", sorted(tam)[:5], "...", sorted(tam)[len(tam) // 2], "...", sorted(tam)[-3:])
        print("entre 400 y 3000 bytes (dudosas):", sum(400 < n < 3000 for n in tam))
    if faltan or nuevo != vistos:
        json.dump({"fecha": date.today().isoformat(), "capas": hoy, "anios": nuevo}, open(ruta, "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))
    n = [len(v) for v in nuevo.values()]
    print("años por infraestructura: de %d a %d" % (min(n), max(n)))


main()
