# Candidata privada con el Quiz integrado

**Apta para revisión en preproducción privada. La publicación queda condicionada al cierre de las comprobaciones de autenticación y capacidad descritas abajo y a la autorización de Dirección.**

Render sirve el commit `42cfa5023da94dc84b8d0c2521aad60290f1538d` en `dep-dcjoohcs728c73940a30`. La revisión requiere la invitación existente. El punto de restauración `b6e6e848f27fb59fe4bed2f3aa65165050f7c07f` está marcado con la etiqueta `trofeu-restauracion-pre-quiz` y corresponde al despliegue `dep-dcjodju1egvs73cbvdug`. Si se requiere revertir, usar ese despliegue en Render con ambos indicadores de acceso público desactivados y verificar que una petición anónima sigue recibiendo HTTP 401. La reversión se realiza sobre el código desplegado. [Preproducción](https://trofeu-ibiza-preproduccion.onrender.com/) · [Despliegue](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjoohcs728c73940a30) · [Restauración](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjodju1egvs73cbvdug)

| Área | Evidencia |
|---|---|
| Competición | 1.000 torneos completos, 145.000 partidos y 11.000 clasificaciones cotejadas con un cálculo independiente. Sub-11: 334 escenarios de A, 333 de B y 333 de C. La suite matemática adicional ejecutó 10.000 casos de clasificación del inventario de referencia, incluidos 323 con empates absolutos. |
| Premios y recuperación | Tres ensayos específicos sumaron 870 votos ficticios y 18 confirmaciones. Pasaron 7 pruebas específicas de PostgreSQL, incluidas denegaciones, votos duplicados, rectificación y empates. La restauración independiente cotejó 30 tablas por huella y recuento. |
| Regresión | 141 pruebas de JavaScript, 30 pruebas Python de planificación y fiabilidad y 14 pruebas Go con detector de carreras, todas superadas. |
| Navegación automatizada | Chromium y WebKit probaron el Quiz en castellano, catalán, inglés, portugués y uzbeko a 320, 390, 820, 844 y 1.440 px. Los recorridos también cubrieron calendario, favoritos, clasificaciones, cruces, equipo sin plantilla y turismo. Chromium comprobó premios, impresión lógica, continuidad y patrocinadores. Se corrigió el ancho de «Clasificación» a 320 px y se verificó la geometría del texto en WebKit. |
| HTTPS de Render | El HTML normalizado y tres módulos coinciden con la candidata. El navegador completó el Quiz en los cinco idiomas y cinco tamaños. Sin invitación, nueve rutas GET y HEAD de portada devolvieron 401. El operador autenticado pudo consultar su acta y recibió una denegación para un campo ajeno. |
| Supabase preproducción | Consulta de solo lectura: 145 partidos, 53 equipos, 9 asignaciones, 12 cuentas, 251 jugadores, 61 técnicos, 0 eventos y 0 votos. Huella de partidos antes y después: `1e6ab86642500a3d7508788b5862963d`. RLS habilitado en jugadores, técnicos y votos, sin lectura directa para los roles `anon` y `authenticated`. |
| Continuidad | En el entorno aislado se comprobó arranque con caché fría, recuperación tras 429, protección de actas ajenas, reautenticación de las 11 sesiones simuladas, reenvíos sin duplicados y cierre de acceso público sin interrumpir al personal. La pestaña abierta conserva el calendario cargado cuando se pierde la red. Una apertura en frío requiere conectividad. |

[Registros de simulación](torneos.jsonl) · [Registros operativos](operativa-local.jsonl) · [Reproducción](REPRODUCIR.md) · [WebKit](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50599698008) · [HTTPS y privacidad](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50600066267)

## Rendimiento

El escalonado local distribuyó una solicitud por sesión en diez segundos. A 3.000 sesiones, el máximo observado fue de 9 solicitudes de espectador simultáneamente en curso. Hubo 414 HTTP 200 y 2.586 HTTP 429, sin 5xx ni fallos de transporte. La latencia p50, p95 y p99 de las lecturas aceptadas fue 0,7, 2,6 y 11,0 ms. Para las escrituras y reenvíos del mismo escalón fue 156,2, 336,8 y 351,5 ms.

En la ejecución sostenida local se realizaron 9.000 lecturas durante 60 segundos, con 2.430 HTTP 200 y 6.570 HTTP 429. Se confirmaron 11 escrituras, 11 reenvíos y 11 verificaciones posteriores. La operación más lenta tardó 389 ms. El coste de la protección de la escritura bajo este perfil es que muchas primeras lecturas de espectadores reciben 429. Chromium y WebKit comprobaron el reintento automático y la conservación de la copia válida en pantalla.

El ensayo histórico con el proxy HTTPS externo de Render y Supabase gestionado acredita otro binario, `f121468`. Procesó 3.000 lecturas y 11 escrituras con 11 reenvíos en 60,1 s, con un máximo de 20,14 s para una confirmación. [Evidencia histórica](../operativa-final/DICTAMEN-LANZAMIENTO-2026.md)

## Pendientes

- La certificación autenticada de Dirección y de las once identidades HTTPS requiere credenciales de ensayo autorizadas en el entorno protegido. GitHub confirmó el operador y las denegaciones anónimas y de demostración, y señaló que faltaba el acceso de Dirección y el paquete de cuentas.
- La carga combinada de la candidata exacta en Render y Supabase gestionado con una copia aislada queda pendiente. Los escalones de 100 a 3.000 sesiones y la recuperación se han acreditado en loopback. El acceso público permaneció cerrado.
- Las validaciones en Chromium y WebKit son automatizadas. Se conserva la validación física previa de Dirección en iPhone de la impresión de ganadores. La revisión física de la nueva presentación del Quiz en iPhone y Android se limita a abrir el reto, responder y comprobar la puntuación y la navegación inferior.
- Incorporar las plantillas pendientes conforme al procedimiento vigente y obtener la autorización de Dirección antes de abrir el acceso público.
