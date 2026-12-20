# Continuidad operativa · 27, 28 y 29 de diciembre

## Antes de la primera jornada

- Dirección designa un responsable de guardia y un enlace por cada uno de los nueve campos. Anota sus canales internos en el ejemplar de organización.
- Descarga el [paquete de emergencia](../operativa-final/Paquete-emergencia.zip), descomprímelo y verifica sin conexión el PDF del calendario y el registro editable. Distribuye copias impresas o locales a los nueve campos. Custodia las hojas de campo en el circuito interno.
- Ten a mano el [despliegue de recuperación privado](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjrrrs0916s73bs1rig), commit `8feca2b`. La reversión es de código y conserva las actas de Supabase.

## Apertura de cada jornada

- Treinta minutos antes, comprueba el saldo agregado de Render y Supabase y registra la hora, el saldo y el despliegue. Abre `/healthz`, espera un HTTP 200 y valida el calendario HTTPS desde móvil. Si la instancia estaba dormida, vuelve a comprobarla tras 60 segundos antes de considerar que hay una avería.
- Dirección y cada responsable comprueban acceso, campo y primer partido. Antes del primer encuentro, compara los pendientes de actas con el registro del día anterior. Mantén fuera de la base oficial los partidos de ensayo.
- Con la apertura ya autorizada, verifica por separado el acceso de espectadores y el de organización. Mientras falte autorización operativa, conserva la preproducción cerrada.

## Saturación, 429 y 503

- Si el marcador público se retrasa pero los responsables siguen guardando actas, conserva el ritmo de registro y deja que las consultas recuperen su cadencia. Registra hora, códigos HTTP y campo. Evita recargas repetidas.
- Si dos campos acumulan guardados sin confirmar, aparecen 503 consecutivos o la previsión de transferencia supera el saldo, Dirección comprueba el panel y, si el público está abierto, ejecuta el cierre de emergencia. Comprueba 401 en la portada y en `/api/publico` desde una sesión sin invitación. Verifica desde otra sesión que los responsables siguen entrando. [Control autenticado de cierre](../operativa-final/CIERRE-APERTURA-SEGURA.md#control-de-dirección)
- Si el cierre autenticado no responde, mantén los campos en modo manual. Solo Dirección puede decidir suspender el servicio completo, que también interrumpe al personal. Comprueba el acceso privado al reanudar, con ambos interruptores públicos en `off`.

## Pérdida de Internet y recuperación

- Si se lee «Guardando el acta…», espera. Si aparece «Pendiente de confirmación», conserva el navegador y la sesión. Usa el reintento de esa misma operación cuando se habilite. Si la sesión caduca, vuelve a entrar con la misma cuenta en el mismo navegador.
- Mientras no haya confirmación, registra en el soporte manual el partido, campo, hora oficial, marcador, eventos y quién lo valida. Marca la anotación como pendiente y avisa al responsable de guardia. No limpies el almacenamiento del navegador.
- Al recuperar conexión, contrasta acta e historial antes de transcribir. Deja que la cola existente se resuelva primero. Introduce una sola vez lo que falte y registra quién lo concilió. Si hay discrepancia, remítela al Comité. Revisa clasificación y cruce antes de iniciar una eliminatoria afectada.
- Ante una caída general, mantén el calendario manual. Vuelve al despliegue de recuperación si se confirma una regresión de código. Después, verifica salud, cierre anónimo, acceso de Dirección y de un operador y conservación de actas recientes. Usa una restauración de base de datos solo si se confirma pérdida de datos y Dirección ha autorizado el procedimiento correspondiente.

## Cierre de jornada

Dirección coteja confirmaciones y pendientes de los nueve campos, conserva el registro manual y verifica las clasificaciones y los cruces de la jornada siguiente. Registra consumo y disponibilidad al final de cada día. Mantén preparada la misma secuencia para los días 28 y 29.
