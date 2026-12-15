# Certificación de preproducción · 15 de diciembre de 2026

Render privado usa el despliegue `dep-dcg6tjgu01pc73dh586g` y la versión `d722c42b7d1a479fe50a04e5fb213e78a82495f6`. La revisión de la limpieza está en `530a6dff03ce940c4edacfec64f187d7890cffd6`.

| Control | Entorno y evidencia |
|---|---|
| Once identidades operativas independientes | [HTTPS, inicio de sesión, concurrencia y aislamiento](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49477138449). |
| Archivo de las cuentas | El [runner](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479184040) descifró el artefacto original y comprobó las once identidades. GitHub registró SHA-256 `2026b2fa5bd5151c46f23b159eccf97920f98525ab1dadc2c34ba5c014446029` para el ZIP. La copia del iPhone queda bajo custodia del organizador. |
| Seis perfiles | [HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479184040). Se retiraron cuatro identidades de ensayo. Las 99 peticiones negativas incluyeron 72 denegadas por campo y 27 rechazadas por revisión o estado. |
| Escritura y recuperación | [HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479784108). Nueve actas concurrentes, nueve reenvíos con nueva sesión y un conflicto de revisión reproducido entre los dos administradores. |
| Caducidad natural | [Ejecución y resultado](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49479127095/job/152317974460). Verificar la conclusión de este trabajo individual. |
| Reversión de actas | Ensayada en PostgreSQL desechable y ejecutada en Supabase preproducción mediante el SQL autorizado. La verificación posterior encontró 140 partidos, 51 equipos, nueve campos y doce cuentas (nueve operadores, dos administradores y una superadministración). Cero diferencias frente a la copia previa, cero eventos públicos y privados y cero marcadores de ensayo. Huellas idénticas de equipos, campos, cuentas, roles y asignaciones. Revisión 21, nueve actas conservadas en auditoría y una anotación de reversión. |
| Operación durante el torneo | [Manual y lista de comprobaciones](OPERACION.md). Las pruebas físicas en iPhone y Android y los flujos de importación de Excel de extremo a extremo en el servicio alojado siguen pendientes de evidencia. |

## Cierre y custodia

Conservar la copia cifrada de 67 tablas, su contraseña y el procedimiento de recuperación ya ensayado. El secreto `TROFEU_PREPROD_BACKUP` puede retirarse si todavía existe. Mantener `TROFEU_PREPROD_AUTH_INPUT` hasta disponer del resultado de caducidad y descartar una repetición. Después, retirar ese secreto del entorno GitHub `cuentas-preproduccion` y revocar exclusivamente la clave temporal Supabase `trofeu_cuentas_temporal`. Conservar la invitación privada activa y las credenciales de servicio de Render. Con el archivo cifrado custodiado y sin reejecuciones pendientes, retirar el artefacto de cuentas o dejar que venza su retención.

Dictamen vigente: **NO APTO para publicación oficial**. El cierre técnico exige confirmar la caducidad natural y registrar las comprobaciones físicas pendientes.

## Comprobación del importador y dispositivos

La versión alojada consulta las filas existentes a través de la API directa usando el rol `authenticated`. La vista previa del panel depende de esa lectura. En preproducción se comprobó que `authenticated` carece de SELECT en `public.players` y `public.coaches`. Se mantiene el aislamiento de ambas tablas. El RPC de importación existe y está disponible para autenticados con control interno de superadministración. Una llamada directa al RPC no certificaría el recorrido por la interfaz.

Inventario previo: 0 jugadores, 0 técnicos, 0 jugadores privados y 0 auditorías de importación. El ensayo de escritura se detuvo antes de subir una plantilla. [Pasos de comprobación en Safari y Windows](PRUEBAS-DISPOSITIVOS.md).
