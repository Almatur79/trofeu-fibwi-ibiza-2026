# Matriz final de auditoría local

**NO APTO para producción.** Revisión y ensayos nuevos sobre la rama de certificación. Las operaciones de prueba se hicieron con datos ficticios en copias aisladas. Sin cambios en Render, Supabase alojado, producción, main, calendario oficial ni partidos permanentes.

| Bloque | Verificado en local | Pendiente en infraestructura real |
| --- | --- | --- |
| Clasificaciones | Comparación con el oráculo en empates y diferencia limitada. Tandas, referencias y confirmación de orden comprobadas. La regresión histórica conserva su huella. | Contrastar el inventario oficial en lectura y validar sus casos reglamentarios. |
| Eliminatorias y clasificación | Ganadores, perdedores y fuentes de grupo. Participantes fijos conservados. Se rechazan orígenes inexistentes, ciclos y posiciones inválidas. | Revisar los cruces oficiales con los identificadores y dependencias vigentes. |
| Corrección deportiva | Revisión obsoleta rechazada. La anulación conserva el historial. Rectificación bloqueada con dependencias ya disputadas. | Sesiones reales y confirmación de los perfiles desplegados. |
| Nuevos retrasos y campos | Rondas de 30, 60 y 120 minutos en el planificador histórico y validación de formatos, descanso y partidos iniciados. | El planificador histórico mantiene bloqueada la edición para un inventario distinto. |
| Actas de campo | Nueve campos y nueve operadores. 18 peticiones de gol y 18 de amarilla dieron exactamente nueve goles y nueve tarjetas. Nueve actas finalizadas. Operación desde campo ajeno rechazada. | La prueba mide este entorno aislado, sin acreditar la latencia de HTTPS o capacidad de Render. |
| Permisos | Seis perfiles en API. PostgreSQL con privilegios del trabajador, rechazo de actas ajenas y prueba de separación editorial. | Verificar sesiones de Auth reales para los seis perfiles y acceso directo a la infraestructura definitiva. |
| Importación y menores | SQL con reversión y datos ficticios. El reenvío normaliza los nombres históricos de jugadores y técnicos. Un gol real de la copia apunta al UUID del dorsal importado. | Desplegar la revisión SQL final en pruebas cuando se autorice. Repetir el recorrido HTTPS con cuentas ficticias. |
| Equipaciones | Validación de imágenes, optimización, vista pública y permisos. Una edición con revisión antigua devuelve 409 y desaparece el riesgo de sobrescribir la otra edición. | Verificar el formulario, el selector de archivos y el guardado en un teléfono físico bajo HTTPS. |
| Pérdida de conexión | Chromium tras doble pulsación, pérdida de respuesta, cierre del navegador, 401, recarga y reenvío. Un solo gol persiste al reiniciar. | Ensayar interrupciones reales de Wi-Fi y datos móviles. |
| Operador y consistencia visual | Cancelar no muestra «guardado». Estados y minuto legibles, guía para elegir partido, nueve JPG a 390 y 412 px. Se abrió el importador y se verificó el envío con API simulada. | Recorrido exhaustivo de controles secundarios, enlaces externos, navegadores físicos y cinco idiomas. |
| Copia y reversión | Se conserva la restauración previa de 15 tablas. Arranque anterior y reinicio ensayados en una copia. Consultas de comprobación del paquete SQL ejecutadas en un fixture local. | Restauración de Auth y reversión real de Render requieren ventana e infraestructura autorizadas. |

## Hallazgos resueltos

- **Crítico para la integridad deportiva.** El cuadro podía borrar participantes ya asignados cuando faltaba una fuente y depender del orden de las filas para resolver cruces encadenados. Se preservan las asignaciones explícitas y se validan orígenes y dependencias.
- **Importante.** El operador recibía confirmación de guardado incluso si cancelaba un diálogo. Chromium verificó la cancelación, el mensaje correcto y cero escrituras.
- **Importante.** La equipación de otro administrador podía sobrescribirse sin aviso. El guardado exige la revisión leída y rechaza una edición obsoleta.
- **Importante.** Nombres históricos con espacios internos repetidos podían producir rechazos o duplicados. PostgreSQL comprobó la reimportación normalizada sin filas extras.
- **Secundario.** Se añadió una etiqueta visible de minuto y se hicieron legibles los estados de partido para la primera visita del responsable.

## Evidencia reproducible

- [Nueve campos](nueve-campos.jsonl) · [143 partidos en PostgreSQL](simulacion-143.jsonl) · [146 históricos](regresion-146.jsonl)
- [Capturas reales de Chromium](capturas). Están separadas de las de la jornada anterior.
- [Paquete de despliegue y reversión](DESPLIEGUE.md) · [Manual por perfil](MANUAL.md)

Pasaron **68 Node, 44 Python y 4 Go**, además de la regresión SQL, los dos simulacros completos, el ensayo concurrente y los recorridos Chromium. La identidad usada en el simulacro local es ficticia. Ningún resultado acredita un nuevo despliegue ni certifica los 143 partidos oficiales.

La imagen Docker se construyó localmente. La prueba sin red confirmó que incluye Pillow, OR-Tools y psycopg. [Registro Chromium](chromium.log) · [Comprobaciones SQL locales](sql-local.log)
