# Preflight privado de producción en Render

Rama de preparación `trabajo/preflight-render-produccion`. La candidata privada `5cca92c5bfc728c8b89821c14668be0804e53088` y su rama de despliegue no se utilizan para publicar estos cambios.

## Configuración pendiente de autorización

| Campo | Valor |
|---|---|
| Servicio | Web Service Docker separado de preproducción, con auto-deploy desactivado |
| Rama | `trabajo/preflight-render-produccion`, fijar el SHA revisado |
| Root, contexto y Dockerfile | raíz vacía, contexto `.`, `planificador/produccion/render/Dockerfile` |
| Comprobación | `/healthz` |
| Proyecto | `PROD_SUPABASE_REF=jhuxoubelvwdeipqahry` |
| PostgreSQL | `PROD_POOLER_HOST` de **Session pooler** en la pantalla Connect de ese proyecto, región eu-west-1. Usuario dedicado `trofeu_prod` con membresía mínima `trofeu_worker`. |
| Secretos | `PROD_DB_PASSWORD`, `PROD_ORG_INVITATION` aleatoria e independiente, `PROD_SUPABASE_KEY` publicable, archivo secreto `supabase-ca.crt` de la conexión de destino. |
| Origen | `RENDER_EXTERNAL_URL` proporcionado por Render para el servicio separado. Esta receta admite origen `.onrender.com`; un dominio personalizado requiere validar el origen y TLS antes de cambiarlo. |
| Apertura | `PROD_PUBLIC_MODE=closed`. Ajustar a `approved` únicamente tras autorización expresa, verificación privada y registro del cambio. |

Al arrancar se verifica TLS y la fila privada de identidad antes de escuchar. La pasarela reserva capacidad para organización y deshabilita el acceso de demostración en producción. Con el modo cerrado se exige invitación y cuenta autorizada para operaciones. Al abrir el modo público, la pasarela usa una lista de lecturas, elimina fotografías y datos de plantillas de la copia pública y conserva privadas las rutas de premios, actas, importación y autenticación de organización. La invitación sigue siendo necesaria para organización. Las plantillas quedan fuera de la vista pública en esta receta inicial; cualquier apertura de esa información exige una decisión específica de privacidad.

## Orden de integración

1. Confirmar autorización de acceso y activación del proyecto, cuotas y destino oficial desde Render y Supabase. Desde un canal autorizado ejecutar `diferencias.sql` únicamente en modo de inspección y cotejar tablas, RLS y privilegios efectivos contra preproducción. El conector de producción ha devuelto «Database is possibly not accessible at the moment», por lo que este cotejo alojado sigue pendiente.
2. Obtener respaldos de ambos destinos y custodiarlos cifrados fuera de GitHub. Ensayar restauración en un destino desechable y cotejar huellas. Preparar diferencial SQL del esquema efectivamente alojado, incluidas funciones, identidades, audiencias, premios, roles y las nueve asignaciones. Los scripts históricos de 140/146 partidos no son una receta de producción. Revisar por separado el alta legítima de cuentas de Supabase Auth; el importador no copia contraseñas ni modifica roles.
3. Tras aprobar el diferencial, aplicarlo en ventana sin actividad. Crear `identidad.sql` solamente contra la conexión verificada de producción. Es una operación independiente, protegida frente a una base marcada ya como preproducción. Se requiere que exista el esquema operativo revisado y el rol `trofeu_worker`.
4. Con las conexiones de origen y destino en `TROFEU_TRANSFER_SOURCE` y `TROFEU_TRANSFER_TARGET` custodiadas en un ejecutor controlado, ejecutar `python planificador/produccion/render/preparar_datos.py` para un plan de solo lectura. El script comprueba ambos proyectos y TLS, informa solo recuentos, y aborta si difieren registros compartidos o existe actividad deportiva en una carga inicial. No ejecutes `--apply` hasta que exista autorización de migración, respaldo restaurable y conformidad con el resultado del plan.
5. Con autorización, `--apply jhuxoubelvwdeipqahry` inserta únicamente ausentes de los lotes manejados y confirma en una transacción. Valida 145 partidos, 53 equipos, campos, escudos, equipaciones y privacidad. Si la base de destino ya contiene datos conflictivos, resolver el diferencial con Dirección. No hay un modo de sobrescritura. Auditar aparte contenidos, preferencias administrativas, configuración y demás esquemas fuera de la transferencia.
6. Para plantillas incorporadas después, volver a planificar con `--rosters-only`. Con autorización, repetir en modo de escritura. Se conservan UUID, dorsales y el estado de publicación de filas existentes; las entradas nuevas llegan con `published=false`. Si ya existe el dorsal o el técnico con otro UUID, o ha cambiado el contenido de un UUID, el proceso aborta en vez de resolver una colisión unilateralmente.
7. Arrancar la imagen oficial con `closed` y verificar en HTTPS la identidad, los seis perfiles, aislamiento de campos, plantillas, actas, Premios, Mi Trofeu y Quiz. Solo tras una confirmación específica abrir el modo público y repetir pruebas desde fuera. Ante una incidencia, volver a `closed` y redeplegar la imagen previa. Separar reversión de código de recuperación de base: si hay actividad, restaurar una copia separada y conciliar, sin revertir en masa.
8. Diez minutos antes de cada jornada, Dirección abre la página con la invitación, comprueba `/healthz`, espera un calendario válido y pide una consulta de acta al operador. Si no se recupera, activar el paquete de emergencia. Evitar mantener la instancia despierta con sondeos continuos.

## Evidencia y límites

- Verificación declarativa de Docker y pruebas locales de separación de rutas, privacidad, TLS y transferencia. Las pruebas de migración utilizan PostgreSQL desechable sin red externa.
- No se ha habilitado producción ni creado un servicio. Las comprobaciones de Auth y privilegios de producción, CA efectiva, dominio oficial y comparación completa deben repetirse en el destino real.
- La organización no muestra un tercer Supabase autorizado. Un proyecto gratuito aislado sería viable si hay cuota confirmada y autorización explícita, con esquema y datos ficticios. El servicio efímero existente permite ensayar el proxy externo con su PostgreSQL interno si se prepara un carril de ensayo autorizado, pero no mide Supabase gestionado. No reutilizar el inventario oficial para probar escrituras.
