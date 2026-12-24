#!/usr/bin/env python3
"""Prepara los datos de Balsas de Riego CyL. Solo usa la biblioteca estándar.

Fuentes:
  - «Inventario de presas y balsas», datos abiertos de la Junta de Castilla y León (CC BY 4.0).
  - Límites municipales y Nomenclátor (NGMEP) del IGN, y cruce zona-municipio, ya preparados en el repositorio concentracyl.

Uso:
  python3 scripts/construir.py                                   # descarga todo
  python3 scripts/construir.py --archivo X.json --concentra DIR  # con archivos locales

Si los datos no superan las comprobaciones, no toca data/ y termina con error.
"""
import argparse, csv, json, math, os, re, sys, time, unicodedata, urllib.request
from datetime import date

PORTAL = "https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/datospresas/exports/json"
FICHA_PORTAL = "https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/datospresas"
CONCENTRA = "https://raw.githubusercontent.com/marpozal/concentracyl/main/data/"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
# Proyección del dibujo municipal: x = (lon-LON0)*K*ESC ; y = (LAT0-lat)*ESC.
# Calibrada con las entidades del Nomenclátor del IGN (el 99,9 % cae en su municipio).
ESC, LON0, LAT0, K = 161.72194, -7.0761875, 43.237477, math.cos(math.radians(41.7))
KM_PX = 0.688
PROV = {"05": "Ávila", "09": "Burgos", "24": "León", "34": "Palencia", "37": "Salamanca",
        "40": "Segovia", "42": "Soria", "47": "Valladolid", "49": "Zamora"}
COD = {v.upper(): k for k, v in PROV.items()}
MIN = {"de", "del", "la", "las", "el", "los", "en", "y", "o", "a", "al", "para", "sobre", "e", "con", "por", "su", "suelos"}
SIGLAS = {"C.R.": "C.R.", "S.A.T.": "S.A.T.", "PEAD": "PEAD", "PVC": "PVC", "EPDM": "EPDM", "II": "II", "III": "III", "IV": "IV", "AA'": "AA'",
          "BB'": "BB'", "CC'": "CC'", "DD'": "DD'", "EE'": "EE'", "GUMA": "Guma"}
# Erratas evidentes del inventario: solo cambian cómo se escribe, nunca una cifra.
ERRATAS = [("PEÑÁFIEL", "PEÑAFIEL"), ("FRANDOVÍÑEZ", "FRANDOVÍNEZ"), ("SANTIBAÑEZ", "SANTIBÁÑEZ"), ("ANTOÑAN", "ANTOÑÁN"),
           ("ORBIGO", "ÓRBIGO"), ("RÍOSECO", "RIOSECO"), ("FERNANMENTAL", "FERNAMENTAL"), ("ARUZO", "ARAUZO"),
           ("ISCAR", "ÍSCAR"), ("MPERMEABILIZADA", "IMPERMEABILIZADA"),
           ("C. R.", "C.R."), ("C.R ", "C.R. "), ("SAN MARTIN", "SAN MARTÍN"), ("MACIAS", "MACÍAS"), ("LANZAHITA", "LANZAHÍTA"),
           ("AGUILAR DE CAMPOÓ", "AGUILAR DE CAMPOO"), ("CONGOSTA VIDRIALES", "CONGOSTA DE VIDRIALES"), ("ARANDA DEL DUERO", "ARANDA DE DUERO"),
           ("HOYOS DE ESPINO", "HOYOS DEL ESPINO"), ("GILGARCÍA", "GIL GARCÍA"), ("AYOO", "AYOÓ"), ("SANBOAL", "SAMBOAL"), ("CUELLAR", "CUÉLLAR"),
           ("RIO ", "RÍO "), ("TIETAR", "TIÉTAR"), ("ESCORRENTIA", "ESCORRENTÍA"), ("VILLAFRIA", "VILLAFRÍA"), ("RABE DE", "RABÉ DE"),
           ("ESCARPIZO- ", "ESCARPIZO-"), ("STA. ", "SANTA ")]
# Palabras corrientes que van en minúscula dentro del nombre o del cauce
COMUNES = set("""derivación regadío regulación riego acumulación decantación filtración bombeo cola toma captación zona regable río arroyo arroyos
garganta canal paraje finca experimental asociado asociada artificial intermedia sobrantes escorrentía cuenca superior agua aguas pluviales sobrante
subterráneas afluente acequia manantial manantiales cauce cabecera tramo encauzado pequeño diversos comunidad regantes general fuente procede molino""".split())

