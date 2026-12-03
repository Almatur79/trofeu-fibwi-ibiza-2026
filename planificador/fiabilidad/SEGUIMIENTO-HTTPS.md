# Seguimiento de certificación con HTTPS

**NO APTO para producción.** El perfil posterior de Dirección fija 500 usuarios de operación y 1.000 extraordinarios. Los escalones mayores se conservan como evidencia histórica. [Perfil vigente](CAPACIDAD-OPERATIVA.md) Se congelaron las auditorías específicas del calendario anterior y sus archivos se conservaron. Se usaron copias locales desechables para las pruebas de infraestructura y actas. Sigue pendiente el calendario del director.

## Carga recuperada y nueva

El registro local de la prueba de 60 minutos coincide byte a byte con el archivado. SHA-256 `d5305da79723667bc478a4b7da16ccb19f7198fc2574bb54bc50569e07cce49d`. Registró 1.169.000 respuestas HTTP 200 en 1.798 oleadas, 30 goles verificados y acta cerrada. La prueba usó el binario anterior y conexiones HTTP de loopback. [Registro completo](evidencia-certificacion/sostenida-60min.jsonl)

La segunda ejecución HTTPS verificó una CA de ensayo. Usó la pasarela con Go 1.27.4, dos procesos de entrada, backend integrado con los servicios locales y una cuota compartida de dos CPU. Cada lector abrió una nueva conexión TLS. p95 se calcula solo sobre las respuestas correctas.

| Lectores | Lecturas correctas | Fallos de conexión | p95 lectura | Confirmación del gol |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 0 | 181 ms | 128 ms |
| 500 | 500 | 0 | 888 ms | 386 ms |
| 1.000 | 1.000 | 0 | 1.381 ms | 729 ms |
| 2.500 | 2.500 | 0 | 3.311 ms | 1.728 ms |
| 5.000 | 4.423 | 577 | 5.232 ms | 2.024 ms |

La primera ejecución también falló el objetivo de carga. El peor pico de la segunda quedó en 88,46 % de lecturas correctas. El acta terminó con cinco goles y cinco eventos únicos, pese a repetir cada escritura. De 500 a 5.000 lectores hubo escrituras confirmadas durante la ráfaga. A 100, la latencia consta, pero las lecturas ya habían terminado al confirmarse el gol. [Ejecuciones y huella del binario](evidencia-https)

La entrada pública denegó autenticación, escritura, API privada y peticiones con Bearer. La entrada privada rechazó una lectura sin sesión y un origen ajeno. Las pruebas de Go con detector de carreras verificaron además que una cola anónima llena deja cupo para inicio de sesión y actas. La carga sí aumentó la latencia de las escrituras. La red, el backend y PostgreSQL son recursos compartidos. Se requiere ensayar el aislamiento de CPU y el acceso privado propuestos con el generador de carga en otra máquina. La campaña sostenida con el binario actualizado y bajo HTTPS sigue pendiente.

## Integración y recuperación

La ejecución adicional sobre PostgreSQL desechable y GoTrue completó 146 actas y 32 cruces decididos por penaltis. Probó los seis roles, concurrencia, revisiones y reenvíos. El arco 564→565 de `Handler.event` corresponde a anular un ID inexistente con un partido facilitado y autorizado. La prueba recibió 404 en el acta propia, 403 al omitir la asignación o indicar otro campo, y conservó el acta. El resultado previo de 217/218 se conserva como medición histórica. Esta ejecución ejercitó el arco mediante HTTP, sin recalcular el agregado de cobertura.

Al detener el backend integrado, ambas entradas HTTPS devolvieron 503. Tras reiniciarlo, la instantánea pública coincidió con la anterior al corte. Las pruebas Go pasaron con detector de carreras. Govulncheck no comunicó avisos en el binario ensayado usando la copia oficial de 4.885 registros; la imagen y la infraestructura de destino conservan su propio control de seguridad.

La imagen de integración existente ejecutó una optimización CP-SAT sin red con OR-Tools 9.15.6755, psycopg 3.2.13 y Europe/Madrid. La prueba adicional PostgreSQL/GoTrue también ejecutó el optimizador por sus rutas de integración. Falta validar en la máquina definitiva su capacidad combinada con TLS, operaciones y carga. La plantilla systemd se preparó, pero el verificador de unidades del entorno no pudo crear `/run/systemd` por estar en solo lectura. No se instaló ningún servicio en producción. [Configuración candidata](../produccion/https/README.md)

## Entrega pendiente del calendario

El importador comprueba el inventario y los horarios, genera el paquete de emergencia y puede sustituir el borrador bajo control de revisión, con historial y recuperación. Los ensayos comprobaron el análisis de un Excel sintético, el rechazo de fórmulas e IDs duplicados, los guardarraíles del destino, el control de revisión y rol en PostgreSQL y el caso de importar el mismo borrador. La regeneración del ZIP comprobó manifiesto, huellas y referencia al Excel. La primera sustitución con horarios distintos está pendiente del archivo definitivo. [Procedimiento de entrega](../produccion/ENTREGA-CALENDARIO.md)

El guion del simulacro incluye repetición de eventos, roles, alternativa manual, recuperación y conciliación. La lista diaria cubre los controles de apertura. Su ejecución con dirección y responsables de campo queda pendiente. [Simulacro y lista diaria](SIMULACRO-Y-JORNADA.md)
