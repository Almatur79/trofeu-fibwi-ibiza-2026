# Apertura segura sobre la infraestructura existente

Base certificada `c320b50`. La rama `trabajo/apertura-segura-final` usa el mismo servicio y esquema. No requiere migraciones ni publica el servicio por sí sola. La instantánea anónima proyecta únicamente los campos que consulta el público. Las fotos y las revisiones operativas se omiten, y la plantilla queda deshabilitada con `TROFEU_PUBLIC_SQUADS=off`. La demostración y los espectadores comparten cuota entre sí. Las lecturas invitadas tienen su propia cuota y las escrituras conservan su carril.

## Evidencia ejecutada

- Pasarela Go con detector de carreras y pruebas Python de configuración.
- Integración sobre TLS verificado en loopback y PostgreSQL desechable, sin red externa. Los perfiles de operador y Dirección se simularon en Auth. Las decisiones de ámbito y el inventario se comprobaron contra el backend y PostgreSQL reales del contenedor.
- La copia anónima devolvió 145 partidos, 53 equipos y 11 grupos. Bajo carga obtuvo 27 respuestas HTTP 200 y 45 HTTP 429; después recuperó HTTP 200. No emitió la cookie de invitación ni datos privados.
- El operador pudo leer su acta, recibió 403 en la ajena y Dirección la pudo leer. La portada, el calendario incluso con ETag, los escudos y las plantillas devolvieron 401 inmediatamente al vencer la ventana. La sonda de salud, el formulario de invitación y el acceso del personal siguieron operativos.
- Se conserva como evidencia separada el ensayo anterior por el proxy externo de Render y Supabase gestionado. Sus 3.000 lecturas y once escrituras con reenvío corresponden a la candidata privada previa. En este cambio no se abrió el servicio de Render ni se presentó la simulación como tráfico público real.

Reproducir la integración con la imagen de `planificador/preproduccion/render/ensayo/Dockerfile`, en un contenedor `--network none`, ejecutando `bash docs/certificacion/calendario-145/ensayar.sh` con `TROFEU_CERT_CACHE=1`, `TROFEU_CERT_CIERRE_PUBLICO=1`, el directorio de binarios de PostgreSQL en `PATH` y `TROFEU_CERT_PASARELA=/usr/local/bin/trofeu-gateway`. Usa un clúster nuevo por ejecución.

## Apertura y cierre

1. Solo tras la autorización, desplegar la rama con `TROFEU_PUBLIC_VIEW=off`, `TROFEU_PUBLIC_SQUADS=off` y `TROFEU_PUBLIC_UNTIL` ausente. Desde una red externa, verificar 401 anónimo, entrada de operador/Dirección, calendario y punto de reversión.
2. En la ventana aprobada, fijar `TROFEU_PUBLIC_UNTIL` con fecha y zona horaria en formato RFC 3339, mantener plantillas en `off` y activar `TROFEU_PUBLIC_VIEW=on`. Confirmar externamente acceso a calendario y ausencia de acceso a actas, premios, perfiles y plantillas privadas. La fecha cierra el acceso de espectadores sin reiniciar ni depender del estado de caché.
3. Para un corte urgente antes de la fecha, usar **Suspend Service** en Render. El corte operativo del servicio completo afecta temporalmente al personal. A continuación, preparar el despliegue privado con los dos interruptores en `off` y la fecha eliminada. Confirmar que no se vuelve a servir el despliegue público durante la recuperación. Si la plataforma requiere reanudación previa, mantener la suspensión hasta disponer de una reversión privada segura. No modificar la base.
4. Si el servicio está estable y no se requiere corte de emergencia, restaurar el despliegue privado `dep-dcjgqsm1egvs73bjjskg`. Verificar 401 anónimo, respuesta de salud y acceso del personal. El despliegue certificado `c320b50` queda como referencia restaurable. [Despliegue privado](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjgqsm1egvs73bjjskg)
