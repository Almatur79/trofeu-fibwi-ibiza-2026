# Panel privado

El panel agrupa el trabajo en seis apartados y mantiene el planificador y las herramientas de superadministración según el perfil. Los filtros de día, categoría y campo se combinan. El acta del operador conserva su vista específica. En competición ordinaria se consultan las clasificaciones automáticas. Los empates pendientes y las resoluciones excepcionales se tramitan en el Comité.

La vista de competición conserva los equipos ya asignados en un partido iniciado. Su consulta devuelve la revisión vigente de PostgreSQL, también después de que otro administrador cambie el estado de un acta.

## Evidencias locales

- Chromium a 390, 820 y 1440 px, en español, catalán, inglés, portugués y uzbeko. Se comprobaron navegación y filtros, acceso al planificador y ausencia de desbordamientos y errores de JavaScript. Capturas de [móvil](capturas/390-direccion.jpg), [tableta](capturas/820-direccion.jpg) y [escritorio](capturas/1440-direccion.jpg), además del [acta móvil](capturas/390-operador.jpg).
- PostgreSQL desechable. Se finalizaron los 140 partidos del inventario aprobado con marcadores ficticios en cada rama A, B y C de Sub-11. Se verificaron 11 dependencias por rama, incluidas las nueve consolaciones, y se revirtieron los resultados de cada ejecución.
- Once sesiones HTTP de ensayo sobre PostgreSQL local con proveedor de autenticación simulado. Se verificaron el aislamiento, la autoría, la recuperación tras reautenticación, la deduplicación y el conflicto de revisión. La primera ejecución detectó una revisión desactualizada al reanudar el partido tras un conflicto. Se corrigió y se repitió el ensayo completo.
- Dos pruebas de recuperación de actas en el cliente y 33 pruebas Python superadas.

[Registro JSON de PostgreSQL y HTTP](panel-privado-pruebas.jsonl)

## Restauración

El punto anterior es el tag `trofeu-restauracion-panel-2026-12-15` en `4fd5254b1d0ff195ed501a34fe74822ffa4d30ac`, desplegado previamente como `dep-dcgrdodbedkc73ca0o5g`. En el servicio privado de Render, seleccionar ese despliegue en Events y usar Rollback. Verificar `/healthz` y la exigencia de invitación en la portada y en `/api/publico`. No hay migraciones asociadas a este cambio.
