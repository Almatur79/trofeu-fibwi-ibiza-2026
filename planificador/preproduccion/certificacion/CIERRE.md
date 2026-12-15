# Certificación de preproducción · 15 de diciembre de 2026

Render privado usa el despliegue `dep-dcgele2fngtc73e42v7g` y la versión `73eefd2c715225c39184888362caeb0f8e0fd70e`. La revisión de la limpieza está en `530a6dff03ce940c4edacfec64f187d7890cffd6`.

| Control | Entorno y evidencia |
|---|---|
| Once identidades operativas independientes | [HTTPS, inicio de sesión, concurrencia y aislamiento](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49477138449). |
| Archivo de las cuentas | El [runner](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479184040) descifró el artefacto original y comprobó las once identidades. GitHub registró SHA-256 `2026b2fa5bd5151c46f23b159eccf97920f98525ab1dadc2c34ba5c014446029` para el ZIP. La copia del iPhone queda bajo custodia del organizador. |
| Seis perfiles | [HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479184040). Se retiraron cuatro identidades de ensayo. Las 99 peticiones negativas incluyeron 72 denegadas por campo y 27 rechazadas por revisión o estado. |
| Escritura y recuperación | [HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479784108). Nueve actas concurrentes, nueve reenvíos con nueva sesión y un conflicto de revisión reproducido entre los dos administradores. |
| Caducidad natural | [Ejecución y resultado](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479127095/job/152317974460). Verificar la conclusión de este trabajo individual. |
| Reversión de actas | Ensayada en PostgreSQL desechable y ejecutada en Supabase preproducción mediante el SQL autorizado. La verificación posterior encontró 140 partidos, 51 equipos, nueve campos y doce cuentas (nueve operadores, dos administradores y una superadministración). Cero diferencias frente a la copia previa, cero eventos públicos y privados y cero marcadores de ensayo. Huellas idénticas de equipos, campos, cuentas, roles y asignaciones. Revisión 21, nueve actas conservadas en auditoría y una anotación de reversión. |
| Operación durante el torneo | [Manual y lista de comprobaciones](OPERACION.md). Las pruebas físicas en iPhone y Windows siguen pendientes de evidencia. |

## Cierre y custodia

Conservar la copia cifrada de 67 tablas, su contraseña y el procedimiento de recuperación ya ensayado. El secreto `TROFEU_PREPROD_BACKUP` puede retirarse si todavía existe. Mantener `TROFEU_PREPROD_AUTH_INPUT` hasta disponer del resultado de caducidad y descartar una repetición. Después, retirar ese secreto del entorno GitHub `cuentas-preproduccion` y revocar exclusivamente la clave temporal Supabase `trofeu_cuentas_temporal`. Conservar la invitación privada activa y las credenciales de servicio de Render. Con el archivo cifrado custodiado y sin reejecuciones pendientes, retirar el artefacto de cuentas o dejar que venza su retención.

Dictamen vigente: **NO APTO para publicación oficial**. El cierre técnico exige confirmar la caducidad natural y registrar las comprobaciones físicas pendientes.

## Comprobación del importador y dispositivos

Se aplicaron las migraciones de consulta y confirmación internas exclusivamente en preproducción. La lectura directa de jugadores y técnicos continúa denegada. La prueba HTTPS [49487436024](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49487436024) descargó la plantilla, rechazó un archivo inválido, comprobó que la vista previa no escribe, rechazó dorsal duplicado y categoría incorrecta, confirmó y reenvió la plantilla. Administración y operación de campo obtuvieron 403 en lectura y confirmación. PostgreSQL registró una inserción y un reenvío sin cambios, ambos atribuidos al usuario temporal autenticado. La prueba retiró esa identidad.

La limpieza se limita a las tres filas ficticias y conserva la auditoría. El resultado alojado de la limpieza se verifica por separado. [Pasos de comprobación en Safari y Windows](PRUEBAS-DISPOSITIVOS.md).
