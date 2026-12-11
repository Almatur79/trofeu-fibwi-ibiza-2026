# Integración de la revisión candidata

Este procedimiento queda preparado para una ventana autorizada en la preproducción existente. La certificación sigue bloqueada hasta verificar el calendario oficial y los controles en hosting.

1. Abre únicamente el proyecto de pruebas `xlazediodcplxnkusakb` y el servicio `trofeu-ibiza-preproduccion`. Desactiva el despliegue automático si el panel muestra otra configuración. Verifica la [identidad SQL, permisos e inventario](../auditoria-final/comprobar-preproduccion.sql). Aborta si falla la comprobación de identidad. Guarda el recuento y la huella de las filas que están actualmente en preproducción.
2. Congela las escrituras de pruebas, concilia los eventos pendientes, registra el ID del último despliegue sano y prepara una copia cifrada de los esquemas y de las ACL. Ensaya la restauración en otra base. Exporta también con `pg_get_functiondef` las definiciones previas de `public.resolve_match_outcome(text,text)` y `public.operator_match_status(text,text,integer,integer)`. Conserva las sentencias completas, terminadas en punto y coma, en un archivo privado. Guarda su huella.
3. Sigue el [orden SQL de integración](../auditoria-final/DESPLIEGUE.md#orden-sql-exacto). Aplica la corrección de penaltis tras la de argumentos nulos. Reejecuta el SQL de lectura. Deben coincidir los recuentos y huellas iniciales. Ambos controles de penaltis deben devolver verdadero y el listado de tandas archivadas inválidas debe estar vacío. Ante una incidencia, detén la publicación y avisa a dirección.
4. En Render selecciona el commit candidato exacto de `trabajo/certificacion-interna` para despliegue manual. Usa plan Free, Frankfurt, Docker, raíz vacía, Dockerfile `./planificador/preproduccion/render/Dockerfile`, contexto `.`, comando vacío y verificación `/healthz`. La imagen ejecuta el backend Python y OR-Tools en el mismo servicio. Configura `PREPROD_SUPABASE_REF=xlazediodcplxnkusakb`, `PREPROD_POOLER_HOST`, `PREPROD_DB_PASSWORD`, `PREPROD_SUPABASE_KEY` y `PREPROD_INVITATION` con los datos del proyecto de pruebas. Guarda `supabase-ca.crt` como archivo secreto de Render. [Configuración del servicio](../../../planificador/preproduccion/render/README.md#valores-del-servicio-web)
5. En HTTPS comprueba `/healthz`, el bloqueo anónimo de `/api/publico` y el acceso con invitación. Verifica las seis cuentas ficticias, las pantallas críticas desde iPhone, Android y ordenador, la visibilidad de horarios y resultados, y que un operador queda limitado a su campo. Haz las pruebas de escritura y reenvío exclusivamente sobre partidos de ensayo autorizados en una copia separada. Repite el control de identidad y huella tras las comprobaciones.
6. Si falla algún control, congela las escrituras y concilia eventos pendientes antes de recuperar el último despliegue sano en Render. Para retirar específicamente el cambio SQL, restaura las dos definiciones privadas capturadas en el paso 2 dentro de una transacción con parada al primer error. Coteja sus huellas, permisos e inventario. Si hay corrupción de datos, restaura en otra base y coteja actas y eventos con dirección antes de recuperar el servicio.

## Dotación operativa y aceptación en hosting

En la ventana autorizada, configura nueve cuentas individuales con rol `field_operator`, una por cada ID de campo del calendario validado. Comprueba que cada cuenta tenga una sola asignación y que los nueve campos queden cubiertos una sola vez. Configura dos cuentas individuales con rol `admin`, con acceso a todos los campos por su rol. Conserva los seis perfiles funcionales y sus cuentas separadas de verificación. Utiliza exclusivamente identidades de prueba en preproducción y entrega sus credenciales por un canal privado.

Antes de iniciar sesión, ejecuta el control de dotación con una conexión verificada al proyecto de pruebas. Guarda localmente `fields.json` como lista JSON de los nueve IDs de campo aprobados y `accounts.json` como lista de 11 objetos con `user_id`, `role` y `pitch_id`. Para administración usa `null` en `pitch_id`. Usa UUID de Supabase Auth y conserva estos archivos fuera de Git. La conexión de `psql` debe estar configurada de antemano mediante un servicio local protegido con TLS verificado.

```bash
PGSERVICE=trofeu_preprod psql -X \
  -v fields="$(cat fields.json)" -v accounts="$(cat accounts.json)" \
  -f docs/certificacion/cierre-definitivo/comprobar-cuentas.psql
```

El control de solo lectura rechaza una asignación incorrecta, un campo omitido o duplicado, y cualquier rol adicional en una de las once identidades. Ejecútalo también después de una restauración. [Control SQL](comprobar-cuentas.psql)

Antes de certificar, inicia las 11 sesiones en paralelo. Comprueba que cada operador pueda leer y editar su propia acta y reciba un rechazo al intentar leer un acta privada de otro campo o modificar su partido. Comprueba que ambos administradores vean los nueve campos y que, si editan el mismo partido desde una revisión idéntica, una operación se guarde y la otra se rechace por conflicto de revisión. Coteja la autoría individual en eventos e historial. Tras caducidad y nueva autenticación, reenvía con la misma clave y comprueba que quede un único evento. Ejecuta las escrituras sobre datos de ensayo autorizados.

Los controles de inventario se ejecutan en lectura. Esta secuencia carece de pasos de importación, siembra o publicación del calendario.
