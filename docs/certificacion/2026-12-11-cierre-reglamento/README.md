# Cierre de validación reglamentaria

La comprobación local usa los criterios confirmados por la organización. El calendario oficial, su inventario y los cruces oficiales de consolación quedan a cargo de la validación externa. Los calendarios de prueba de 140, 143 y 146 partidos son sintéticos o históricos.

| Regla | Contraste |
| --- | --- |
| Grupos | Victoria 3, empate 1 y derrota 0. En empate de dos, diferencia global limitada por encuentro, enfrentamiento directo, Fair Play y goles encajados limitados. En empate múltiple, puntos y diferencia en la miniliga, Fair Play y goles encajados en la miniliga. El Fair Play corresponde al grupo completo. |
| Sorteo | Si todos los indicadores coinciden, el motor marca las posiciones afectadas como pendientes. La confirmación integrada conserva las posiciones decididas por los criterios deportivos. |
| Límite de goles | Se aplica por partido tanto a la diferencia como a los goles encajados que intervienen en el desempate. El acta guarda el marcador real. |
| Fair Play | Amarilla 1, doble amarilla 2 en total y roja directa 3. |
| Penaltis | Tras un empate se acepta un marcador válido de la serie inicial. Si se supera el máximo de cinco goles de la primera serie, el resultado debe quedar a un gol de diferencia. El acta conserva el marcador acumulado de la tanda. |
| Duración | 39 minutos para Sub-9 a Sub-12 y 43 para Infantil y Cadete, diferenciados de los turnos operativos y sus reservas. |
| Mejor segundo Sub-11 | Con los tres grupos terminados se comparan los cuatro coeficientes sin redondeo. La simulación ejercita los cruces de las ramas A, B y C y el sorteo. |

La discrepancia corregida permitía que una tanda como 7–4 superara la validación de la interfaz o del RPC legado, y que ese mismo resultado archivado asignara un finalista o un campeón. La prueba SQL aplica la corrección dos veces, verifica ambos RPC sobre una copia aislada y revierte los datos de prueba. En cualquier despliegue autorizado, aplicar `fixes/knockout_penalties_regulation.sql` después de `fixes/resolve_match_outcome_null.sql`.

| Evidencia | Resultado |
| --- | --- |
| [Node](node.log) | 69 superadas |
| [Python](python.log) | 25 superadas |
| [Motor y oráculo](deporte.log) | 12 superadas, incluidos 10.000 casos reproducibles de clasificación |
| [Planificador](planificador.log) | 18 superadas |
| [PostgreSQL](sql.log) | Validación de aceptación y rechazo, reasignación de ganador y perdedor, rechazo de dato archivado inválido y regresión de argumentos nulos |
| [140](140.log) | 140 partidos finalizados por ensayo HTTP/PostgreSQL, ramas A/B/C y sorteo |
| [143](143.log) | Ensayo HTTP/PostgreSQL con 29 eliminatorias, seis roles y dos actas simultáneas. Cero discrepancias |
| [146](146.log) | Torneo histórico por HTTP/SQLite, 32 cruces, semilla 2026120301. Cero discrepancias y misma huella agregada que en la regresión anterior |

La certificación de este bloque es local. La integración alojada y el despliegue siguen pendientes de autorización.