# «Municipios afectados por la transformación»: nombres abreviados o escritos de otra forma que solo pueden ser un sitio
# (municipio según el Nomenclátor del IGN). Los que dejan duda no se enlazan. MISMO: es el propio municipio con otro nombre.
RIEGA = {"aldeanueva de codonal": "40010", "aldehuela": "05010", "arabayona": "37031", "barriga": "09908", "bascones": "34135", "cabia": "09063",
         "castresana": "09908", "congosta de vidriales": "49018", "curiel": "47059", "el losar": "05112", "fresnillos de las duenas": "09131",
         "helecha": "34135", "la carrera de avila": "05051", "lastra de teza": "09908", "madridanos y su anejo bamba": "49103", "mambliga": "09908",
         "oteo": "09209", "pomar": "34135", "puerto de castilla": "05192", "riba": "09415", "ribas de campo": "34155", "san llorente": "09211",
         "siete iglesias": "37310", "tamara": "34180", "teza": "09908", "valdearcos": "47180", "valle de losa (villabasil de losa)": "09908",
         "valle de valdelucio (fuencaliente valdelucio)": "09415", "villaren": "34135"}
MISMO = {"aldeanueva de codonal", "aldehuela", "arabayona", "burgo de osma", "cabia", "curiel", "el losar", "fresnillos de las duenas", "la carrera de avila",
         "pomar", "puerto de castilla", "ribas de campo", "siete iglesias", "tamara", "valdearcos"}

PREP = {"de", "del", "en", "sobre", "y", "a", "para", "por", "con", "al"}


def errata(s):
    for a, b in ERRATAS:
        s = re.sub(r"(?<![A-ZÁÉÍÓÚÑÜ])" + re.escape(a), b, s)
    return re.sub(r"\s+", " ", s).strip(" .") + ("." if s.strip().endswith("C.R.") else "")


def titulo(s):
    """MAYÚSCULAS del inventario → escritura normal."""
    if not s or s == "null":
        return ""
    if s != s.upper():
        return s.strip()
    out = []
    for i, w in enumerate(errata(s).split(" ")):
        pre = re.match(r"^[(\"«]*", w).group(0)
        n = w[len(pre):]
        if n.rstrip(",).") in SIGLAS or n in SIGLAS:
            b = SIGLAS.get(n) or SIGLAS[n.rstrip(",).")] + n[len(n.rstrip(",).")):]
        elif i and n in ("EL", "LA", "LOS", "LAS") and (out[-1].lower() not in PREP or (n == "EL" and out[-1] == "de")):
            b = n.capitalize()  # el artículo forma parte del nombre propio: El Arenal, La Cubeta
        elif n.lower() in MIN and i and not pre and not out[-1].endswith((":", "-")):
            b = n.lower()
        else:
            b = "-".join(p[:1].upper() + p[1:].lower() if not (j and p.lower() in MIN) else p.lower() for j, p in enumerate(n.split("-")))
        out.append(pre + b)
    return " ".join(out).replace("(En Constitución)", "(en constitución)")


def natural(s):
    """Como titulo(), con las palabras corrientes en minúscula: «Azud de derivación en el río Porma»."""
    t = titulo(s).split(" ")
    r = " ".join(w if not i or t[i - 1].endswith(".") else (w.lower() if w.strip("(),.").lower() in COMUNES else w) for i, w in enumerate(t))
    return r.replace("Presa de Tierra en", "Presa de tierra en").replace("Balsa de Tierra en", "Balsa de tierra en").replace("Picavea Balsa", "Picavea, balsa")


def frase(s):
    t = titulo(s).lower()
    for x in ("pead", "pvc", "epdm"):
        t = t.replace(x, x.upper())
    return t[:1].upper() + t[1:]


