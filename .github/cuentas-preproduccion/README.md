# Certificación real de once cuentas privadas

La preparación se limita a la rama `trabajo/certificacion-interna`, a Supabase `xlazediodcplxnkusakb` y a Render `trofeu-ibiza-preproduccion`. La solicitud solo se añade después de confirmar físicamente los campos y de preparar los secretos. **Portmany** aparece asociado a `antoni` y a 15 partidos en el catálogo, con el nombre técnico Sant Antoni. La organización debe confirmar que se trata del **Camp Municipal d’Esports de Sant Antoni** antes de asignar el operador.

## Auditoría y reducción de privilegios

El flujo del commit anterior usaba la contraseña administrativa de PostgreSQL, una imagen Docker con etiqueta mutable y un secreto multilínea sin enmascarado individual. La versión revisada elimina el acceso SQL del runner y ese contenedor. Utiliza únicamente Python estándar y el ejecutable GPG del runner administrado. Las dos acciones de GitHub se fijan a SHAs completos. El evento acepta solo un push con el archivo de solicitud a la rama autorizada y verifica el repositorio y la ref. No hay eventos procedentes de pull requests. Solo tiene permiso de lectura de contenido, y checkout no persiste credenciales.

Cada línea del secreto y cada contraseña o token generado se enmascaran individualmente. Auth Admin se llama exclusivamente en el proyecto autorizado. Render recibe solo la invitación y sus propias credenciales de sesión. El cliente rechaza redirecciones y el registro comunica únicamente estados y verificaciones sanitizadas. El flujo no escribe credenciales en Git, cachés ni diagnósticos. El único artefacto con credenciales usa AES-256 y su descifrado se ensaya antes de subirlo. Se limita a 64 KiB, con retención de un día, en un runner Ubuntu estándar del repositorio público, incluido sin coste de cómputo. [Facturación de GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

El rol Supabase Auth Admin sigue siendo necesario para crear identidades protegidas, sin alta pública ni envío de mensajes. Un nuevo secreto de proyecto `sb_secret_…` tiene privilegios de backend en preproducción. Se retira al terminar. Ninguna clave de base de datos se entrega a GitHub. Durante la ejecución, el coordinador genera una transacción SQL independiente con `vincular.py RUN_ID` y la ejecuta por el conector existente de Supabase. Está limitada a las once direcciones sintéticas exactas de esa ejecución. Valida su presencia y confirmación en Auth y aplica los controles del asignador previamente ensayado.

## Pasos de configuración tras la confirmación de Portmany

1. Desde Safari, abre [API Keys de preproducción](https://supabase.com/dashboard/project/xlazediodcplxnkusakb/settings/api-keys). En **Secret keys → New secret key**, crea `trofeu-cuentas-temporal`. Guarda su valor solo mientras dure el ensayo. [Tipos de claves](https://supabase.com/docs/guides/api/api-keys)
2. Abre [Settings → Environments](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/settings/environments). Crea `cuentas-preproduccion`, elige **Selected branches and tags** en **Deployment branches and tags** y añade una regla de tipo **Branch** con `trabajo/certificacion-interna`.
3. En **Environment secrets → Add environment secret**, crea `TROFEU_PREPROD_AUTH_INPUT` con **tres líneas**: clave temporal `sb_secret_…`, invitación existente `PREPROD_INVITATION` del [servicio privado de Render](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/env) y una frase de cifrado independiente y aleatoria de al menos 32 caracteres. Comunica únicamente «secreto de cuentas listo». No cambies la contraseña PostgreSQL ni la invitación de Render.

Entradas de la app **Contraseñas** del iPhone:

| Título | Dirección web | Usuario | Finalidad y custodia |
|---|---|---|---|
| Trofeu · Auth temporal | `https://xlazediodcplxnkusakb.supabase.co` | `trofeu-cuentas-temporal` | Guardar la clave solo hasta revocarla. Eliminar la entrada al terminar. |
| Trofeu · Cifrado cuentas de prueba | `https://github.com/Almatur79/trofeu-fibwi-ibiza-2026` | `cuentas-preproduccion` | Guardar la frase para descifrar el archivo. Conservarla durante toda la custodia del archivo. |

## Resultado y retirada

El flujo exige el inventario privado de 140 partidos y 51 equipos y una sola identidad Auth al inicio. Si ya hay otras cuentas, se detiene antes de crear duplicados. Crea once identidades ficticias sin enviar correo y conserva al superadmin. Tras el aviso «Identidades creadas», el coordinador vincula roles con SQL. Si la vinculación no llega en siete minutos o fallan las pruebas, el flujo intenta eliminar únicamente los UUID creados en esa ejecución. Una interrupción abrupta puede dejar cuentas pendientes identificables por el ID de ejecución y exige conciliación, sin reintentar el alta a ciegas.

Ejecuta once sesiones concurrentes, 99 comprobaciones por campo, aislamiento de actas, acceso de los dos administradores, rechazo de sesiones revocadas y reautenticación. Verifica que las filas de partidos sigan iguales antes y después. Son pruebas alojadas de sesión y lectura. Las mutaciones concurrentes de actas, la caducidad real y los perfiles adicionales requieren pruebas separadas y evidencia propia. Las once identidades de ensayo deben mantenerse diferenciadas de las que se entreguen al personal.

Después de comprobar el resultado y custodiar el archivo cifrado, elimina `TROFEU_PREPROD_AUTH_INPUT` de **Environment secrets** y revoca únicamente `trofeu-cuentas-temporal` en **Secret keys**. La invitación original de Render conserva su valor. Mantén la frase de cifrado. Elimina el artefacto tras confirmar la descarga o deja que caduque. El secreto de respaldo anterior se puede retirar por separado si sigue presente. El acceso a estas pantallas requiere un administrador del repositorio y del proyecto. Ninguna de estas operaciones publica el calendario.
