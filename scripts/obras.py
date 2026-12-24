#!/usr/bin/env python3
"""Lee las fichas oficiales de obras de la Junta que tienen que ver con presas y balsas, y las
guarda en data/obras.json. Solo usa la biblioteca estándar.

Fuente: «Obras de infraestructuras agrarias», Consejería de Agricultura, Ganadería y Desarrollo Rural.
https://agriculturaganaderia.jcyl.es/web/es/desarrollo-rural/obras-infraestructuras-agrarias.html

Los datos (expediente, presupuesto, hectáreas, fechas, plazo) se copian de cada ficha sin retocar.
A mano solo va la tabla OBRAS: con qué infraestructura del inventario tiene que ver cada obra, según
su propio texto. Las fichas nuevas cuyo título hable de una balsa se añaden solas, sin relación.
Las fotos necesitan permiso de la Junta: no se copian, se enlaza a la ficha.

Uso:
  python3 scripts/obras.py               # lee la web de la Junta
  python3 scripts/obras.py --html DIR    # con páginas ya guardadas (pruebas)

Si algo no cuadra, no toca data/ y termina con error.
"""
import argparse, html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import date

UA = "balsasderiegocyl (https://github.com/marpozal/balsasderiegocyl)"
B = "https://agriculturaganaderia.jcyl.es"
PORTADA = B + "/web/es/desarrollo-rural/obras-infraestructuras-agrarias.html"
BUSCA = B + ("/web/jcyl/AgriculturaGanaderia/es/PlantillaBuscadorContenidos/1285053628950/Infraestructura/1285149594857/_"
             "?p0=false&p2=Infraestructura&tituloc=true&q=balsa&aceptar=Buscar")
FICHA = B + "/web/jcyl/AgriculturaGanaderia/es/Plantilla100Detalle/1285053628950/Infraestructura/%s/Propuesta"
DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

CUEVAS, VILLAFRIA = "presa-sobre-el-arroyo-las-cuevas-en-castrejon", "presa-en-santibanez-de-la-pena"
ARABAYONA, DURATON, TABARA = "balsa-de-regulacion-de-arabayona", "balsa-de-cola-del-rio-duraton", "balsa-de-tabara"
# Ficha oficial: (grupo, qué dice de la infraestructura, infraestructuras del inventario, algo que revisar)
#   grupo «riego»: obra de regadío · «fuera»: balsa de regadío que no está en el inventario · «ganado»: balsa ganadera o de uso mixto
OBRAS = {
    "1285350872219": ("riego", "Terminó la construcción de esta presa, parada tras rescindirse el primer contrato. Las 3.500 ha son las que se previeron regar con esta presa y la de Villafría juntas.", [CUEVAS],
                      "Las medidas no coinciden entre las dos fuentes oficiales: la ficha de la obra da 56,60 m de altura sobre el terreno y 245 m de coronación."),
    "1285497044839": ("riego", "Caminos para desviar la línea de alta tensión que cruza el embalse de esta presa.", [CUEVAS], ""),
    "1285350871885": ("riego", "Red de tuberías para regar con el agua de esta presa.", [VILLAFRIA], ""),
    "1285353982837": ("riego", "Caminos de la zona que se riega con las presas de Villafría y Las Cuevas.", [VILLAFRIA, CUEVAS], ""),
    "1285350862124": ("riego", "Placas solares para los bombeos de las dos balsas existentes, la I y la II.", ["balsa-1-palorco", "balsa-2-ocijo"], ""),
    "1285353983392": ("riego", "Válvula que corta el agua entre esta balsa y la estación de bombeo.", [ARABAYONA], ""),
    "1285350872890": ("riego", "Desagües de la zona regable de Arabayona, a la que da servicio esta balsa.", [ARABAYONA], ""),
    "1285350872995": ("riego", "Drenaje de las parcelas de la zona regable de Arabayona, a la que da servicio esta balsa.", [ARABAYONA], ""),
    "1285350877973": ("riego", "Arreglo de la tubería que sube a esta balsa y del tramo entre Padilla y Quintanilla de Arriba.", [DURATON], ""),
    "1285350881275": ("riego", "Caminos de la zona regable de Tábara, a la que da servicio esta balsa.", [TABARA],
                      "La ficha da 5.140 ha, la misma cifra que la obra de la zona regable del río Duratón: puede ser un error."),
    "1285350877196": ("fuera", "Construyó una balsa de regulación, la estación de bombeo, la tubería y un parque solar.", [], ""),
    "1285350877416": ("fuera", "Red de riego que sale de la balsa construida en la fase I.", [], ""),
    "1285515864519": ("ganado", "Balsa para el ganado con toma para los vehículos de extinción de incendios.", [], ""),
    "1285520874304": ("ganado", "Balsa para el ganado con toma para los vehículos de extinción de incendios.", [], ""),
    "1285614162814": ("ganado", "Balsa para el ganado con toma para los vehículos de extinción de incendios.", [],
                      "La ficha llama a esta cifra presupuesto de adjudicación en un sitio y de licitación en otro, y es la misma que la de Los Santos."),
    "1285620907042": ("ganado", "Balsa para el ganado con toma para los vehículos de extinción de incendios.", [], ""),
    "1285350876794": ("ganado", "Concentración parcelaria con una balsa de uso mixto: ganado y extinción de incendios. El presupuesto es el de toda la obra.", [], ""),
    "1285353983847": ("ganado", "Concentración parcelaria con una balsa de uso mixto. El presupuesto es el de toda la obra.", [], ""),
}
# Los títulos vienen en mayúsculas y a veces sin tildes: solo cambia cómo se escriben
TILDES = [("cion", "ción"), ("sion", "sión")]
VOZ = {"regadio": "regadío", "rio": "río", "tuberia": "tubería", "linea": "línea", "obas": "obras", "mariposa": "mariposa", "energetica": "energética"}
PROPIOS = ["Las Cuevas", "Valdavia", "Duratón", "Tábara", "Valoria la Buena", "Castrejón de la Peña", "Belorado", "Arabayona", "Navarredonda de Gredos",
           "Los Santos", "Serradilla del Arroyo", "Aldea del Obispo", "Salamanca", "Plan de Balsas", "Junta de Castilla y León", "Valtajeros", "Ágreda", "Aldehuela de Ágreda",
           "Fuentes de Ágreda", "Valverde de Ágreda", "Soria", "Ávila", "Burgos", "Palencia", "Segovia", "Valladolid", "Zamora"]


