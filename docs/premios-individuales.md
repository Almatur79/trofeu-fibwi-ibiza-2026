# Premios individuales

## Operación

En la ficha privada de un partido finalizado, cada entrenador indica verbalmente a su responsable de campo el mejor jugador rival. El responsable selecciona uno o dos jugadores y guarda. La ficha muestra el voto guardado por cada equipo y permite rectificarlo seleccionando otro jugador. Los partidos cancelados no admiten votos.

En **Premios individuales**, Competición puede consultar las seis clasificaciones y los partidos pendientes. Administración general y Superadministración pueden confirmar a uno de los líderes de cada categoría. Los empates comparten posición. Una confirmación deja de ser válida si el jugador deja de ser líder o cambia su total de votos. Los listados para imprimir y CSV quedan en el área privada. Los archivos descargados contienen nombres y dorsales, por lo que su distribución se limita a Dirección.

## Integración y reversión

1. Confirmar que el servicio es `trofeu-ibiza-preproduccion` y la base es exclusivamente `xlazediodcplxnkusakb`.
2. Aplicar una vez `fixes/premios_individuales.sql`. La transacción comprueba la identidad de preproducción y crea el esquema privado `trofeu_awards`. No altera tablas del calendario.
3. Desplegar en el Render privado el candidato de `trabajo/premios-individuales`. Revisar previamente cualquier diferencia entre el commit activo y la base de la rama para evitar desplegar cambios ajenos.
4. Verificar el HTTPS sin sesión (denegado), como operador (solo actas de sus campos), Competición (informe sin confirmación) y Administración (informe y confirmación). Los ensayos de escritura se limitan a un entorno desechable.
5. Para revertir la aplicación, volver al despliegue Render `dep-dci1csm1egvs73e59dd0` (commit `45d7e799b697524664d1e0c99b41bb5d516eeb4f`). La versión anterior no utiliza el esquema nuevo. Conservarlo preserva todos los votos ya registrados. La eliminación física de ese esquema requeriría una autorización independiente.

## Pruebas reproducibles

Desde la raíz del repositorio:

- PostgreSQL desechable y HTTP local con sesiones ficticias:
  `docker run --rm --network none --user root -v "$PWD:/app:ro" -w /app --entrypoint bash trofeu-render-ensayo:local tests/premios_pg.sh`.
- Chromium a 320, 390, 820 y 1440 px, con API simulada: `python tests/premios_browser.py`.
- Regresión del planificador, actas pendientes y plantillas: `node --test planner-core.test.cjs tests/roster*.test.mjs tests/acta-pendiente.test.mjs`.

El ensayo del navegador utiliza jugadores ficticios. El ensayo HTTP usa el servidor real, roles de prueba y una base desechable. Falta validar físicamente Safari en iPhone y Android, y comprobar en HTTPS la nueva versión una vez desplegada.

## Comprobación desde un iPhone

1. Abrir la URL de preproducción en Safari y utilizar la invitación privada habitual.
2. En **Más → Acceso organización**, iniciar sesión con el código de Administración general. Abrir **Premios individuales** y comprobar las seis categorías, los filtros y el resumen privado. Si todavía no hay partidos finalizados, el contador debe ser cero y los ganadores aparecer pendientes.
3. Cerrar sesión desde organización. Volver a entrar con el código de un responsable de campo. Comprobar que solo aparecen partidos de su campo y que el formulario **Mejor jugador rival** queda reservado a partidos finalizados.
4. Si hay un partido real finalizado, abrir su ficha y revisar ambas listas, con dorsal, nombre y solo jugadores del rival. Para una revisión visual, dejar los selectores vacíos y salir de la ficha. Guardar únicamente votos reales.
5. Cerrar sesión al terminar. En una pestaña privada de Safari se puede consultar el enlace de demostración, si está vigente, para confirmar que no aparece el panel de premios.

La versión activa anterior se conserva como punto de restauración. Los cambios pendientes de audiencia geográfica, «Mi Trofeu» y el reto diario quedaron en `trabajo/pendientes-audiencia-inicio-quiz`; los premios se integraron sobre el contenido previamente activo.

## Resultado de integración alojada

- Render privado activo: `dep-dcj1nmbl550s73bdrksg`, SHA `fbdb8bab7fb25fffefc5a8e31f2939802da39880`. Reversión: `dep-dci1csm1egvs73e59dd0`.
- Regresión del candidato: 124 pruebas JavaScript, 7 PostgreSQL/HTTP desechables, pasarela Go con detector de carreras y Chromium a 320, 390, 820 y 1440 px.
- Supabase después del despliegue: 145 partidos, 53 equipos, 227 jugadores y 56 técnicos. Huellas de plantillas idénticas. Cero votos y ganadores. RLS activa y acceso directo denegado.
- [Ensayo HTTPS 50451427285](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50451427285): operador de campo autenticado, aislamiento de campos, informe denegado al operador y rutas denegadas sin invitación y en demostración. La única comprobación del ensayo sin completar corresponde a Dirección porque el secreto disponible pertenece a un operador.
- Para completar la comprobación automatizada, añadir `TROFEU_PREMIOS_ADMIN_CODE` en el entorno protegido de GitHub `cuentas-preproduccion`, con un código personal de Administrador general. La invitación y el código del operador se reutilizan. Eliminar solo el secreto nuevo cuando concluya la comprobación. El ensayo no guarda votos ni confirma ganadores.
