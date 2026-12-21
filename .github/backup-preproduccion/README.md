# Respaldo privado de Supabase mediante GitHub Actions

El repositorio es público y el trabajo usa un runner Ubuntu estándar, incluido sin coste para este tipo de repositorio. La ejecución tiene un máximo de 12 minutos, sin cachés, infraestructura nueva ni tareas periódicas. El artefacto tiene límite de 16 MiB y caduca en un día. [Facturación de GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

El flujo solo puede arrancar por un push a `trabajo/certificacion-interna` que cambie `.github/backup-preproduccion/solicitud.txt`. El commit de preparación carece de ese archivo. Así se conserva `main` y se evita depender del botón manual, que requiere registrar el flujo en la rama predeterminada. Se mantiene la publicación oficial bloqueada.

## Una sola configuración en GitHub

Desde Safari en el iPhone, solicita el sitio de escritorio si el menú lateral está reducido.

1. Abre **Settings → Environments → New environment** y crea `respaldo-preproduccion`. [Entornos del repositorio](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/settings/environments)
2. En **Deployment branches and tags**, selecciona **Selected branches and tags**. Añade una regla **Branch** con el valor exacto `trabajo/certificacion-interna`.
3. En **Environment secrets → Add environment secret**, crea `TROFEU_PREPROD_BACKUP` con dos líneas. En la primera, pega la contraseña PostgreSQL **existente** del proyecto de preproducción `xlazediodcplxnkusakb`. En la segunda, pega una frase de cifrado independiente y aleatoria de al menos 32 caracteres, generada y guardada en el gestor de contraseñas. Pega ambos valores sin comillas, etiquetas ni líneas intermedias. Conserva la segunda línea por separado para descifrar el respaldo tras retirar el secreto. Confirma únicamente que el secreto está listo.

## Ejecución y resultado

El job conecta con TLS `verify-full` al Session pooler definido en el script, comprueba la marca del proyecto y se detiene antes del volcado si hay objetos de Storage, que requieren un respaldo binario aparte. Solo realiza lecturas remotas. Vuelca `public`, `trofeu_private`, `auth`, `storage`, `supabase_migrations`, `trofeu_awards` y `trofeu_audience`, explora su restauración en PostgreSQL desechable sin red y compara recuentos y huellas de todas las tablas de esos esquemas. Verifica además el descifrado antes de subir el archivo GPG AES-256 y su SHA-256. Los ficheros sin cifrar y los diagnósticos quedan en el espacio temporal del runner y se eliminan al terminar. El archivo cifrado debe descargarse y guardarse de forma privada antes de la caducidad.

El respaldo conserva definiciones, propietarios y ACL del volcado. La restauración de comprobación omite aplicar propietarios y ACL al destino desechable. El archivo no incluye roles globales de Supabase, configuración del proveedor ni binarios de Storage. El flujo exige cero objetos de Storage. Tras comprobar el respaldo alojado, retira el secreto del entorno de GitHub.

Ensayo ejecutado en Codex Cloud contra un PostgreSQL local de pruebas. Volcado, restauración y huellas coincidentes en 29 tablas. El archivo cifrado de ensayo pesó 28.536 bytes y se comprobó su descifrado. La conexión del runner al Supabase alojado y la restauración de su copia están pendientes de la primera ejecución autorizada.
