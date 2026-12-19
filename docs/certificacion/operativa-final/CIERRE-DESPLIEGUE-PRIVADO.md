# Cierre del despliegue privado

## Candidata y reversión

Render activó `c320b50377a08b1d1c4cd489cf3a416391750fef` en preproducción privada. El único cambio de ese commit respecto de `6717656b762b5bd315cdb09543e5feccaf0cb97c` es el informe de certificación. Los commits siguientes de la rama vinculada contienen verificadores y documentación, con despliegue automático desactivado. El rediseño del Quiz permanece en `trabajo/rediseno-quiz`, commit `5b59f43`, fuera de la candidata.

- [Despliegue activo de Render](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjgqsm1egvs73bjjskg)
- [Despliegue anterior restaurable desde Render](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjg0ld6e07s73cr9c60)
- [Etiqueta de recuperación de `75c4eeec`](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/tree/trofeu-restauracion-pre-cierre-definitivo)

Si falla un control crítico, seleccionar el despliegue anterior en Render y ejecutar **Rollback**. Confirmar el SHA `75c4eeec` y los HTTP 200 de salud y 401 de las rutas privadas sin invitación. La reversión es de imagen y conserva los datos. Mantener el despliegue automático desactivado.

## Evidencias del servicio activo

| Área | Comprobación |
|---|---|
| Contenido HTTPS | HTML cotejado byte a byte tras retirar el bloque de variables y nonces que introduce el servidor. SHA-256 normalizado `04e750d4802da44fbd2545d808dd2fc5a47ad31d955557a173e47048cb3b4721`. Módulos de actas, premios y Quiz cotejados byte a byte. |
| Acceso anónimo | HTTP 401 en portada, copia pública, premios y control de competición, más HTTP 401 en HEAD de portada. La sonda de salud HTTPS identificó la pasarela privada. |
| Calendario y clasificación | Cotejo HTTPS fila a fila de los 145 partidos, los 53 equipos, nueve campos operativos y once grupos iniciales. La copia sin cambios devolvió HTTP 304 con cuerpo vacío. |
| Operador | Inicio de sesión por código y lectura del acta propia vacía. HTTP 403 para el acta de otro campo y para el informe general de premios. El acceso de demostración también recibió HTTP 403 en las dos rutas de premios. |
| Datos oficiales | Las huellas agregadas de las siete tablas comprobadas fueron idénticas antes y después. Resultado de solo lectura: 145 partidos, 53 equipos, 251 jugadores, 61 técnicos, 12 roles, 9 asignaciones y cero eventos. Cero votos y ganadores. RLS activa en las seis tablas principales comprobadas y en votos. Supabase deniega la lectura directa de jugadores y votos a `anon` y `authenticated`. |
| Rendimiento | En la primera ejecución del cierre, siete lecturas HTTPS en tandas de 1, 2 y 4 devolvieron 200 al primer intento, con máximo de 201 ms. La última ejecución confirmó otras siete lecturas al primer intento, con máximo de 404 ms. Se conserva el ensayo aislado de 3.000 lecturas en 60,1 s, once escrituras y once reenvíos sin duplicados. |
| Recuperación | La sonda HTTPS observó un 503 inicial emitido por la pasarela de copias con `Retry-After: 5`, seguido de recuperación al reintentar. La siguiente ejecución obtuvo la copia sin reintento. El incidente se registró en la pasarela de copias y su causa subyacente no quedó determinada. Chromium reprodujo 503 inicial, cobertura interrumpida, conservación de copia y reintento tras 429. Node comprobó pérdida de respuesta, reapertura, reenvíos simultáneos, caducidad y conflictos. |
| Pendiente de autenticación | La cuenta de campo estaba disponible. GitHub Actions no recibió el código de Dirección ni un conjunto válido para volver a abrir las once sesiones. Queda pendiente comprobar HTTPS de Premios con Dirección en el despliegue activo. Hay evidencia de esas once sesiones en una versión anterior y de once cuentas ficticias sobre el mismo backend en el ensayo aislado. |

[HTTPS, rendimiento moderado y operador](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50551598478) · [Cotejo exacto, recuperación y calendario](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50552014112) · [Última comprobación HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50552107076) · [Ensayo aislado y protocolo](DICTAMEN-LANZAMIENTO-2026.md)

Para completar la comprobación restante, configurar `TROFEU_PREMIOS_ADMIN_CODE` con un código vigente de Dirección en el entorno de GitHub `cuentas-preproduccion` y relanzar el verificador. No se necesita modificar cuentas, contraseñas ni datos del torneo. La alternativa física es abrir **Premios individuales → Ganadores → Imprimir** con una sesión de Dirección en preproducción, comprobar las seis categorías y cerrar sin guardar. Si se exige una nueva prueba de las once sesiones sobre el mismo despliegue, rehabilitar solo durante el ensayo los secretos cifrados `TROFEU_PREPROD_145_TEST_INPUT` y `TROFEU_PREPROD_145_GPG`.

Preproducción queda privada. Producción y los datos oficiales permanecen sin cambios. No se ha autorizado ni ejecutado la apertura pública.
