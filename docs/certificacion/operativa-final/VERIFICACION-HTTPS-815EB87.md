# Verificación de la candidata cerrada

El despliegue privado `dep-dcjodju1egvs73cbvdug` está activo en `b6e6e848f27fb59fe4bed2f3aa65165050f7c07f`. GitHub compara ese commit con `815eb87d228c70035b0c61d65c44ac769d53a9ef` y solo encuentra tres archivos de certificación en .github y dos documentos. El árbol de ejecución coincide. `TROFEU_PUBLIC_VIEW` y `TROFEU_PUBLIC_SQUADS` se fijaron en `off`. La reversión privada conservada es `c320b50`, despliegue `dep-dcjgqsm1egvs73bjjskg`.

[Despliegue actual](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjodju1egvs73cbvdug) · [Punto de reversión](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjgqsm1egvs73bjjskg)

## HTTPS real en el despliegue activo

La ejecución 50597855023 cotejó byte a byte el HTML convertido por Render, tras normalizar el arranque dinámico, y los módulos de Actas, Premios y Quiz. SHA-256 del HTML normalizado: `74b94a0d507b48016f2d353d36ab91dae2f2b3be3e54e300d91152220524fe0c`. La salud respondió en 184,5 ms. Se comprobó HTTP 401 anónimo en nueve rutas GET, incluidas las plantillas, y en HEAD de portada. El calendario (145 partidos, 53 equipos, nueve campos y clasificación inicial de los once grupos) pasó el cotejo y su ETag produjo 304 sin cuerpo. Hubo siete lecturas concurrentes al primer intento, máximo 549 ms. El operador autenticado pudo leer su acta, recibió 403 en acta ajena y en Premios de Dirección. Demostración también denegó Premios.

Una segunda sonda confirmó de nuevo 401, calendario, caché y permisos de campo, con máximo 168 ms en siete lecturas. Su comparación de HTML usaba un checkout histórico. La diferencia de longitud y primera posición coincidió con la adición de 92 bytes de CSS de la candidata. Las pruebas autenticadas de Dirección y de las once sesiones reales quedaron sin credenciales de ensayo y el workflow global figura fallido. Dirección ya validó físicamente la impresión en la versión anterior; el código de impresión se conserva.

[Certificación del contenido HTTPS exacto](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50597855023) · [Segunda sonda](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50552107076/attempts/2)

## Protección, compatibilidad y apertura

Los recuentos y la huella de los partidos coincidieron antes y después (145 partidos, 53 equipos, nueve asignaciones, cero eventos y cero votos). RLS está activa en jugadores, técnicos y votos. Ninguna de esas tablas concede SELECT directo a anon o authenticated. Las plantillas quedan cerradas en la configuración pública. Solo se usaron consultas agregadas o de metadatos en Supabase.

La candidata mantiene el banco y la lógica del Quiz. El rediseño sigue en `trabajo/rediseno-quiz`; los blobs del banco y la selección/puntuación coinciden en ambas ramas. La combinación provisional con el rediseño no tuvo conflictos y pasó las tres pruebas Node del banco y el recorrido Chromium de cinco idiomas, cinco tamaños, puntuación persistente y recuperación. Se utilizó un árbol temporal, sin integrar ni desplegar el rediseño. Los recorridos de Mi Trofeu, Quiz e idiomas se verificaron con Chromium y WebKit aislados, no como una sesión interactiva nueva sobre Render. No se repitió la carga de escritura contra el entorno oficial.

[Pruebas de navegador](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50554888709) · [Matriz de la candidata y evidencias de estrés](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/3c94fa8/docs/certificacion/operativa-final/AUDITORIA-FINAL-APERTURA.md)

Tras autorización, habilitar el modo de apertura con una fecha RFC3339, mantener plantillas en off y comprobar que el proceso arranca cerrado. Abrir desde la sesión de Dirección. Verificar una sesión pública sin cookies privadas, un operador y Dirección desde red externa. Cerrar mediante el control autenticado y verificar 401 público con personal operativo. Si falla el control, aplicar la reversión privada; la suspensión de Render queda como corte de emergencia que también interrumpe al personal. La apertura y el cierre en Render se reservan para la ventana autorizada. [Procedimiento exacto](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/3c94fa8/docs/certificacion/operativa-final/CIERRE-APERTURA-SEGURA.md)
