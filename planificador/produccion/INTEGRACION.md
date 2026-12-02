# Operación integrada en Supabase

La fase de fiabilidad añade un [informe de aceptación](../fiabilidad/INFORME.md) y un [procedimiento de contingencia](../fiabilidad/CONTINGENCIA.md).

Esta versión incorpora la aplicación y sus operaciones deportivas en una copia de la estructura alojada. En modo `--integrated`, Supabase Auth verifica la sesión. El servidor obtiene la identidad UUID, consulta los roles y asignaciones de la base y vuelve a comprobarlos dentro de la transacción de escritura. Los navegadores reciben únicamente el token de su sesión. El usuario PostgreSQL del servidor se limita al rol técnico `trofeu_worker`. Las claves administrativas permanecen fuera del código y del navegador.

## Capacidad por rol

| Rol | Operaciones |
| --- | --- |
| superadmin | Dirección, contenidos, roles de cuentas existentes y asignaciones de campo. Las cuentas se crean en Supabase Auth. |
| admin | Calendario, publicación, actas, resultados, incidencias, reapertura auditada y confirmación de clasificaciones. |
| competition | Borrador, restauración de borrador, resultados, dorsales, cierres y reorganización. La publicación y las rectificaciones de actas cerradas quedan reservadas a dirección. |
| field_operator | Actas, penaltis, eventos, dorsales anónimos e informes de incidencias, dentro de los campos autorizados. Un informe no cierra un campo por sí solo. |
| communication | Noticias y avisos, con borrador y publicación. |
| advertising | Patrocinadores y promociones, con borrador y publicación. Los bloques institucionales existentes se conservan. |

La cuenta usa un rol operativo efectivo. Si tiene varios, se priorizan en el orden de la tabla. Conviene asignar perfiles operativos separados cuando una persona deba probar distintas interfaces.

## Publicación y cambios durante el torneo

1. **Planificador** permite editar y validar el borrador, guardar cambios, revisar el historial y recuperar versiones. **Publicar calendario** requiere confirmación de dirección. La operación actualiza en una sola transacción los 146 horarios, la versión y el historial. Los horarios de partidos con actividad se protegen frente a relanzamientos.
2. **Incidencias de campo** recoge intervalos con descripción. Competición puede incorporarlos como cierres del borrador y solicitar **Reorganizar**. OR-Tools CP-SAT se ejecuta en el servidor Python con límites de búsqueda. El nuevo borrador pasa el verificador deportivo y el control de revisión antes de guardar. La publicación sigue reservada a dirección.
3. El marcador y la agenda tienen revisiones comprobadas en servidor. Si una edición queda desactualizada, recarga y decide sobre la nueva versión. Un evento reenviado tras una conexión interrumpida conserva su identificador de petición. Si la página se cerró, consulta el acta antes de repetirlo.
4. Si necesitas corregir un partido cerrado, registra el motivo y reabre desde dirección. Se conserva el estado anterior. Si el partido es de grupo se invalida el orden oficial anterior del grupo y se recalculan los cruces pendientes. Una fase dependiente ya iniciada detiene la rectificación. En ese caso se debe resolver el incidente con dirección y conservar las actas.
5. Cada cambio sincroniza con las tablas competitivas normalizadas correspondientes. Las escrituras históricas directas de la API y las RPC anteriores que omitirían las comprobaciones dejan de estar habilitadas al activar la integración. Las consultas públicas de calendario, resultados y tablas deportivas siguen disponibles.

## Preparación antes de autorizar

