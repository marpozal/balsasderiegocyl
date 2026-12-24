"""Temporal: guarda el HTML de las fichas oficiales de obras para preparar el lector definitivo."""
import json, os, re, sys, tarfile, io, time, html, urllib.parse, urllib.request, urllib.robotparser
UA = "balsasderiegocyl (https://github.com/marpozal/balsasderiegocyl)"
B = "https://agriculturaganaderia.jcyl.es"
def baja(u, n=4):
    for i in range(n):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=90)
            return r.read().decode("utf-8", "replace")
        except Exception as e:
            print("   reintento", i, type(e).__name__, e, u[:140], flush=True); time.sleep(8 * (i + 1))
rob = baja(B + "/robots.txt") or ""
rp = urllib.robotparser.RobotFileParser(); rp.parse(rob.splitlines())
print("ROBOTS\n" + rob[:1500])
tar = tarfile.open("prueba/obras.tar.xz", "w:xz")
def mete(n, t):
    b = t.encode(); i = tarfile.TarInfo(n); i.size = len(b); tar.addfile(i, io.BytesIO(b))
mete("robots.txt", rob)
P = B + "/web/es/desarrollo-rural/obras-infraestructuras-agrarias.html"
print("portada permitida:", rp.can_fetch(UA, P)); t = baja(P); mete("portada.html", t or ""); time.sleep(1)
fich = {}
def recoge(t, de):
    for m in re.finditer(r'Infraestructura/(\d{10,})/Propuesta', t or ""): fich.setdefault(m[1], set()).add(de)
recoge(t, "portada")
BUS = B + "/web/jcyl/AgriculturaGanaderia/es/PlantillaBuscadorContenidos/1285053628950/Infraestructura/1285149594857/_?p0=false&p2=Infraestructura&tituloc=true&q=%s&aceptar=Buscar"
SIG = B + "/web/jcyl?idioma=es&pagename=Comun17%%2FBuscadores%%2FSEResultadosBuscador17&paginaID=1285053628950&param1=Infraestructura&param2=1285149594857&param3=&portal=JCYL_AgriculturaGanaderia%%3AAgriculturaGanaderia&sentry=SEntry&tituloc=si&p0=true&p1=%s&p2=Infraestructura&binning-state=&posicion=%d"
for q in ("balsa", "regadio", "regable", "regantes", "riego", "presa", "embalse", "azud", "canal", "bombeo", "hidrante", "concentracion", "caminos", "infraestructura", "proyecto"):
    u = BUS % urllib.parse.quote(q)
    if not rp.can_fetch(UA, u): print("no permitido", u); break
    t = baja(u); mete("busca_%s_0.html" % q, t or ""); recoge(t, q); time.sleep(1)
    m = re.search(r"de un total de\s*(?:<[^>]*>)*\s*(\d+)", t or ""); tot = int(m[1]) if m else 0
    print(q, "total", tot, flush=True)
    for k in range(10, tot, 10):
        u = SIG % (urllib.parse.quote(q), k)
        if not rp.can_fetch(UA, u): print("siguiente no permitida"); break
        t = baja(u); recoge(t, q); time.sleep(1)
print("fichas distintas", len(fich), flush=True)
for i, (k, de) in enumerate(sorted(fich.items())):
    u = B + "/web/jcyl/AgriculturaGanaderia/es/Plantilla100Detalle/1285053628950/Infraestructura/%s/Propuesta" % k
    if not rp.can_fetch(UA, u): print("no permitida", u); continue
    t = baja(u); mete("ficha_%s.html" % k, t or ""); time.sleep(1)
    ti = re.search(r"<title>(.*?)</title>", t or "", re.S); print(k, sorted(de), html.unescape(ti[1]).strip()[:110] if ti else "?", flush=True)
mete("indice.json", json.dumps({k: sorted(v) for k, v in fich.items()})); tar.close()
print("tamaño", os.path.getsize("prueba/obras.tar.xz"))