def slug(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def num(s):
    m = re.match(r"^([\d.]+)\s*(m|has|hm3)$", (s or "").strip())
    return float(m.group(1)) if m else None


def anillos(d):
    out = []
    for s in re.findall(r"M([^z]*)z", d):
        a, b = s.split("l")
        x, y = map(float, a.split(","))
        p = [(x, y)]
        for q in b.split():
            dx, dy = map(float, q.split(","))
            x, y = x + dx, y + dy
            p.append((x, y))
        out.append(p)
    return out


def dentro(an, x, y):
    c = False
    for p in an:
        for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
    return c


def alalinde(an, x, y):
    m = 1e9
    for p in an:
        for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
            L = (x2 - x1) ** 2 + (y2 - y1) ** 2
            t = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / L)) if L else 0
            m = min(m, math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)))
    return m * KM_PX


def utm30(lon, lat):
    """Longitud y latitud → UTM huso 30 en ETRS89 (elipsoide GRS80)."""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f)
    ep, ph = e2 / (1 - e2), math.radians(lat)
    n = a / math.sqrt(1 - e2 * math.sin(ph) ** 2)
    t, c, q = math.tan(ph) ** 2, ep * math.cos(ph) ** 2, math.cos(ph) * math.radians(lon + 3)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * ph - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * ph)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * ph) - (35 * e2 ** 3 / 3072) * math.sin(6 * ph))
    x = 0.9996 * n * (q + (1 - t + c) * q ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep) * q ** 5 / 120) + 500000
    y = 0.9996 * (m + n * math.tan(ph) * (q * q / 2 + (5 - t + 9 * c + 4 * c * c) * q ** 4 / 24 + (61 - 58 * t + t * t + 600 * c - 330 * ep) * q ** 6 / 720))
    return round(x), round(y)


def texto(ruta_o_url):
    if os.path.exists(ruta_o_url):
        with open(ruta_o_url, encoding="utf-8") as f:
            return f.read()
    req = urllib.request.Request(ruta_o_url, headers={"User-Agent": "Balsas de Riego CyL (comprobacion mensual)"})
    for i in range(4):  # el portal de la Junta falla a ratos: se insiste antes de darlo por caído
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except OSError as e:
            if i == 3:
                fallo("no responde %s (%s)" % (ruta_o_url, e))
            time.sleep(20 * (i + 1))


def leer(ruta_o_url):
    return json.loads(texto(ruta_o_url))


def llano(s):
    return re.sub(r"[\s-]+", " ", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()).strip()


def riega(maf, lat, lon, muni, entidades):
    """«A, B y C» → [[nombre, código INE o ""], …]. Los pueblos llevan detrás su municipio: «Franco (Condado de Treviño)»."""
    km = lambda q: math.hypot((q[1] - lat) * 111.2, (q[2] - lon) * 111.2 * math.cos(math.radians(lat)))
    centro = {q[0]: q for l in muni.values() for q in l}
    nombre = {q[0]: q[3] for l in muni.values() for q in l}
    out = []
    for t in re.split(r"\s*[,;/]\s*|\s+y\s+(?=[A-ZÁÉÍÓÚÑ])", maf):
        t = t.strip(" .")
        if not t:
            continue
        k = llano(t)
        t = t[:1].upper() + t[1:]
        c = sorted((km(q), q[0]) for q in muni.get(k, []) if km(q) < 45)
        igual = bool(c) or k in MISMO
        if not c and k in RIEGA and km(centro[RIEGA[k]]) < 45:
            c = [(0, RIEGA[k])]
        if not c:
            c = sorted((km(q), q[0]) for q in entidades.get(k, []) if km(q) < 25)
        i = c[0][1] if c else ""
        out.append([nombre[i] if i and igual else t if not i or "(" in t or t.startswith(nombre[i]) else "%s (%s)" % (t, nombre[i]), i])
    return out


def fecha_portal():
    """Cuándo actualizó la Junta el inventario, según la ficha del conjunto de datos."""
    try:
        m = leer(FICHA_PORTAL)["metas"]["default"]
        return (m.get("modified") or m.get("data_processed") or "")[:10]
    except (SystemExit, KeyError, ValueError) as e:
        print("::warning::Sin fecha de actualización del portal:", e)
        return ""


def fallo(m):
    sys.exit("ERROR: " + m)


def grupo(t):
    t = t.upper()
    for k, v in (("BALSA", "balsa"), ("PRESA", "presa"), ("AZUD", "azud")):
        if t.startswith(k):
            return v
    return "otro"


