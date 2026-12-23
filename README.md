# Balsas de Riego CyL

**https://marpozal.github.io/balsasderiegocyl/**

Web de las presas, balsas y azudes de regadío de Castilla y León, con los datos abiertos de la Junta. Hermana de Concentra CyL y pensada para publicarse gratis en GitHub Pages.

## Qué hay en la carpeta

- `index.html`: la web entera (diseño, mapa, buscador, fichas, gráficos).
- `data/`: datos generados por `scripts/construir.py`. No se editan a mano.
- `scripts/construir.py`: descarga el inventario del portal, limpia la escritura de los nombres, calcula el municipio por coordenadas, pasa las UTM de ED50 a ETRS89, marca los datos que no encajan y lo cruza con las zonas de Concentra CyL.
- `scripts/csp.py`: añade la política de seguridad al publicar.
- `404.html`: página para direcciones que no existen.
- `lib/`: Leaflet 1.9.4 (licencia BSD-2). `fonts/`: Fraunces y Source Sans 3 (licencia OFL).
- `.github/workflows/publicar.yml`: comprueba los datos el día 3 de cada mes y publica. También se ejecuta al subir cambios.

## Puesta en marcha (una vez)

1. Crea en GitHub un repositorio **público** y sube todo el contenido, incluida la carpeta `.github`.
2. **Settings › Pages › Build and deployment › Source: GitHub Actions**.
3. Pestaña **Actions** › «Actualizar y publicar» › **Run workflow**.

## Reglas de los datos

- Ninguna cifra se corrige: si algo no encaja, se avisa. Los volúmenes que no encajan con su superficie y altura no se suman en los totales.
- Los titulares que son personas físicas se publican como «Titular particular». El inventario original no se guarda en el repositorio porque contiene un nombre.
- Si el portal cambia sus campos o devuelve pocos registros, la actualización se para, GitHub avisa por correo y la web se publica con los últimos datos buenos.

## Privacidad

Sin cookies ni analítica. Solo se piden imágenes al IGN o a ITACyL si el visitante elige satélite, topográfico o zonas regables.
