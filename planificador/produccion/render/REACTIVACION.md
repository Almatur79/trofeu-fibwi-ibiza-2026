# Reactivación y puerta de privacidad

Fecha de comprobación: 19 de diciembre de 2026.

- Supabase devuelve `INACTIVE` para `jhuxoubelvwdeipqahry`. Una consulta SQL de identificación y presencia de tablas falló con `Database is possibly not accessible at the moment`. El otro proyecto visible, preproducción, está activo.
- La documentación oficial dice que una pausa Free se puede reanudar hasta un año después y que la reanudación recupera datos **y configuración**. El límite general es de dos proyectos gratuitos activos, y también depende de la cuota de los propietarios y administradores de la organización. La lista del conector solo acredita un proyecto activo visible. No acredita la suscripción ni todas las cuotas aplicables.
- El inventario de Render no muestra un servicio de producción. Esto no cierra el Data API de Supabase. El esquema histórico incluye políticas de lectura anónima para calendario y equipos. Es un indicio que obliga a verificar, no prueba de las políticas efectivas del proyecto pausado.
- Las restricciones de red de Supabase son de PostgreSQL y del pooler. No bloquean por sí solas PostgREST, Storage ni Auth. No se llamó a restaurar la base, no se cambió una política y no se publicó código.

## Orden para desbloquear

1. Confirmar en la cuenta el plan Free, la cuota disponible y que la reanudación no requiera un cambio de plan. Confirmar el estado previo a la reactivación de Data API, Storage y políticas públicas, mediante configuración verificable o restauración offline de una copia de ese proyecto. Preproducción y producción no comparten identidad.
2. Solo si se puede garantizar el acceso cerrado desde el primer momento, reanudar el proyecto señalado. Mantener el servicio oficial sin publicar y el modo de Render en `closed`.
3. Ejecutar `diferencias.sql` contra ambos destinos con conexión verificada. Añadir comprobaciones sin sesión y con cuenta de ensayo de privilegio bajo, configuración Auth y funciones con permisos efectivos. Conservar huellas y recuentos en lugar de datos personales.
4. Mientras no existan ambos inventarios reales, evitar un diferencial ejecutable basado en suposiciones sobre la base pausada. Tras compararlos, preparar la migración específica y ensayarla sobre una restauración aislada. El plan de transferencia de la rama solo analiza el inventario en modo predeterminado. Su opción de escritura exige autorización posterior.
5. Validar Render de producción con el modo cerrado. La receta y los ensayos locales están disponibles. No hay un servicio oficial separado en el espacio consultado.

## Base comparativa observada

En preproducción hay 14 tablas públicas con RLS, dos tablas de premios con RLS y 16 tablas privadas, de las que 15 tienen RLS. El rol `anon` no tiene SELECT en tablas o vistas de esos tres esquemas. El exportador recoge columnas, restricciones, RLS, privilegios y huellas de definición de funciones sin exportar filas. Una consulta SQL de producción sigue pendiente.

[Reanudación de proyectos Free](https://supabase.com/docs/guides/platform/free-project-pausing) · [Cuota de proyectos Free](https://supabase.com/docs/guides/platform/billing-faq) · [Alcance de las restricciones de red](https://supabase.com/docs/guides/platform/network-restrictions)