def llano(s):
    return unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()


def limpio(s):
    s = re.sub(r"<sup>\s*([23])\s*</sup>", lambda m: {"2": "²", "3": "³"}[m[1]], s)
    s = re.sub(r"<[^>]+>", "", re.sub(r"</(p|li|h\d|td)>|<br\s*/?>", " ", s))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def prohibidas(robots):
    """Reglas Disallow para «*», con comodines."""
    out, mio = [], False
    for l in robots.splitlines():
        k, _, v = l.split("#")[0].partition(":")
        k, v = k.strip().lower(), v.strip()
        if k == "user-agent":
            mio = v == "*"
        elif mio and k == "disallow" and v:
            fin = v.endswith("$")
            out.append(re.compile(".*".join(map(re.escape, v.rstrip("$").split("*"))) + ("$" if fin else "")))
    return out


class Web:
    def __init__(self, carpeta):
        self.dir, self.n = carpeta, 0
        self.no = prohibidas(self._lee(B + "/robots.txt", "robots.txt"))
        if len(self.no) < 5:
            sys.exit("ERROR: no se ha podido leer robots.txt")

    def _lee(self, u, archivo):
        if self.dir:
            ruta = os.path.join(self.dir, archivo)
            return open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else ""
        for i in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=90) as r:
                    return r.read().decode("utf-8", "replace")
            except Exception as e:
                if i == 3:
                    sys.exit("ERROR: no responde %s (%s)" % (u, e))
                time.sleep(8 * (i + 1))

    def __call__(self, u, archivo):
        p = urllib.parse.urlsplit(u)
        ruta = p.path + ("?" + p.query if p.query else "")
        if any(r.match(ruta) for r in self.no):
            sys.exit("ERROR: robots.txt no permite leer " + u)
        if not self.dir and self.n:
            time.sleep(1.5)
        self.n += 1
        return self._lee(u, archivo)


def oracion(s):
    """TÍTULO EN MAYÚSCULAS → escritura normal."""
    if s != s.upper():
        return s
    t = s.lower()
    t = re.sub(r"\w+", lambda m: VOZ.get(m[0], m[0]), t)
    for a, b in TILDES:
        t = re.sub(a + r"\b", b, t)
    t = re.sub(r"\bfase (i+)\b", lambda m: "fase " + m[1].upper(), t)
    for n in PROPIOS:
        q = llano(n)
        for m in reversed(list(re.finditer(r"(?<![a-z])" + re.escape(q) + r"(?![a-z])", llano(t) if len(llano(t)) == len(t) else ""))):
            t = t[:m.start()] + n + t[m.end():]
    t = re.sub(r"\s*\.\s*(\w)", lambda m: ". " + m[1].upper(), t)
    t = t[:1].upper() + t[1:]
    return t + (")" if t.count("(") > t.count(")") else "")


