# Once cuentas ficticias de preproducción

El flujo se limita a `trabajo/certificacion-interna` y a Supabase `xlazediodcplxnkusakb`. Para activarlo, el responsable técnico añadirá `.github/cuentas-preproduccion/solicitud.txt` después del aviso del organizador. Usa Ubuntu estándar del repositorio público, con un único trabajo de hasta 12 minutos y un archivo cifrado inferior a 64 KiB con un día de retención. El resto de los despliegues y el calendario quedan fuera del flujo.

## Configuración desde Safari

1. Abre [API Keys de preproducción](https://supabase.com/dashboard/project/xlazediodcplxnkusakb/settings/api-keys). Comprueba la referencia. En **Secret keys**, pulsa **New secret key** y crea una clave independiente llamada `trofeu-cuentas-temporal`. Copia el valor `sb_secret_…` directamente al campo secreto de GitHub del paso 2. La clave concede acceso administrativo a Auth en el proyecto de pruebas. Consérvala solo mientras se ejecuta la prueba. [Tipos de claves de Supabase](https://supabase.com/docs/guides/api/api-keys)
2. Abre [Settings → Environments](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/settings/environments). Crea `cuentas-preproduccion`. En **Deployment branches and tags**, elige **Selected branches and tags** y añade una regla de tipo **Branch** con `trabajo/certificacion-interna`. En **Environment secrets → Add environment secret**, crea `TROFEU_PREPROD_AUTH_INPUT` con cuatro líneas sin etiquetas, comillas ni líneas en blanco:

   | Línea | Valor |
   |---|---|
   | 1 | La clave temporal `sb_secret_…` creada en el paso anterior |
   | 2 | La contraseña PostgreSQL de **preproducción** que ya se usó para el respaldo |
   | 3 | El valor existente `PREPROD_INVITATION` en **Environment** del [servicio privado de Render](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/env) |
   | 4 | Una frase de cifrado independiente y aleatoria de al menos 32 caracteres, que debes guardar en el gestor de contraseñas. Puede ser la frase independiente que guardaste para el respaldo |

   Si el menú queda reducido, usa **aA → Solicitar sitio web de escritorio**. Guarda el secreto y comunica únicamente «secreto de cuentas listo». No cambies las contraseñas de PostgreSQL ni la invitación en Render.

## Qué comprueba la ejecución

El trabajo valida la marca de preproducción y los 140 partidos y 51 equipos mediante TLS `verify-full`. Comprueba la invitación y el acceso administrativo antes de crear nueve operadores y dos administradores con correos ficticios de `example.invalid`, sin envío de mensajes. Conserva el superadministrador existente. Vincula cada operador a una sola pista con el asignador transaccional ya ensayado.

Verifica en paralelo las once sesiones reales de Supabase Auth a través de Render, las 99 comprobaciones de gestión por campo, el rechazo a un acta de otro campo, la vista de competición de ambos administradores, la revocación del token y la recuperación al volver a iniciar sesión. Estas comprobaciones no registran eventos ni cambian resultados. La prueba de pérdida de sesión y reautenticación cubre la recuperación de acceso. El ensayo local previo de actas cubre el reenvío idempotente tras interrupción de red.

El resultado publica únicamente `cuentas.json.gpg`, con cifrado AES-256 y comprobación de descifrado en el runner. Descárgalo antes de que caduque y guárdalo de forma privada junto a la referencia de la frase conservada en el gestor. El registro carece de credenciales, correos y UUID. Si falla el proceso antes de verificar el fichero, se intenta retirar solo cada identidad creada en esa ejecución. Si queda una identidad pendiente por una interrupción, su dirección ficticia incluye el ID de la ejecución. El flujo detiene un segundo aprovisionamiento si ya existen las cuentas operativas.

## Retirada tras la comprobación

Con el trabajo terminado y el archivo cifrado a salvo, elimina `TROFEU_PREPROD_AUTH_INPUT` del entorno de GitHub. Después vuelve a [API Keys de preproducción](https://supabase.com/dashboard/project/xlazediodcplxnkusakb/settings/api-keys) y revoca únicamente `trofeu-cuentas-temporal`. Las cuentas verificadas conservan su propio acceso. La invitación original de Render y la contraseña de PostgreSQL quedan vigentes. El artefacto caduca en un día. Si lo has descargado y guardado, también puedes eliminarlo antes desde la ejecución. Si el antiguo secreto de respaldo sigue en GitHub, puedes retirarlo porque el respaldo ya se verificó y descargó.

Preparación verificada con un ensayo local de formato, comprobaciones simuladas de permisos y recuperación de sesión, y cifrado y descifrado reales. Queda pendiente el primer aprovisionamiento alojado tras configurar el secreto.