def particular(t):
    """Los titulares que son personas físicas no se publican con su nombre."""
    if not t or t == "null":
        return ""
    if re.match(r"(C\. ?R\.?|S\.A\.T|AYUNTAMIENTO|JUNTA|MINISTERIO|DIPUTACI)", t):
        return titulo(t)
    return "Titular particular"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archivo", default=PORTAL)
    ap.add_argument("--concentra", default=CONCENTRA)
    a = ap.parse_args()
    base = a.concentra.rstrip("/") + "/"
    crudo = leer(a.archivo)
    if not isinstance(crudo, list) or len(crudo) < 140:
        fallo("el inventario trae %s registros; se esperaban unos 164" % (len(crudo) if isinstance(crudo, list) else "?"))
    falta = {"nombre_de_la_presa_balsa", "capacidad_util", "geolocalizacion", "tipo_de_presa_balsa", "provincia"} - set(crudo[0])
    if falta:
        fallo("han cambiado los campos del portal: faltan " + ", ".join(sorted(falta)))
    dib, vin, zon = leer(base + "municipios-dibujo.json"), leer(base + "vinculos.json"), leer(base + "zonas.json")
    muni, entidades = {}, {}
    for e in csv.DictReader(texto(base + "../fuentes/ngmep/entidades-cyl.csv").splitlines()):
        (muni if e["tipo"] == "Municipio" else entidades).setdefault(llano(e["nombre"]), []).append((e["codmun"], float(e["lat"]), float(e["lon"]), e["nombre"]))
    if len(muni) < 2000:
        fallo("faltan municipios en el Nomenclátor del IGN")
    munis = [dict(m, an=anillos(m["d"])) for m in dib["municipios"]]
    for m in munis:
        xs, ys = [p[0] for r in m["an"] for p in r], [p[1] for r in m["an"] for p in r]
        m["bb"] = (min(xs), min(ys), max(xs), max(ys))

    filas, vistos = [], set()
    for r in crudo:
        g = r["geolocalizacion"] or {}
        lon, lat = g.get("lon"), g.get("lat")
        if lon is None or not (-7.3 < lon < -1.6 and 39.9 < lat < 43.4):
            fallo("coordenadas fuera de Castilla y León: " + r["nombre_de_la_presa_balsa"])
        x, y = (lon - LON0) * K * ESC, (LAT0 - lat) * ESC
        c = [m for m in munis if m["bb"][0] <= x <= m["bb"][2] and m["bb"][1] <= y <= m["bb"][3] and dentro(m["an"], x, y)]
        m = c[0] if c else min(munis, key=lambda q: math.hypot(q["cx"] - x, q["cy"] - y))
        linde = alalinde(m["an"], x, y)
        nombre = natural(r["nombre_de_la_presa_balsa"])
        i = slug(nombre)
        while i in vistos:
            i += "-2"
        vistos.add(i)
        v, h, s, l = num(r["capacidad_util"]), num(r["altura_desde_la_cota_de_cimentacion"]), num(r["superficie_embalse_nivel_normal"]), num(r["longitud_de_coronacion"])
        loc, pr, av = titulo(r["municipio"]), COD[r["provincia"]], []
        # Junto a una linde (menos de 250 m) manda el municipio que declara el inventario
        decl = [q for q in munis if slug(q["nombre"]) == slug(loc)]
        lejos = 0
        if decl and decl[0] is not m:
            lejos = alalinde(decl[0]["an"], x, y)
            if lejos < 0.25:
                m, lejos = decl[0], 0
        if v and s and h and v * 100 / s > h:
            av.append(["cifras", "Volumen, superficie y altura no encajan: con %s hm³ en %s ha, la profundidad media sería de %s m, más que la altura declarada (%s m). Puede ser un error o que esté excavada en el terreno. Su volumen no se suma en los totales."
                       % tuple(str(n).replace(".", ",") for n in ("%g" % v, "%g" % s, "%.1f" % (v * 100 / s), "%g" % h))])
        if m["id"][:2] != pr and linde > 0.2:
            if m["nombre"].upper() == loc.upper():
                av.append(["provincia", "El inventario la asigna a %s, pero %s está en %s. Aquí se cuenta en %s." % (PROV[pr], m["nombre"], PROV[m["id"][:2]], PROV[m["id"][:2]])])
                pr = m["id"][:2]
            else:
                av.append(["provincia", "El inventario la sitúa en %s (%s), pero sus coordenadas caen en %s (%s)." % (loc, PROV[pr], m["nombre"], PROV[m["id"][:2]])])
        elif lejos:
            av.append(["municipio", "El inventario la asigna a %s, pero sus coordenadas caen en %s, a %s km de ese término." % (decl[0]["nombre"], m["nombre"], ("%.1f" % lejos).replace(".", ","))])
        # Las UTM del inventario están en ED50 (unos 230 m de diferencia con ETRS89); las geográficas son correctas.
        ex, ey = utm30(lon, lat)
        maf = titulo(r["municipios_afectados_por_la_transformacion"])
        filas.append({"id": i, "n": nombre, "no": r["nombre_de_la_presa_balsa"], "g": grupo(r["tipo_de_presa_balsa"]), "t": frase(r["tipo_de_presa_balsa"]), "p": pr,
                      "m": m["id"], "mn": m["nombre"], "li": round(linde, 2), "loc": loc, "maf": maf, "mr": riega(maf, lat, lon, muni, entidades),
                      "ti": particular(r["titular_de_la_presa_balsa"]), "co": particular(r["titular_de_la_concesion"]), "pm": particular(r["promotor"]),
                      "cu": titulo(r["cuenca_hidrografica"]), "r": natural(r["rio"]), "v": v, "s": s, "h": h, "l": l or None,
                      "lon": round(lon, 6), "lat": round(lat, 6), "ux": r["coordenadas_utm_x"], "uy": r["coordenadas_utm_y"], "ex": ex, "ey": ey, "av": av})
    for i, a1 in enumerate(filas):
        for b in filas[i + 1:]:
            d = math.hypot(a1["ux"] - b["ux"], a1["uy"] - b["uy"])
            if d < 20:
                for p, q in ((a1, b), (b, a1)):
                    p["av"].append(["posicion", "Está a %d m de «%s», con otra superficie y otro volumen: una de las dos posiciones parece errónea." % (round(d), q["n"])])

    # Concentraciones parcelarias de los municipios que tienen alguna infraestructura
    c = zon["cols"]
    it, ii, iff = c.index("titulo"), c.index("id"), c.index("fase")
    zt = {str(z[ii]): (titulo(z[it]), z[iff]) for z in zon["zonas"]}
    con = {}
    usados = {f["m"] for f in filas} | {q[1] for f in filas for q in f["mr"]}
    for zid, vs in vin["zonas"].items():
        for q in vs:
            if q["codmun"] in usados and zid in zt and [zid, zt[zid][0]] not in con.setdefault(q["codmun"], []):
                con[q["codmun"]].append([zid, zt[zid][0]])
    for k in con:
        con[k].sort(key=lambda z: z[1])

    os.makedirs(SALIDA, exist_ok=True)
    ant = os.path.join(SALIDA, "comprobado.json")
    ant = leer(ant) if os.path.exists(ant) else {}
    # Con un archivo local no se ha consultado la fuente: se conservan las fechas de la última lectura
    local = os.path.exists(a.archivo)
    fecha, portal = (ant.get("fecha", ""), ant.get("portal", "")) if local else (date.today().isoformat(), fecha_portal() or ant.get("portal", ""))

    def guarda(n, texto):
        with open(os.path.join(SALIDA, n), "w", encoding="utf-8") as f:
            f.write(texto)

    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    guarda("inventario.json", "[\n" + ",\n".join(js(f) for f in filas) + "\n]\n")
    guarda("concentraciones.json", js(con))
    guarda("municipios.json", "[\n" + ",\n".join(js([m["id"], m["nombre"], m["cx"], m["cy"]]) for m in munis) + "\n]\n")
    guarda("lindes.json", js([m["d"] for m in munis]))
    guarda("provincias.json", js([[p["id"], PROV[p["id"]], p["d"]] for p in dib["provincias"]]))
    guarda("comprobado.json", js({"fecha": fecha, "registros": len(filas), "portal": portal, "concentra": zon.get("actualizado")}))
    print(len(filas), "registros ·", sum(bool(f["av"]) for f in filas), "con aviso ·", len(con), "municipios con concentraciones")


if __name__ == "__main__":
    main()
