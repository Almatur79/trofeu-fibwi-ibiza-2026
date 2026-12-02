# Calentamiento entre partidos · alternativa 2

El Excel original tiene 132 transiciones entre partidos del mismo día que comparten campo. En 86 el siguiente partido empieza al terminar el bloque reservado del anterior. Hay 93 transiciones con menos de cinco minutos y 102 con menos de diez.

El modelo principal exige el hueco después del fin reservado, que ya incluye los penaltis. En las sedes mixtas un partido F11 bloquea ambas mitades. Las pruebas mantienen el turno completo de descanso antes del calentamiento, además de la protección de CD Génova. Se prueban primero los cierres vigentes y después se ensayan ampliaciones como propuestas. El modelo alternativo utiliza parte del margen ordinario en los partidos de grupo para calentar. Mantiene íntegro el margen de las eliminatorias y finales.

[Auditoría detallada del Excel original](Auditoria-huecos.xlsx)

| Calentamiento | Pruebas | Calendario completo |
|---:|---|---|
| 5 min | 8 INFEASIBLE, 2 OPTIMAL, 3 UNKNOWN | [Viable](calentamiento-5min.xlsx), clausura a las 20:30 · fin del 28 20:00, fin del 29 18:17 · 36 de 131 transiciones tienen al menos 10 minutos |
| 10 min | 4 INFEASIBLE, 2 UNKNOWN | Sin calendario completo verificado |

Los cinco minutos adicionales al bloque reservado son inviables en el modelo completo con cierres a las 19:00 y 18:00. Esto descarta también diez minutos adicionales en esas mismas franjas. Las pruebas que permitieron usar el margen de grupos o ampliar la jornada se detallan en el registro. Los horarios de un calendario ampliado son propuestas de estudio.

El hueco se mide entre partidos consecutivos que comparten campo. El acceso para calentar antes del primer partido de cada campo debe coordinarse con la instalación.

INFEASIBLE se aplica a la configuración indicada. UNKNOWN identifica una búsqueda que agotó su tiempo sin resolver la viabilidad. El recálculo mantiene la alternativa 2 original como referencia.
