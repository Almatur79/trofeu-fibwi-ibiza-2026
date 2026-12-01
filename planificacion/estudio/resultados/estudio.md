# Estudio comparativo A–H · Trofeu fibwi Ibiza 2026

**Simulaciones internas. Cambios pendientes de decisión de la organización.**

## Resultado por escenario

| Escenario | Cambio ensayado | Ejecución y resultado | Traslados | Consecuencia |
|---|---|---|---|---|
| A | Dos sedes para eliminatorias Cadete | Sin calendario verificado con las búsquedas realizadas. | Sin calendario completo para medir. | Coordinar eliminatorias en dos sedes y revisar viajes entre fases. |
| B | Separar los grupos Sub-11 | Sin calendario verificado. La variante regular inicial con traslado fijo de 45 minutos se probó inviable. | Sin calendario completo para medir. | Un campo base distinto por grupo. Puede requerir traslado al cuadro final. |
| C | A y B | Sin calendario verificado con las búsquedas realizadas. | Sin calendario completo para medir. | Combina los dos repartos de responsabilidad y sus posibles traslados. |
| D | Excepciones de sede solo el 29 | Sin calendario verificado con las búsquedas realizadas. | Sin calendario completo para medir. | Los cambios de sede dependen de la clasificación. Requiere plan de citación y transporte. |
| E | Solo mañana del 29 hasta las 14:00 | Inviable con turnos 42/44 y 45/50 según la cota exacta. La relajación a tiempo de juego sin margen deja abierta la cuestión. | Sin calendario completo para medir. | Reduce en 30 minutos la pausa prevista del 29. |
| F | Solo tarde del 29 hasta las 19:00 | Inviable con turnos 45/50 según la cota exacta. Con 42/44 no se encontró un calendario completo. | Sin calendario completo para medir. | Permite finales más tarde sin acortar la pausa. |
| G | B + D + F | **Viable en el modelo completo:** 146 partidos, calendario verificado. | 14 en la simulación. Cotas conservadoras 0–48. | Conserva las seis finales, CD Génova, CE Cide y la pausa de mediodía. |
| H | Retirar solo la protección conjunta de CD Génova | Sin calendario completo verificado. Un subproblema de Cadete, Infantil y Sub-11 fue factible. | Sin calendario completo para medir. | Solo diagnóstico. La coordinación conjunta de CD Génova quedaría desprotegida. |

## Recomendación

La mejor alternativa protegida comprobada es **B + D + F**. Se ordenaron los calendarios verificados por número de cambios, exposición a traslados, casos posibles de último turno de mañana y primero de tarde y minutos añadidos. Las cotas de transporte suman mínimos y máximos por equipo entre sus posibles trayectorias. La simulación utiliza un orden reproducible de clasificación con victoria del local en cada semifinal.

La mañana del día 29 termina como máximo a las 13:30 y la tarde a las 19:00. La pausa global real es de 126 minutos el 28 y 121 minutos el 29.

Hay 10 combinaciones posibles de último/primer turno alrededor de mediodía. El máximo observado por equipo y día es 5 partidos. Se han verificado 534 trayectorias y 108 pares de partidos de CD Génova. El modelo no limita a tres partidos diarios.

La recomendación queda limitada a las alternativas verificadas. El registro conserva las pruebas con una sola modificación, las combinaciones y las búsquedas guiadas. UNKNOWN indica una búsqueda no resuelta. INFEASIBLE se refiere al modelo concreto ensayado.

## Seis finales del escenario G · 29 de diciembre

| Categoría | Inicio | Fin de franja | Sede |
|---|---:|---:|---|
| Cadete | 15:30 | 16:14 | Sant Antoni |
| Benjamín Sub-9 | 16:12 | 16:54 | Sant Josep |
| Benjamín Sub-10 | 16:20 | 17:02 | Es Putxet |
| Alevín Sub-12 | 16:54 | 17:36 | Sant Josep |
| Infantil | 17:45 | 18:29 | Sant Antoni |
| Alevín Sub-11 | 18:18 | 19:00 | Sant Josep |

## Auditoría de reglas y márgenes

- Se mantuvieron los 146 partidos, 51 equipos y 6 categorías de la foto deportiva. Los partidos de grupos usan nombres reales. Los cruces muestran puesto, ganador o perdedor de origen y se desglosan por equipo como participación posible.
- Se reservaron ambas mitades de cada instalación mixta para fútbol 11 y una mitad para fútbol 7/8. Se incorporó Can Cantó y se verificó la rotación entre jornadas para cada categoría o grupo autorizado.
- Los turnos compactos reservan 42 min para F7/F8 y 44 min para F11. Quedan 3 y 1 minutos frente al tiempo reglamentario. El descanso libre siempre cubre un turno completo. Son márgenes ajustados para retrasos y tandas largas. El libro refleja el fin de juego y el fin de franja por separado.
- Los márgenes por carretera son estimaciones de 15–30 minutos según par de sedes más 15 minutos de citación. El verificador aplica el mayor entre el descanso de un turno y el margen intersede, ambos desde el fin de franja. Los trayectos de autobús y el protocolo para tandas prolongadas requieren confirmación antes de usar el calendario.
- Las seis finales se juegan por la tarde en Es Putxet, Sant Antoni o Sant Josep. El bloqueo de CE Cide se comprueba para cualquier puesto de grupo y resultado de semifinal.
- Jugar entre clubes de Ibiza y Mallorca el 27, el campo preferido para A/B, la cercanía a Sant Rafel y la pausa de cada equipo al mediodía son preferencias. No condicionaron la prueba inicial de factibilidad.

[Calendario G con cuatro vistas](G-calendario.xlsx) · [Validación G](G-validacion.json) · [Registro de ejecuciones](ejecuciones.json)
