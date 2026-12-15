# Código personal de acceso

El modo candidato está limitado a la preproducción integrada. El valor `TROFEU_PERSONAL_LOGIN=trial` admite ambos tipos de acceso durante la revisión. El valor `1` exige el código a administración y operación. Utiliza un único campo para administración general y operación de campo. Cada código conserva el usuario original de Supabase Auth y se acepta únicamente para esos dos roles. Los demás perfiles conservan la entrada separada con correo, contraseña e invitación privada. La superadministración queda excluida del acceso por código.

El código contiene un selector de cuenta codificado y la contraseña de alta entropía de esa cuenta. Debe custodiarse como una contraseña. No se guarda una segunda copia en la base de datos. Para revocar el código se rota la contraseña de la cuenta en Supabase Auth y se revocan sus sesiones. El límite local admite cinco intentos por cuenta en 60 segundos y 90 por instancia en una ventana móvil de 60 segundos. La cuota global limita también a quien cambia de identificador. Los controles de Supabase Auth siguen activos. Los límites locales viven en memoria y se reinician al reiniciar el servicio.

Antes de activar el modo, debe prepararse la distribución individual cifrada desde el canal de custodia. Los códigos pueden generarse con `codigo_acceso.encode`, usando las contraseñas individuales ya entregadas. Nunca se introducen en incidencias, registros, commits o archivos públicos. El encendido debe coordinarse con la entrega de los once códigos y la actualización de las sondas HTTPS, que usaban correo y contraseña. La restauración inmediata consiste en retirar la variable y, si es necesario, volver al tag `trofeu-restauracion-certificada-2026-12-15`.

Las pruebas locales de rotación simulan el proveedor. La validación alojada debe comprobar acceso individual y simultáneo, mismo usuario y rol, denegación del modo incorrecto, reintentos, revocación, expiración, separación de campos y trazabilidad. El segundo factor de superadministración no forma parte de este cambio. Debe verificarse la protección privada existente durante la prueba alojada.

## Completar certificación y distribución

1. Abre [el entorno de GitHub Actions](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/settings/environments), selecciona `cuentas-preproduccion` y añade el secreto de entorno `TROFEU_PREPROD_CODE_INPUT`.
2. Introduce exactamente dos líneas: la invitación privada de Render y la frase que descifra el archivo original de las once cuentas. Conserva ambas en tu gestor de contraseñas. El flujo no precisa una clave privilegiada de Supabase.
3. Tras el nuevo ensayo, descarga el artefacto `codigos-personales-cifrados-…` y custódialo y descífralo en un dispositivo de confianza. Usa la misma frase. Entrega individualmente a cada persona solo su código. Retira el secreto de entorno tras verificar la distribución y las pruebas.
4. Mientras se distribuyen los códigos, el botón **Acceso con correo y contraseña** conserva el acceso habitual. Para cerrar la transición deben pasar las once sesiones, los permisos, el rechazo del token revocado y la recuperación.

El candidato guarda la denegación del token cerrado hasta que vence su JWT. El [ensayo de sesiones](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49526982388) queda pendiente del secreto. La caducidad natural ya comprobada en la versión anterior es una evidencia distinta. Conservar el acceso alternativo permite realizar las pruebas visuales físicas antes de distribuir los códigos.
