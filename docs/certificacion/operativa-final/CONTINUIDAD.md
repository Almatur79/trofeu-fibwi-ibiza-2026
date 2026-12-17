# Continuidad del marcador y de las actas

Versión privada `5e1810035eec77b43106e808edf09d5c9b5c31af`, despliegue Render `dep-dchq980n74is73amdeng`. El punto de reversión es `trofeu-restauracion-antes-continuidad`.

- El marcador elige un intervalo de 15 a 30 segundos. Pausa el sondeo automático en pestañas ocultas y en sesiones privadas. Los errores aumentan la espera con variación aleatoria y respetan Retry-After dentro del margen admitido por la pasarela.
- El marcador conserva la última copia válida en pantalla y muestra su hora de Ibiza. El servidor comprime las copias nuevas y devuelve HTTP 304 sin cuerpo cuando el inventario y los resultados siguen iguales. Conserva el limitador de espectadores y la capacidad reservada para inicio de sesión y operaciones privadas.
- El envío guarda primero una entrada local asociada a la cuenta. Los acontecimientos conservan su identificador y los cambios de estado conservan la revisión original del partido. Los conflictos quedan para cotejo manual. Tras reconectar, el navegador reintenta los fallos transitorios de forma escalonada. La confirmación se presenta tras la respuesta del servidor.
- La protección de transferencia reduce el consumo. La cuota mensual se comparte con otros recursos del espacio de Render y el conector no permite fijar un tope duro para ese total. La prioridad opera dentro de la capacidad de la instancia. Sigue vigente el límite observado en ráfagas extremas.

Pruebas dirigidas: seis pruebas Node, siete Go con detector de carreras, Chromium a 390 px con cinco idiomas, una interrupción de la copia pública y una respuesta perdida durante el envío de un gol ficticio. El reenvío del navegador conservó el mismo identificador. Se comprobó el calendario de 145 partidos en el navegador de ensayo. No se repitió el simulacro de carga.

[Comprobación HTTPS de la versión desplegada](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50016031361) · [Procedimiento de contingencia](CONTINGENCIA.md)
