#!/usr/bin/env python3
"""Añade a la web publicada una política de seguridad (CSP): solo se ejecuta el código
de la propia web y solo se piden imágenes al IGN y a ITACyL (capas del mapa).
Uso: python3 scripts/csp.py _site/index.html"""
import base64, hashlib, re, sys
ruta = sys.argv[1]
html = open(ruta, encoding="utf-8").read()
html = re.sub(r'<meta name="claude:search"[^>]*>\n', "", html)  # solo sirve en la vista previa
if 'http-equiv="Content-Security-Policy"' in html:
    sys.exit("ERROR: la página ya trae una política de seguridad")
sc = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
h = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'" for s in sc)
pol = ("default-src 'self'; script-src 'self' " + h + "; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: https://www.ign.es https://servicios.itacyl.es; font-src 'self'; connect-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'; upgrade-insecure-requests")
open(ruta, "w", encoding="utf-8").write(html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="' + pol + '">', 1))
