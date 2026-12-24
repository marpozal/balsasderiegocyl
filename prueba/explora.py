"""Temporal: comprueba en GitHub los enlaces a las fuentes y el buscador del portal."""
import json, re, time, urllib.parse, urllib.request
UA = "balsasderiegocyl (https://github.com/marpozal/balsasderiegocyl)"
def baja(u, t=60):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t); return r.status, r.headers.get("Content-Type"), r.read(400000)
h = open("index.html", encoding="utf-8").read()
us = sorted({u.replace("&amp;", "&") for u in re.findall(r'https://[^"\'`<> ]+', h) if "${" not in u and not u.startswith(("https://www.ign.es/wm", "https://servicios.itacyl.es/arcgis"))})
us.append("https://agriculturaganaderia.jcyl.es/web/jcyl/AgriculturaGanaderia/es/Plantilla100Detalle/1285053628950/Infraestructura/1285350877196/Propuesta")
for u in us:
    try:
        s, t, b = baja(u); m = re.search(rb"<title[^>]*>(.*?)</title>", b, re.S); print("ENLACE", s, t, u, "|", m[1].decode("utf-8", "replace").strip()[:110] if m else "")
    except Exception as e: print("ENLACE MAL", u, repr(e)[:140])
inv = json.load(open("data/inventario.json", encoding="utf-8")); mal = 0
for d in inv:
    if not re.search(r"[\"()\-/&+.,']", d["no"]) and d["no"] not in ("BALSA DE COLA", "BALSA DE TRASAHEDO"): continue
    q = '"' + re.sub(r"\s+", " ", re.sub(r'["“”«»]', "", d["no"])).strip() + '"'
    try: n = json.loads(baja("https://analisis.datosabiertos.jcyl.es/api/records/1.0/search/?dataset=datospresas&rows=0&q=" + urllib.parse.quote(q), 30)[2])["nhits"]; print("REGISTRO", n, d["no"])
    except Exception as e:
        print("REGISTRO MAL", d["no"], repr(e)[:90]); mal += 1
        if mal > 3: break
    time.sleep(.4)
