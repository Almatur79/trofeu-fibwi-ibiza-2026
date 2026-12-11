# Jornada de certificación del 11 de diciembre

**NO APTO para producción.** Los resultados de esta jornada se obtuvieron en copias locales aisladas. Los datos de las capturas son de ensayo. El inventario oficial, producción, Render y main quedaron fuera de los cambios.

| Capacidad | Resultado y entorno | Evidencia o límite |
| --- | --- | --- |
| Conexión interrumpida después de guardar | Chromium interrumpió la respuesta tras la confirmación de PostgreSQL. Reabrió el navegador con el mismo perfil y conservó la petición pendiente. | `tests/jornada_browser.py` |
| Caducidad, recarga y reenvío | Se inyectó HTTP 401, se recargó el navegador, se inició sesión otra vez y se recuperó la misma clave. El marcador y los eventos conservaron un solo gol. | Chromium y PostgreSQL locales con identidad de ensayo. Falta repetir con sesiones HTTPS de destino. |
| Dorsal importado | El operador seleccionó un dorsal procedente de la RPC de importación. El evento mantuvo el UUID del jugador no publicado. | Chromium y PostgreSQL. La captura muestra el dorsal. |
| Jornada y concurrencia | Se disputaron 143 encuentros sintéticos, 29 eliminatorias y diez grupos con el rol SQL del trabajador. Dos operadores de campos distintos enviaron y reenviaron goles en paralelo. Se comprobaron descansos, reanudación, amarillas y anulación; se rechazó una tanda empatada antes de guardar una válida. | [Registro de ejecución](simulacro.jsonl). Identidad de ensayo. El calendario real queda pendiente de contraste en lectura. |
| Corrección y permisos | Actas ajenas rechazadas, revisiones obsoletas rechazadas y rectificación bloqueada tras los cruces dependientes. Los perfiles editoriales no pudieron cruzar sus permisos. | `tests/sport_inventory_integration.py` |
| Retrasos | Regresiones del planificador con retrasos de 30, 60 y 120 minutos, y restricciones de partidos iniciados. | `planner-core.test.cjs`. Se usó el modelo histórico. |
| Pantallas móviles | Nueve pantallas abiertas en Chromium a 390 y 412 px. Comprobación de desbordamiento en ambas medidas. | [Capturas JPG](capturas). Prueba emulada, con dispositivos físicos pendientes. |
| Rendimiento | El operador consulta juntos los jugadores de los dos equipos y mantiene la autorización por campo. El simulacro ejercitó escrituras simultáneas. | Se reutilizaron los resultados de 500 y 1.000. Esta jornada no lanzó carga contra Render. |
| Reinicio y reversión | Un proceso nuevo sirvió el gol persistido. El código anterior `a66f112` arrancó y leyó los 143 resultados del simulacro sin reescribir datos. | Reinicio y reversión locales. [Restauración ya verificada por huellas en 15 tablas](../entrega-preproduccion/entrega-restauracion.json). |

## Hallazgos

- **Crítico, corregido en la rama.** La clave de un envío ambiguo se perdía al cerrar el navegador y podía borrarse al caducar la sesión. En la aplicación integrada el evento pendiente se conserva por cuenta y se reenvía explícitamente con su identificador original. La cola conserva identificadores deportivos y el mínimo de datos del evento, sin nombres ni tokens. Si no puede guardar la petición localmente, avisa antes de enviarla.
- **Importante, corregido en la rama.** El contador visible de portada seguía mostrando 146 con un inventario de 143. Los tres contadores se actualizan desde la respuesta validada. Se agruparon las consultas de jugadores en el panel de campo.
- **Importante, pendiente.** Verificar que la versión corregida funciona con sesiones reales, dispositivos físicos y los identificadores, dependencias y asignaciones oficiales en lectura. Falta completar este control antes de la certificación. La presencia de resultados en el juego sintético no acredita ese inventario.

## Recuperación operativa

1. Si una escritura queda sin respuesta, conserva el dispositivo y vuelve a entrar con la misma cuenta. Reenvía desde «Acontecimientos pendientes». Ante un rechazo persistente, coteja el acta antes de registrar un evento nuevo. Usa el acta manual si no se puede validar.
2. Tras un reinicio, comprueba los resultados, eventos pendientes y revisión antes de reabrir operaciones. Si falla el despliegue, vuelve a la revisión anterior únicamente en el servicio afectado. Repite lectura pública y una verificación de campo en un entorno autorizado. La demostración local ya confirmó que la revisión anterior puede leer los datos escritos por la nueva.
3. Ante corrupción, conserva la base y restaura la copia en un destino separado. Compara eventos, actas, clasificaciones, cruces e historial antes de reconciliar. [Procedimiento de contingencia](../../../planificador/fiabilidad/CONTINGENCIA.md)

## Suites finales

Pasaron 68 pruebas Node, 43 Python (18 unitarias, 18 de integración y siete del oráculo) y cuatro Go con detector de carreras. El ensayo móvil del importador y el recorrido Chromium de recuperación también finalizaron correctamente. La doble pulsación del botón se ensayó en el recorrido de navegador antes de interrumpir la respuesta.
