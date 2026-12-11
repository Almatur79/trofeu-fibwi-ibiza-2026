# Paquete de despliegue exclusivo de preproducción

Destino único: servicio Render `trofeu-ibiza-preproduccion`, proyecto Supabase `xlazediodcplxnkusakb`, rama `trabajo/certificacion-interna`. La revisión a desplegar es el commit funcional que acompaña este documento. Mantén el plan Free y el despliegue manual. Estas instrucciones no autorizan ninguna escritura en producción.

## Antes de aplicar cambios

1. Coteja la referencia en el panel de Supabase y en Render. Comprueba el identificador de marca desde [SQL de solo lectura](comprobar-preproduccion.sql). Aborta si no devuelve exactamente `xlazediodcplxnkusakb`. Guarda el total y huella de las filas de partidos con el registro del ensayo y verifica que ese inventario sea el histórico autorizado. No uses las migraciones de calendario, la semilla ni la herramienta de importación.
2. Congela escrituras de prueba de la ventana. Comprueba los acontecimientos pendientes en los dispositivos que participaron. Conserva folios, identificadores y revisiones. Guarda el ID del último despliegue sano. Exporta una copia cifrada de `public` y `trofeu_private`. Mantén aparte el procedimiento del proveedor para Auth y la copia de las ACL. Ensaya la restauración en PostgreSQL desechable y coteja las huellas antes de la intervención.
3. Construye la imagen Docker del mismo commit. Comprueba el origen HTTPS, la CA, la invitación y el aislamiento de SQL y Auth. Conserva los secretos en el servicio. Backend y pasarela, si se usa, deben compartir el contrato de `matchCount`. Sirve el HTML y sus módulos de la misma revisión.

## Orden SQL exacto

En la preproducción existente, estos pasos solo se aplicarán tras autorización y comprobación del estado real. Ejecuta cada archivo que proceda contra el proyecto de pruebas. Conserva la marca de identidad y el inventario en lectura.

| Orden | Archivo | Cuándo aplicar |
| --- | --- | --- |
| 1 | [resolve_match_outcome_null.sql](../../../fixes/resolve_match_outcome_null.sql) | Comprueba primero el control de NULL. Si falta, aplica esta corrección idempotente. |
| 2 | [resolve_match_source_category.sql](../../../fixes/resolve_match_source_category.sql) | Comprueba el filtro de categoría. Si falta, aplícalo. |
| 3 | [roster_coaches_schema.sql](../../../fixes/roster_coaches_schema.sql) | Solo si ambas tablas de técnicos y auditoría faltan. Ante una estructura parcialmente instalada, detén este paso y coteja la diferencia. En el entorno existente las tablas ya están instaladas. |
| 4 | [team_kits_schema.sql](../../../fixes/team_kits_schema.sql) | Solo si falta la tabla, la política del trabajador o su permiso de escritura. La revisión de concurrencia usa el campo `updated_at` existente. |
| 5 | [roster_import_normalization.sql](../../../fixes/roster_import_normalization.sql) | Aplica la revisión final de la función. Incluye la normalización de registros existentes, la sincronización con actas y la revocación de accesos directos. |
| 6 | [knockout_penalties_regulation.sql](../../../fixes/knockout_penalties_regulation.sql) | Aplica la validación de muerte súbita después de confirmar el paso 1. Conserva una copia de ambas definiciones antes de aplicar el archivo. |
| 7 | [comprobar-preproduccion.sql](comprobar-preproduccion.sql) | Comprueba total y huella idénticos, RPC intactas y permisos esperados. |

`roster_import_atomic.sql` y `roster_shirt_range.sql` son antecedentes de la función que sustituye el paso 5. No los ejecutes después. Si el control final devuelve una tanda archivada inválida, traslada el identificador a dirección para una rectificación autorizada. Mantén bloqueado el despliegue mientras se verifica su efecto sobre los cruces. La base integrada mantiene las operaciones deportivas detrás del servidor. Las RPC deportivas antiguas de escritura deben continuar sin permiso directo para `authenticated`.

## Despliegue y verificación

1. Dispara un despliegue manual desde la rama autorizada y fija la revisión exacta. Espera al estado `live`. Comprueba `/healthz` y que la petición anónima a `/api/publico` queda bloqueada por la puerta de ensayo.
2. Usa una sesión de prueba y revisa que portada, partidos y clasificaciones muestran el mismo inventario y los mismos estados. Verifica los seis perfiles con cuentas ficticias. Ejecuta los ensayos destructivos, los marcadores y la carga únicamente en copias desechables. En hosting, valida permisos y lecturas sin alterar actas existentes.
3. En iPhone, Android y tablet verifica enlaces, botones de partido, selectores y tamaños táctiles, clasificación, cruce a partido, ficha, equipaciones, panel de dirección e importador. Prueba cambio de Wi-Fi a datos, cierre del navegador, caducidad y reenvío en una copia autorizada. Repite con otro operador en un campo diferente. Comprueba que cada petición queda confirmada una vez y que una cancelación se anuncia como cancelada.
4. Si el proxy, la invitación, Auth, la base o las huellas fallan, mantén bloqueada la publicación. Registra el alcance exacto de la prueba real antes de certificar.

## Reversión

Primero congela operaciones y concilia la cola del navegador. La revisión anterior a `832696d` carece de la vista de recuperación persistente. Si tienes que volver a `a66f112`, conserva el navegador y registra los eventos pendientes antes del rollback. No borres el almacenamiento ni repitas un gol con una clave nueva. Si hay actas sin verificar, activa papel y conciliación.

En Render selecciona el último despliegue sano del servicio de pruebas. Repite la verificación de inicio y coteja el calendario. Mantén las correcciones aditivas de base y las revocaciones de seguridad. Se ensayó la lectura con el binario anterior sobre datos preservados. La reversión real del servicio queda reservada al despliegue autorizado. Ante corrupción, restaura en otra base, compara huellas y reconcilia datos bajo control de dirección antes de volver al servicio.

[Manual de los seis perfiles](MANUAL.md) · [Matriz de certificación](README.md)
