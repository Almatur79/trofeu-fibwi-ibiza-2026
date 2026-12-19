# Propuesta de apertura controlada en la infraestructura existente

Rama independiente `trabajo/apertura-publica-controlada`. No es una autorización de lanzamiento. Base de trabajo: certificación interna del 19 de diciembre. La versión que presta servicio sigue siendo la candidata congelada; no desplegar esta rama sobre el servicio operativo antes de completar la certificación y la autorización de Dirección.

## Comportamiento y reversión

| Parámetro | Valor por defecto | Finalidad |
| --- | --- | --- |
| `TROFEU_PUBLIC_VIEW` | `off` | Solo `on` habilita las lecturas anónimas en la pasarela de Render. |
| `TROFEU_PUBLIC_SQUADS` | `off` | Solo `on`, junto con el anterior, permite acceder a la ruta de plantillas que filtra por `published is true`. |

Con ambos interruptores ausentes o en `off` se conserva la entrada privada original. Los valores desconocidos y la combinación incoherente impiden arrancar; no hay una apertura implícita. No se modifica la referencia del proyecto Supabase, el TLS, la identidad de la base ni las cuentas. No hay migraciones, nuevas funcionalidades deportivas ni cambio de calendario.

Cuando se autorice el modo público, los espectadores podrán consultar el calendario, escudos, equipaciones, información y recursos de Mi Trofeu / Quiz. El JSON público se sirve desde una copia separada y redactada: las fotos de equipo quedan fuera hasta una comprobación específica y no incorpora jugadores, técnicos ni eventos privados. Activar plantillas no sustituye la verificación de permisos de publicación registro a registro. La demostración temporal conserva su alcance más restrictivo incluso si en un futuro se habilita el modo público.

El personal de organización empieza por `/acceso` con su invitación, y después utiliza su cuenta individual habitual. Las rutas privadas, premios, votos y actas no admiten acceso anónimo; la pasarela nunca entrega la invitación interna al visitante. La excepción de audiencia no es una escritura deportiva y permanece limitada. Se conservan el carril de operaciones reservado, el límite de lecturas y los controles de permisos del backend. Los interruptores se leen al arrancar: para cerrar nuevamente, recuperar el despliegue privado previamente identificado o arrancar la configuración con ambos `off`; verificar acceso anónimo denegado y lectura por personal autorizado. No revertir una base activa.

## Certificación exigida antes de abrir

1. Regresión Go completa con detector de carreras, pruebas Python de los interruptores, y validación de la imagen en entorno aislado. No usar secretos ni datos del torneo para la CI.
2. Crear o reutilizar exclusivamente un entorno HTTPS de ensayo autorizado, con PostgreSQL desechable y fixtures sintéticos. Probar desde fuera que el modo cerrado devuelve 401 al calendario sin invitación. En modo público validar navegación completa, escudos, equipaciones, calendarios, clasificaciones, cinco idiomas, Quiz y el comportamiento de plantillas con ambos valores. Confirmar que no hay cookies internas ni datos privados en respuestas anónimas; comprobar que `GET` y `POST` de premios, actas, plantillas privadas y autenticación sin invitación son rechazados.
3. Con las cuentas ficticias de nueve campos y dos administradores, comparar carga simultánea por HTTPS externo con lecturas del espectador a 100/500/1.000/2.000 solicitudes escalonadas y 11 escrituras deportivas con sus reenvíos. Separar peticiones, concurrencia real y visitantes. Registrar p50/p95/p99, 200/304/429/5xx, máximo de guardado y reintentos, comprobar resultados persistidos y ausencia de duplicados. Probar restauración y huellas iniciales en copia. No escribir marcadores, votos o altas ficticias sobre Supabase operativo.
4. Revisión física en iPhone/Safari, Android/Chrome y escritorio. Probar la entrada de organización por `/acceso`, el acceso individual, el campo propio y la denegación del ajeno. Contrastar el inventario oficial vigente desde lectura autorizada.
5. Dirección autoriza expresamente la publicación y, por separado, qué registros de plantilla podrán ser visibles; preparar la ventana de apertura y el punto de restauración. Mantener el servicio cerrado si falta una comprobación. Tras una apertura autorizada, repetir el control anónimo y operativo desde una red externa.

Las pruebas unitarias no certifican la capacidad externa ni los permisos reales de la base alojada. En particular, queda pendiente la simulación HTTPS de escrituras bajo saturación. Este cambio no activa la web ni configura su alojamiento.

La regresión aislada incluye el simulacro PostgreSQL existente dos veces dentro de un contenedor cerrado a red externa, con un clúster nuevo en cada ejecución: por defecto y con apertura explícita sobre registros sintéticos. Coteja la visibilidad de la plantilla publicada, el escudo, el rechazo a operaciones anónimas y la actualización de los resultados tras las escrituras autenticadas. No mide la conexión TLS externa de Render.