- Verifica la copia del proyecto alojado y guarda un volcado de `public`. Si ya existe el esquema operativo, guarda también `trofeu_private`. El script `copiar-integracion.sh` respalda ambos esquemas en una instalación integrada. Usa una conexión verificada y conserva el respaldo de Auth por separado mediante el procedimiento de la plataforma. Los secretos y los volcados no se versionan.
- Aplica, tras autorización, la migración `reducir_privilegios_clasificaciones` luego `integrar_operacion_torneo` y por último `auditar_cambios_partidos`. **No apliques la antigua migración `publicar_candidato` en esta ruta**. La integración añade Can Cantó y los seis terrenos necesarios, y deja los horarios en borrador. El paso explícito de publicación se realiza desde el planificador.
- Trabaja durante una ventana sin actas activas. La migración de integración comprueba las identidades del inventario y se detiene si ya hay resultados, eventos, jugadores o clasificaciones que requieran una importación específica. La interfaz anterior puede seguir mostrando el calendario, pero sus antiguas escrituras quedan suspendidas al aplicar la integración.
- Configura una cuenta PostgreSQL dedicada con inicio de sesión, sin privilegios administrativos y con membresía en `trofeu_worker`. Conserva su contraseña fuera del repositorio. La cuenta de ejecución no requiere `service_role` de Supabase. Configura `TROFEU_SUPABASE_DB` con `sslmode=verify-full` y la CA correspondiente, `TROFEU_SUPABASE_AUTH=https://<proyecto>.supabase.co/auth/v1` y `TROFEU_SUPABASE_KEY` con la clave publicable. Solo la configuración local de pruebas admite HTTP y PostgreSQL sin TLS.
- Ejecuta el servidor en un equipo o servidor existente con HTTPS terminado en un proxy inverso. La app y su API comparten origen. No hace falta un servicio independiente de cálculo. El puerto interno es configurable. `--preview-origin` debe coincidir con el origen HTTPS externo exacto y el proxy debe conservar el encabezado Host. Configura límites de conexiones y de intentos de inicio de sesión en el proxy. La vista externa está aplazada. Para aislar la carga pública, compila `planificador/fiabilidad/gateway/main.go` con Go y arranca la pasarela en loopback delante del servidor Python. Su opción `--backend` recibe el puerto local de Python. El proxy TLS exterior debe encaminar hacia la pasarela y conservar el origen HTTPS externo. La pasarela reserva un cupo separado para el tráfico privado.
- Ensaya la restauración y pasa `comprobar-integracion.sql` antes de publicar. Comprueba los seis roles con cuentas controladas y, cuando se autorice el acceso externo, repite el recorrido desde dispositivos físicos.

## Construcción y recuperación

Desde la raíz se puede construir una imagen local con `docker build -f planificador/produccion/Dockerfile -t trofeu-integracion .`. El contenedor ejecuta Python, OR-Tools y los conectores con las dependencias ya fijadas. Si la red del entorno usa una CA de proxy, pásala como secreto de BuildKit `proxy_ca`. La CA no se guarda en la imagen. También se puede arrancar con las dependencias del entorno virtual y `python planificador/servidor.py --integrated`.

Para un error de horarios, recupera una versión como borrador, comprueba los partidos protegidos y publica tras autorización. Para retirar la integración antes de actividad, archiva la base, detén el servidor y usa `revertir-integracion.sql`. El script restaura la agenda previa y los permisos anteriores de las operaciones deportivas. Conserva el ajuste de privilegios de mantenimiento de clasificaciones. Si detecta actas, jugadores, clasificaciones, contenidos, incidencias o asignaciones a nuevos terrenos, aborta. Con actividad, detén escrituras, restaura la copia en un destino separado y recupera solo el subconjunto autorizado. Los usuarios de Auth y las actas válidas se conservan.

## Ensayo reproducible

Reconstruye un PostgreSQL local desechable `trofeu_integracion` con `generar.py ensayo`. Aplica el ajuste de clasificaciones y la integración. En GoTrue local prepara seis usuarios de prueba y registra sus UUID y roles en las tablas locales del ensayo. La reconstrucción usa una tabla `auth.users` mínima para el vínculo, mientras el inicio de sesión se verifica contra GoTrue real. Dale a la cuenta ejecutora local el rol `trofeu_worker` y asigna `rafel1` a la cuenta de campo. Arranca `--integrated --port 3010` con Auth local. Guarda en un fichero privado JSON `db` y `accounts`, con un objeto por rol que contenga `id`, `email` y `password`. Ejecuta `probar_integracion.py` y `probar-interfaz.cjs` pasando ese fichero. La simulación escribe únicamente en la copia de prueba.

## Resultados

- Seis roles probados con Supabase Auth y PostgreSQL locales. Chromium abrió los paneles correspondientes, comprobó los cinco idiomas y verificó la carga de las imágenes de patrocinio. El perfil de campo se revisó con pantalla móvil emulada.
- 146 encuentros completados en las tablas normalizadas, 32 cruces decididos por penaltis y seis finales con sus equipos. El ensayo verificó confirmación de grupo por dirección y bloqueo de esa operación para competición.
- Probadas ediciones concurrentes, reintento tras desconexión, recuperación de versión, informes de campo, reorganización con CP-SAT, publicación de todas las clases de contenido, eventos con dorsales, repetición de eventos, rectificación con motivo y bloqueo por dependencia.
- El volcado se restauró en otra base local. Se recuperaron los 146 marcadores, la versión publicada y la rectificación. Se ensayó la reversión limpia y el bloqueo de la reversión con actividad.

El proyecto Supabase alojado, la rama principal y la aplicación pública no se modificaron. Queda por comprobar el despliegue externo con la infraestructura y los certificados definitivos cuando se autorice.
