"""Temporal: comprueba en GitHub las fuentes que no se alcanzan desde el entorno de trabajo."""
import json, re, subprocess, time, urllib.request, collections as C
UA = "balsasderiegocyl (https://github.com/marpozal/balsasderiegocyl)"
def baja(u, t=120):
    a = time.time(); r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=t); b = r.read()
    return r.headers.get("Content-Type"), b, time.time() - a
try:
    m = json.loads(baja("https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/datospresas")[1])["metas"]["default"]
    print("PORTAL", {k: m.get(k) for k in ("title", "modified", "data_processed", "metadata_processed", "license", "license_url", "publisher", "records_count", "update_frequency", "attributions")})
except Exception as e: print("PORTAL error", e)
try:
    t, b, s = baja("https://www.miteco.gob.es/content/dam/miteco/es/agua/temas/planificacion-hidrologica/normativa_ph_duero_tcm30-552973.pdf"); open("/tmp/d.pdf", "wb").write(b)
    print("PHD", t, len(b), round(s, 1)); subprocess.run("sudo apt-get install -y -qq poppler-utils >/dev/null 2>&1; pdftotext -layout /tmp/d.pdf /tmp/d.txt", shell=True)
    x = open("/tmp/d.txt", encoding="utf-8").read(); i = [q.start() for q in re.finditer(r"7\.5\. +Dotaciones", x)]; print("7.5 en", i, "de", len(x)); j = x.find("PÉNDICE 8", i[-1]); print(x[i[-1]:min(i[-1] + 14000, j if j > 0 else i[-1] + 14000)])
except Exception as e: print("PHD error", repr(e))
W = "https://www.ign.es/wms/pnoa-historico?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=%s&STYLES=&SRS=EPSG:4326&BBOX=%s&WIDTH=900&HEIGHT=675&FORMAT=image/jpeg"
for c in ("PNOA2005", "PNOA2011", "PNOA2023", "OrtoExpeditaLIDAR2025"):
    for b in ("-4.6560,42.7922,-4.6440,42.8006", "-4.2421,41.6096,-4.2341,41.6126"):
        try: t, d, s = baja(W % (c, b)); print("WMS", c, b, t, len(d), round(s, 1), "s")
        except Exception as e: print("WMS", c, repr(e))
