# Balsas de Riego CyL

**https://marpozal.github.io/balsasderiegocyl/**

Web de las presas, balsas y azudes de regadío de Castilla y León, con los datos abiertos de la Junta. Hermana de Concentra CyL y pensada para publicarse gratis en GitHub Pages.

## Qué hay en la carpeta

- `index.html`: la web entera (diseño, mapa, buscador, fichas, gráficos). Está hecha por vistas, no como una página larga.
- `data/`: datos generados por los scripts. No se editan a mano.
- `scripts/construir.py`: descarga el inventario del portal, limpia la escritura de los nombres, calcula el municipio por coordenadas, busca qué municipios riega cada infraestructura, pasa las UTM de ED50 a ETRS89, marca los datos que no encajan y lo cruza con las zonas de Concentra CyL.
- `scripts/obras.py`: lee las fichas de obra de la Junta que tienen que ver con presas y balsas. Copia sus datos tal cual. La tabla `OBRAS` dice, a mano y según el texto de cada ficha, con qué infraestructura tiene que ver cada una.
- `scripts/ortofotos.py`: comprueba de qué años hay foto aérea del IGN sobre cada infraestructura, para el «antes y después».
- `scripts/plan_balsas.py`: convierte el Excel del Plan de Balsas en `data/plan-balsas.json`. Se usa a mano, solo cuando salga un listado nuevo.
- `scripts/regadio.py`: copia de Concentra CyL las hectáreas de regadío de cada municipio y comprueba que tengan la forma esperada.
- `scripts/csp.py`: añade la política de seguridad al publicar.
- `404.html`: página para direcciones que no existen.
- `lib/`: Leaflet 1.9.4 (licencia BSD-2). `fonts/`: Fraunces y Source Sans 3 (licencia OFL).
- `.github/workflows/publicar.yml`: publica al subir cambios. El día 3 de cada mes, y cuando se lanza a mano, antes vuelve a leer las fuentes.

## Direcciones

- Vistas: `#mapa` (la de entrada), `#cifras`, `#umbral`, `#obras`, `#ganado`, `#solicitudes`, `#titulares`, `#fuentes`, `#calidad` y `#metodologia`.
- Fichas: `#b-` infraestructura, `#m-` municipio (código INE), `#t-` titular y `#o-` obra.
- Filtros: van en la dirección (`?provincia=37&umbral=si`), así que cualquier búsqueda se puede guardar o compartir.

## Buscadores

La web lleva `<meta name="robots" content="noindex">`: pide a Google y a los demás que no la muestren. Sigue siendo pública para quien tenga la dirección. Para que aparezca, basta con quitar esa línea de `index.html`.

## De dónde salen los datos

| Dato | Fuente oficial |
| --- | --- |
| Presas, balsas y azudes, y municipios que riegan | [Inventario de presas y balsas](https://analisis.datosabiertos.jcyl.es/explore/dataset/datospresas/), Junta de Castilla y León (CC BY 4.0) |
| Obras | [Obras de infraestructuras agrarias](https://agriculturaganaderia.jcyl.es/web/es/desarrollo-rural/obras-infraestructuras-agrarias.html), Consejería de Agricultura, Ganadería y Desarrollo Rural |
| Balsas para el ganado y los incendios | [Listado de priorización del Plan de Balsas](https://comunicacion.jcyl.es/web/jcyl/binarios/475/791/LISTADO%20PRIORIZACI%C3%93N%20PLAN%20BALSAS.xlsx?blobheader=application%2Fvnd.openxmlformats-officedocument.spreadsheetml.sheet&blobheadername1=Cache-Control&blobheadername2=Expires&blobheadername3=Site&blobheadervalue1=no-store%2Cno-cache%2Cmust-revalidate&blobheadervalue2=0&blobheadervalue3=Portal_SalaPrensa&blobnocache=true) (Excel de la Junta, mayo de 2024) y [página del plan](https://agriculturaganaderia.jcyl.es/web/es/desarrollo-rural/plan-balsas.html) |
| Fotos aéreas | [PNOA](https://pnoa.ign.es/), Instituto Geográfico Nacional (CC BY 4.0) |
| Límites municipales y Nomenclátor | Instituto Geográfico Nacional (CC BY 4.0) |
| Regadío de cada municipio | [Superficies de cultivos municipales](https://analisis.datosabiertos.jcyl.es/explore/dataset/superficies-de-cultivos-municipales/), Junta de Castilla y León (CC BY 4.0) |
| Agua por hectárea | [Plan Hidrológico del Duero](https://www.miteco.gob.es/content/dam/miteco/es/agua/temas/planificacion-hidrologica/normativa_ph_duero_tcm30-552973.pdf), apéndice 7.5 |

## Puesta en marcha (una vez)

1. Crea en GitHub un repositorio **público** y sube todo el contenido, incluida la carpeta `.github`.
2. **Settings › Pages › Build and deployment › Source: GitHub Actions**.
3. Pestaña **Actions** › «Actualizar y publicar» › **Run workflow**.

## Reglas de los datos

- Ninguna cifra se corrige: si algo no encaja, se avisa. Los volúmenes que no encajan con su superficie y altura no se suman en los totales.
- Los titulares que son personas físicas se publican como «Titular particular». El inventario original no se guarda en el repositorio porque contiene un nombre.
- Solo se muestran datos de organismos públicos, con enlace a su fuente. Lo que calcula la web se dice donde aparece.
- Las fotos de las fichas de obra necesitan permiso de la Junta: no se copian, se enlaza a la ficha.
- `scripts/obras.py` respeta el `robots.txt` de la Junta: lee la página de obras, la primera página de su buscador y las fichas, con una pausa entre una y otra.
- Cada fuente se lee por su cuenta. Si una falla o cambia de formato, sus datos no se tocan, GitHub avisa por correo y la web se publica con los últimos buenos.

## Privacidad

Sin cookies ni analítica. Solo se piden imágenes al IGN o a ITACyL si el visitante pide «Ver desde el aire» o «Comparar fotos», o elige satélite, topográfico o zonas regables.