def ficha(t):
    ti = re.search(r"<h1>(.*?)</h1>", t, re.S)
    cab = re.search(r'class="ficha datos-abiertos">(.*?)<h2>Descripci', t, re.S)
    if not ti or not cab:
        return None
    c = {limpio(a).rstrip(":"): limpio(b) for a, b in re.findall(r"<h2>(.*?)</h2>\s*(.*?)(?=<h2>|</div>)", cab[1], re.S)}
    lu = re.search(r"<h2>Localizaci.*?</h2>(.*?)</div>", cab[1], re.S)
    lu = [limpio(x) for x in re.findall(r"<a [^>]*>(.*?)</a>", lu[1], re.S)] if lu else []
    d = re.search(r"Descripci(?:&oacute;|ó)n de la intervenci(?:&oacute;|ó)n:</h2>(.*)", t, re.S)
    d = limpio(d[1].split('class="pie')[0]) if d else ""
    vol = re.search(r"Volumen útil[^:]{0,12}: ([\d.]+) ?m³", d) or re.search(r"balsa (?:de regulación )?de ([\d.]+) ?m³", d)
    lic = re.search(r"presupuesto base de licitación[^.]{0,40}? (?:a|de) ([\d.]+,\d\d)", d)
    return {"ti": limpio(ti[1]), "c": c, "d": d, "vol": int(vol[1].replace(".", "")) if vol else None, "lic": lic[1] + " €" if lic else "",
            "lu": [re.sub(r"\bLa Buena\b", "la Buena", re.sub(r"^(.*) \((El|La|Los|Las)\)$", r"\2 \1", x)) for x in lu]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html")
    web = Web(ap.parse_args().html)
    munis = json.load(open(os.path.join(DATOS, "municipios.json"), encoding="utf-8"))
    infra = {d["id"] for d in json.load(open(os.path.join(DATOS, "inventario.json"), encoding="utf-8"))}
    perdidas = {b for o in OBRAS.values() for b in o[2]} - infra
    if perdidas:
        sys.exit("ERROR: infraestructuras que ya no están en el inventario: " + ", ".join(sorted(perdidas)))
    por_nombre = {}
    for m in munis:
        # del dibujo a grados, como en construir.py
        por_nombre.setdefault(llano(m[1]), []).append((m[0], 43.237477 - m[3] / 161.72194, -7.0761875 + m[2] / (0.746638 * 161.72194)))

    t = web(PORTADA, "portada.html")
    ids = re.findall(r"cargarFragmento\('(\d+)','Infraestructura'\)", t)
    pos = [tuple(map(float, x.split(","))) for x in re.findall(r"L\.marker\(\[([-\d., ]+)\]", t)]
    if len(ids) != len(pos) or len(ids) < 60:
        sys.exit("ERROR: el mapa de obras ha cambiado (%d fichas, %d posiciones)" % (len(ids), len(pos)))
    pos = dict(zip(ids, pos))
    halladas = list(dict.fromkeys(re.findall(r"Infraestructura/(\d{10,})/Propuesta", web(BUSCA, "busca_balsa_0.html"))))
    nuevas = [k for k in halladas if k not in OBRAS]

    out, retiradas = [], []
    for k in [*OBRAS, *nuevas]:
        f = ficha(web(FICHA % k, "ficha_%s.html" % k))
        if not f:
            if k in OBRAS:
                retiradas.append(k)
            continue
        if k in OBRAS:
            g, rel, inf, nota = OBRAS[k]
        elif re.search(r"\bBALSAS?\b", f["ti"].upper()):
            g, rel, inf, nota = "ganado" if "Plan de Balsas" in f["d"] else "fuera", "", [], ""
            print("::notice::Ficha nueva añadida:", k, f["ti"])
        else:
            continue
        c = f["c"]
        mun = []
        for x in f["lu"]:  # solo si el nombre lleva a un único municipio, cerca de la obra
            q = [i for n, l in por_nombre.items() if n == llano(x) or n.startswith(llano(x) + " de ") for i in l]
            q = [i[0] for i in q if (abs(i[1] - pos[k][0]) + abs(i[2] - pos[k][1]) < 0.5 if k in pos else i in por_nombre.get(llano(x), []))]
            mun += q if len(q) == 1 else []
        out.append({"id": k, "g": g, "ti": oracion(f["ti"]), "lu": ", ".join(f["lu"][:-1]) + (" y " if f["lu"][1:] else "") + "".join(f["lu"][-1:]), "m": mun,
                    "ex": c.get("Número de expediente", ""), "pr": c.get("Presupuesto de adjudicación", ""),
                    "li": "" if c.get("Presupuesto de adjudicación") else f["lic"], "ha": c.get("Hectáreas afectadas", ""),
                    "km": c.get("Número de kilómetros de caminos o tuberías", ""), "ap": c.get("Fecha de aprobación del proyecto", ""),
                    "ini": c.get("Fecha de inicio", ""), "pl": c.get("Plazo de ejecución", ""), "vo": f["vol"],
                    "pos": pos.get(k), "re": rel, "b": inf, "no": nota})
    if len(retiradas) > 3:
        sys.exit("ERROR: no se entienden %d fichas; puede haber cambiado la web de la Junta" % len(retiradas))
    for k in retiradas:
        print("::warning::La ficha", k, "ya no está o ha cambiado: se quita de la lista")
    out.sort(key=lambda o: int(re.sub(r"\D", "", o["ex"]) or 9999), reverse=True)  # el expediente es correlativo
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(DATOS, "obras.json"), "w", encoding="utf-8") as f:
        f.write('{"fecha":"%s","obras":[\n%s\n]}\n' % (date.today().isoformat(), ",\n".join(js(o) for o in out)))
    print(len(out), "obras ·", web.n, "páginas leídas")


if __name__ == "__main__":
    main()
