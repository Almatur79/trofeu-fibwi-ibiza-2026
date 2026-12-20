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

Para el torneo, consultar la [referencia vigente, la reversión y los umbrales de guardia](../cierre-tarea-4/CIERRE.md).

1. Solo tras la autorización, desplegar la rama con `TROFEU_PUBLIC_VIEW=off`, `TROFEU_PUBLIC_SQUADS=off` y `TROFEU_PUBLIC_UNTIL` ausente. Desde una red externa, verificar 401 anónimo, entrada de operador/Dirección, calendario y punto de reversión.
2. En la ventana aprobada, fijar `TROFEU_PUBLIC_UNTIL` con fecha y zona horaria en formato RFC 3339, mantener plantillas en `off` y activar `TROFEU_PUBLIC_VIEW=on`. El proceso arrancará cerrado. Dirección abre explícitamente la ventana mediante el control autenticado indicado abajo. Confirmar desde una red externa calendario público y denegación de actas, premios, perfiles y plantillas privadas.
3. Para cerrar antes de la fecha, Dirección ejecuta el cierre autenticado. Confirmar 401 en la portada y en `/api/publico` incluso con una copia en caché, mientras el personal conserva sus sesiones. El plazo produce el mismo cierre automático. Si se reinicia la instancia, arrancará cerrada y requerirá una nueva apertura presencialmente autorizada.
4. Si el control de Dirección no está disponible y hace falta corte urgente, **Suspend Service** interrumpe también al personal. Antes de reanudar, verificar que se dispone de una reversión privada segura. Para volver a la versión certificada, restaurar `3bd80104` mediante el despliegue `dep-dcjs26rtqb8s73f2rjcg`, confirmar ambos interruptores en `off` y verificar 401 anónimo, salud y acceso del personal. La reversión es de código. [Despliegue privado](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjs26rtqb8s73f2rjcg)

### Control de Dirección

Con una sesión individual de Dirección ya iniciada en la webapp privada del servicio y la invitación vigente, ejecutar en la consola del navegador esta orden para cerrar. La aplicación toma la sesión activa y la orden devuelve únicamente el estado HTTP.

```js
await fetch('/api/organizacion/ventana-publica', {
  method: 'DELETE',
  headers: {Authorization: 'Bearer ' + session.access_token}
}).then(response => response.status)
```

`204` confirma cierre. `401` o `403` requieren sesión válida de Dirección en el origen autorizado. `503` obliga a usar el procedimiento de incidente. Para abrir después de la autorización, usar la misma orden con `POST`. Exigir `204` y verificar desde otra sesión sin invitación. El control actúa sobre esta instancia de Render Free y no realiza ninguna escritura en Supabase ni entrega la credencial al usuario.
