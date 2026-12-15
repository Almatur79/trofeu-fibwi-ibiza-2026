# Correspondencia para incorporar los escudos

Inventario de los 51 identificadores de preproducción. La coincidencia exacta del nombre agrupa las inscripciones como candidatas a reutilizar un archivo. La correspondencia solo pasa a verificada al cotejar el nombre y la imagen en la web oficial o en la fuente alternativa autorizada.

| Nombre en el catálogo | Equipos vinculables por nombre exacto | Imagen y autorización |
|---|---|---|
| AD Colegio San Pedro | u9 `u9-01` | Pendiente de cotejo en la fuente |
| AD Penya Independent | u9 `u9-06` | Pendiente de cotejo en la fuente |
| At. Baleares | u11 `u11-07` | Pendiente de cotejo en la fuente |
| Blackburn Rovers FC | cadete `cad-01` | Pendiente de cotejo en la fuente |
| CD Guayarmina | u12 `u12-05` | Pendiente de cotejo en la fuente |
| CD Génova | cadete `cad-02`, u11 `u11-02` | Pendiente de cotejo en la fuente |
| CD Madre Alberta | cadete `cad-07` | Pendiente de cotejo en la fuente |
| CD Puig d'en Valls | u11 `u11-09` | Pendiente de cotejo en la fuente |
| CD Puig d'en Valls B | u11 `u11-06` | Pendiente de cotejo en la fuente |
| CD San Cayetano | infantil `inf-02` | Pendiente de cotejo en la fuente |
| CE Cide | u11 `u11-03` | Pendiente de cotejo en la fuente |
| CE Constància | infantil `inf-07` | Pendiente de cotejo en la fuente |
| CF Sant Rafel | u11 `u11-04`, u12 `u12-09` | Pendiente de cotejo en la fuente |
| Club Calcio Oldenburg | u10 `u10-ol`, u12 `u12-02` | Pendiente de cotejo en la fuente |
| Elche CF | u12 `u12-01` | Pendiente de cotejo en la fuente |
| FC Barcelona | u11 `u11-01` | Pendiente de cotejo en la fuente |
| Lokomotiv FC Academy | cadete `cad-06` | Pendiente de cotejo en la fuente |
| PE Sant Jordi | u12 `u12-08`, u9 `u9-04` | Pendiente de cotejo en la fuente |
| SCR Peña Deportiva | u11 `u11-11` | Pendiente de cotejo en la fuente |
| SCR Peña Deportiva A | u10 `u10-02` | Pendiente de cotejo en la fuente |
| SCR Peña Deportiva B | u10 `u10-03` | Pendiente de cotejo en la fuente |
| SD Ibiza | cadete `cad-08`, u11 `u11-10`, u12 `u12-07` | Pendiente de cotejo en la fuente |
| SD Portmany | u10 `u10-04`, u11 `u11-12`, u12 `u12-04`, u9 `u9-03` | Pendiente de cotejo en la fuente |
| SD Portmany A | cadete `cad-05`, infantil `inf-05` | Pendiente de cotejo en la fuente |
| SD Portmany Atlético | infantil `inf-09` | Pendiente de cotejo en la fuente |
| SD Portmany B | cadete `cad-09`, infantil `inf-11` | Pendiente de cotejo en la fuente |
| Sherdor FC Academy | cadete `cad-03`, infantil `infantil-sh`, u11 `u11-sh`, u12 `u12-06` | Pendiente de cotejo en la fuente |
| Sporting de Braga | infantil `inf-01` | Pendiente de cotejo en la fuente |
| UD Collerense | infantil `inf-06` | Pendiente de cotejo en la fuente |
| UD Ibiza | cadete `cad-04`, infantil `inf-04`, u11 `u11-05`, u12 `u12-03`, u9 `u9-02` | Pendiente de cotejo en la fuente |
| UE Sant Josep | infantil `inf-10` | Pendiente de cotejo en la fuente |
| Ultimate Madrid | u11 `u11-08` | Pendiente de cotejo en la fuente |
| Vitoria SC | u10 `u10-01` | Pendiente de cotejo en la fuente |

## Variantes que requieren cotejo

- SD Portmany, SD Portmany A, SD Portmany B y SD Portmany Atlético.
- SCR Peña Deportiva, SCR Peña Deportiva A y SCR Peña Deportiva B.
- CD Puig d’en Valls y CD Puig d’en Valls B.

Para cada archivo aprobado, registrar página de origen, URL del original, fecha, base de autorización de uso en preproducción privada, hash del original y del WebP, e identificadores de destino. La presencia de un escudo en una página externa acredita su procedencia y requiere comprobar el permiso aplicable antes de cargarlo.

## Preparación de la carga

La web oficial y el CDN no figuran en la lista de acceso del entorno Codex. La solicitud de acceso limitada a sus dominios fue rechazada por la configuración publicada. No se descargaron imágenes ni se modificó el catálogo de escudos.

Cuando se disponga de los originales, se pueden colocar en una carpeta junto a un JSON que contenga una lista de objetos con `club`, `equipos` (lista de identificadores), `archivo`, `pagina`, `original` y `permiso`. El campo `permiso` debe indicar la autorización concreta para el uso privado y su referencia. Ejecutar `python3 docs/diseno/preparar-escudos.py manifiesto.json salida` con Pillow. El script produce WebP, un registro de procedencia con huellas y un SQL transaccional para preproducción. El SQL aborta ante una discrepancia o un escudo previo diferente.
