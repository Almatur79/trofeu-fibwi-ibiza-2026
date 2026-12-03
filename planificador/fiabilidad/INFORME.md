# Auditoría de fiabilidad · Trofeu fibwi Ibiza 2026

**Decisión: publicación bloqueada hasta verificar el despliegue definitivo.** Las pruebas siguientes se ejecutaron sobre copias locales aisladas con el esquema Supabase reconstruido. El proyecto alojado, la rama principal y la aplicación pública no se modificaron.

## Referencia deportiva

Contrasté las duraciones, los formatos, el mínimo de partidos, los desempates, la puntuación disciplinaria y las tandas con el reglamento publicado por la organización. El documento público contempla siete categorías. La edición aprobada para esta aplicación comprende seis. La firma de la versión operativa debe identificar esa diferencia y la lista cerrada de equipos y categorías. Los recorridos verificados cumplen el mínimo de cinco partidos por equipo. Las reglas de elegibilidad, equipación y acreditación deben comprobarse con las actas del Comité y con los censos que aún no forman parte del inventario de la aplicación. [Reglamento oficial](https://www.trofeuibiza.com/_files/ugd/e7f2df_8764b4c0981a42d0aaa7d94786fc559c.pdf)

El oráculo lee el inventario y los horarios como datos. Calcula la clasificación a partir de listas normalizadas de rivales, recorre el cuadro por fuentes y ganadores o perdedores, y comprueba los partidos posibles sin importar funciones del planificador ni OR-Tools. La suite compara a continuación ese resultado con la implementación de la aplicación. Los desplazamientos deportivos, el máximo de tres partidos al día, las ventanas, la pausa operativa, el calentamiento y las dos protecciones especiales se tomaron de las condiciones organizativas aprobadas.

## Resultados ejecutados

| Prueba | Alcance y resultado |
| --- | --- |
| Calendario independiente | 146 partidos, 51 equipos, seis categorías, seis instalaciones, 373 recorridos distintos por equipo y puesto. Cada recorrido tiene entre cinco y siete partidos y como máximo tres por día. Comprobados duración, reservas, 5 minutos libres, franjas, dependencias, descansos, rotación, incompatibilidad de terrenos, fechas CET, CD Génova y CE Cide. Tres modificaciones sintéticas activaron respectivamente los controles de CE Cide, CD Génova y formato de terreno. |
| Escenarios de clasificación | 10.000 grupos con semilla fija. Empates completos y múltiples, recorte de diferencia a nueve goles, amonestaciones, minitabla, menor número de goles encajados, partidos parciales y errores en las tandas. |
| Simulación matemática | 80 torneos con resultados y clasificaciones diferentes. Cada torneo cubrió 146 encuentros y comparó la identidad de ambos rivales con el oráculo antes de resolver cada eliminatoria. |
| Simulación HTTP y PostgreSQL | Dos torneos completos en copias independientes. Ambos cerraron 146 partidos, resolvieron 32 eliminatorias y completaron las seis finales. Se invirtieron ganadores y resultados de las tandas entre las dos ejecuciones. Tras el recuento se probó una resolución del Comité que sustituyó un marcador por 3–0. |
| Roles y seguridad | Los seis roles se autenticaron con GoTrue local. Se ensayaron campo asignado y ajeno, publicación frente a edición de competición, control de roles, auditoría y contenidos separados. Los roles API carecen de escritura directa y de ejecución de las antiguas RPC de actas. El usuario operativo tampoco puede borrar o alterar la auditoría ni editar la acción del historial. |
| Actas y clasificación | Carrera entre dirección y competición sobre una revisión del calendario y entre dirección y campo al iniciar una misma acta. En cada carrera solo se confirmó una operación. Se probó un sorteo múltiple con referencia obligatoria, la retirada de un clasificado al reabrir el partido de origen, la reasignación al cerrarlo y el rechazo de la reapertura una vez iniciado el cruce. |
| Fallos de conexión y servicios | Chromium perdió la respuesta de un gol después de que se guardara, recargó la página y reenvió la anotación con el mismo identificador. Se conservó un gol y un evento. Se cortó por separado la conexión de ensayo hacia Auth y PostgreSQL. Las operaciones afectadas devolvieron 503, y la vuelta a servicio conservó la revisión. |
| Publicación atómica | Un disparador de ensayo forzó un fallo a mitad de la actualización. Se conservaron cero horarios nuevos, cero versiones y cero entradas de auditoría parciales. Se retiró el disparador temporal antes de proseguir. |
| Copia y restauración | Se restauró un volcado operativo en otra base local. La comprobación de integridad encontró 146 resultados, 3 eventos, 365 cambios auditados, una versión y dos rectificaciones. Se compararon el marcador privado, el publicado y el último registro de auditoría. Una reversión sin actividad archivó 147 estados, incluido el anterior a la reversión. Se comprobó que la API carecía de acceso al archivo. |
| Navegación y accesibilidad | Chromium a 390, 768 y 1280 píxeles. Teclado, cinco idiomas, entrada y salida del panel, ausencia de desbordamiento e imágenes. Axe en la pantalla pública móvil detectó primero una imagen sin texto alternativo. Tras corregirla arrojó cero incidencias en esa vista. Las pantallas fueron emuladas. |
| Regresión y cobertura | 16 pruebas Node, 13 pruebas de integración SQLite con ramas instrumentadas, cinco pruebas del oráculo y una prueba de pasarela Go. Cobertura combinada del servicio Python y cinco módulos instrumentados: 76% de sentencias y ramas combinadas. Acta 91%, adaptador 88%, competición 87%, modelo 89% y servidor 70%. No es cobertura exhaustiva de los repositorios históricos, JavaScript o SQL. |
| Revisión estática | Bandit inspeccionó Python en `planificador/`. Emitió 10 avisos medios y 53 leves, sin avisos altos. Los medios se revisaron localizando URLs fijas o configuración HTTPS validada y generación de SQL a partir de inventario versionado o valores booleanos del ensayo. Los leves incluyen aserciones de pruebas y lanzamiento del solver con argumentos fijos. El análisis estático no acredita ausencia de defectos. |

## Carga local

Prueba de carga de una petición anónima por cliente, todos liberados por la misma barrera de arranque. Se comparó el hash de cada respuesta válida con la instantánea preparada. Una máquina aislada, 2 CPU de cuota, 8 GiB de memoria límite, conexiones de loopback y caché previamente calentada. Tras detectar el límite del servidor Python directo, se ensayó la pasarela Go con compresión y un cupo separado de operaciones privadas.

| Clientes simultáneos | Servicio Python directo, HTTP 200 | Pasarela final, HTTP 200 | p95 válido final |
| ---: | ---: | ---: | ---: |
| 100 | 100/100 | 100/100 | 18,1 ms |
| 500 | 500/500 | 500/500 | 137,0 ms |
| 1.000 | 128/1.000 | 1.000/1.000 | 212,6 ms |
| 2.500 | 128/2.500 | 2.500/2.500 | 812,7 ms |
| 5.000 | 128/5.000 | 5.000/5.000 | 1.454,2 ms |

El exceso de peticiones directas obtuvo 503. Con la pasarela, el máximo ensayado fue 5.000 lecturas anónimas simultáneas. Este ensayo mide una ráfaga local de una instantánea comprimida. No mide la capacidad de TLS público, tráfico sostenido, redes móviles ni 5.000 escrituras simultáneas. En tres ráfagas mixtas, respondieron las 15.000 lecturas públicas y las 18 privadas autenticadas. El mayor p95 público de esas ráfagas fue 1.698,7 ms. La lectura privada más lenta fue de 752,5 ms. [Mediciones sin secretos](CARGA.json)

## Defectos, cambios y riesgo residual

| Nivel | Hallazgo | Corrección o condición pendiente |
| --- | --- | --- |
| Crítico | El órgano de dirección podía confirmar a mano un orden que contradecía criterios deportivos ya resueltos. | Se limita la permuta a posiciones de un mismo empate pendiente. Se registra la referencia del sorteo y el orden. Probados el rechazo y la publicación de un sorteo válido. |
| Crítico | La interfaz podía perder el identificador de un evento al recargar después de una respuesta perdida. | Se conserva un identificador ligado a una huella por sesión de pestaña, sin almacenar el token. Probado con respuesta perdida después de confirmar el gol. Al cerrar la pestaña se usa el procedimiento de conciliación. |
| Grave | La clasificación mostrada podía diferir del orden adoptado por el Comité. Una lectura separada por tabla podía mezclar revisiones. | Instantánea única con clasificación proyectada, y comprobación del inventario. El autor y las referencias privadas permanecen en el historial restringido. |
| Grave | El servidor directo rechazaba buena parte de las ráfagas desde 1.000 clientes. | Pasarela local y compresión probadas a 5.000 lecturas. El ensayo final con la red y certificados del despliegue sigue pendiente. |
| Grave | Un resultado técnico de un partido con acta de eventos requería alterar el dato deportivo sin una resolución específica. | Registro de incomparecencia, equipación o inferioridad aplicable por dirección, con referencia, informe anterior y controles de dependencia. El 3–0 por equipación se ejecutó en las dos simulaciones. El supuesto de inferioridad en F7 requiere revisión del Comité. |
| Grave | El historial del partido no conservaba en la base una comparación inmutable de cada estado anterior y posterior. | Disparador transaccional, auditoría privada y revocación de modificación al usuario operativo. Se conciliaron 365 cambios en la restauración. |
| Moderado | Tandas numéricamente incompatibles con la muerte súbita. | Se rechazan diferencias distintas de uno si alguna cifra excede cinco y se rechazan empates o ausencia de penaltis. Se verificaron casos válidos e inválidos. El orden de lanzamiento se sigue registrando en el acta arbitral. |
| Moderado | Faltaba texto alternativo en la imagen de cabecera. | Se añadió y se repitió Axe. |
| Moderado | Las caídas de PostgreSQL se confundían con un fallo interno. | Respuesta 503, timeout de conexión y de sentencia. Se ensayó la recuperación sin cambio de revisión. |
| Leve | Texto privado heredado en castellano y controles accesibles pendientes de revisión manual extensa. | Las cinco selecciones de idioma y la navegación probada funcionan. Queda la revisión de traducción completa del panel privado y de ayudas con tecnologías asistivas reales. |

## Criterios de autorización

1. Cero defectos críticos o graves abiertos en el entorno definitivo. Debe volver a pasar el oráculo con el mismo inventario, todas las pruebas de rectificación, recuperación y permisos, y la revisión del reglamento de la edición por el Comité.
2. En la infraestructura que se vaya a usar, verificar el perfil vigente de 500 usuarios simultáneos y el pico extraordinario de 1.000 con TLS y dispositivos externos, con operadores concurrentes. Para autorizar, exigir al menos 99,9% de lecturas correctas y p95 de lectura inferior a 2 segundos al nivel previsto. Las escrituras autorizadas deben quedar confirmadas una vez o rechazar el conflicto sin pérdida. La ráfaga local cumple el objetivo de lectura. El ensayo sostenido definitivo sigue pendiente. [Perfil vigente](CAPACIDAD-OPERATIVA.md)
3. Verificar inicio de sesión, permisos, accesibilidad básica y navegación en al menos un ordenador, una tablet y un móvil físicos con la configuración final. Revisar la degradación cuando no haya conexión.
4. Probar restauración y contingencia con los responsables del torneo. La copia recuperada debe cuadrar con las actas conciliadas, con cero folios sin clasificar y cero duplicados antes de restablecer las publicaciones. La restauración local está verificada y el simulacro presencial sigue pendiente.
5. Documentar la versión de aplicación, la huella del calendario, el inventario, la copia, responsables y autorización expresa. Hasta completar estos puntos, el servicio permanece en ensayo.

[Procedimiento manual de contingencia](CONTINGENCIA.md) · [Cómo reproducir las pruebas](REPRODUCIR.md)
