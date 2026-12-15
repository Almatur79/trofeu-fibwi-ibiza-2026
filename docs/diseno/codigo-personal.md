# Código personal de acceso

El modo candidato está limitado a la preproducción integrada y requiere `TROFEU_PERSONAL_LOGIN=1`. Utiliza un único campo para administración general y operación de campo. Cada código conserva el usuario original de Supabase Auth y se acepta únicamente para esos dos roles. Los demás perfiles conservan la entrada separada con correo, contraseña e invitación privada. La superadministración queda excluida del acceso por código.

El código contiene un selector de cuenta codificado y la contraseña de alta entropía de esa cuenta. Debe custodiarse como una contraseña. No se guarda una segunda copia en la base de datos. Para revocar el código se rota la contraseña de la cuenta en Supabase Auth y se revocan sus sesiones. El límite de reintentos de la aplicación funciona por cuenta y en memoria, además de los controles de Supabase Auth.

Antes de activar el modo, debe prepararse la distribución individual cifrada desde el canal de custodia. Los códigos pueden generarse con `codigo_acceso.encode`, usando las contraseñas individuales ya entregadas. Nunca se introducen en incidencias, registros, commits o archivos públicos. El encendido debe coordinarse con la entrega de los once códigos y la actualización de las sondas HTTPS, que usaban correo y contraseña. La restauración inmediata consiste en retirar la variable y, si es necesario, volver al tag `trofeu-restauracion-certificada-2026-12-15`.

La validación alojada debe comprobar acceso individual y simultáneo, mismo usuario y rol, denegación del modo incorrecto, reintentos, revocación, expiración, separación de campos y trazabilidad. El segundo factor de superadministración no forma parte de este cambio. Debe verificarse la protección privada existente durante la prueba alojada.
