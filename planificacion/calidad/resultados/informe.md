# Segunda fase de optimización · Trofeu fibwi Ibiza 2026

Simulaciones internas. Horas locales de Ibiza. El escenario G y sus archivos se conservan en el directorio de estudio original.

## Comparativa de calendarios verificados

| Alternativa | Cierre 28 | Cierre 29 | Descanso mínimo (min) | Viajes el 29 (simulación / cota superior) | Espera extra (min-equipo) | Máximo diario | Reserva 12 min en finales | Cruces insulares el 27 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| G original | 19:00 | 19:00 | 42 | 14 / 48 | 1458 | 5 | 0/6 | 8 |
| [18:30 · margen en las seis finales](1830-finales12-ampliado-calendario.xlsx) | 19:45 | 18:30 | 42 | 27 / 51 | 1282 | 4 | 6/6 | 12 |
| [18:30 · menos traslados](reserva-1830-viajes-calendario.xlsx) | 19:45 | 18:30 | 42 | 17 / 46 | 1785 | 4 | 1/6 | 12 |
| [18:27 · menor espera](1830-espera-calendario.xlsx) | 19:45 | 18:27 | 42 | 23 / 59 | 1277 | 4 | 0/6 | 12 |
| [19:00 · equilibrio logístico](reserva-calidad-conjunta-calendario.xlsx) | 19:00 | 19:00 | 42 | 13 / 48 | 1284 | 4 | 3/6 | 12 |
| [45/50 min · turnos de referencia](ref-con-reservas-calendario.xlsx) | 20:00 | 19:00 | 45 | 29 / 59 | 1291 | 4 | 1/6 | 12 |
| [19:00 · reserva en las 32 eliminatorias](reserva8-desde-finales12-calendario.xlsx) | 19:45 | 19:00 | 42 | 45 / 86 | 922 | 4 | 6/6 | 12 |
| [19:00 · búsqueda individual de espera](esperas-calendario.xlsx) | 19:00 | 19:00 | 42 | 14 / 48 | 990 | 5 | 0/6 | 8 |
| [19:00 · búsqueda combinada de proximidad](balance-calendario.xlsx) | 19:30 | 19:00 | 42 | 29 / 65 | 1758 | 5 | 0/6 | 8 |
| [reserva8-menos-viajes](reserva8-menos-viajes-calendario.xlsx) | 19:45 | 19:00 | 42 | 33 / 79 | 890 | 4 | 6/6 | 12 |

La variante con margen en las seis finales combina el fin a las 18:30 con cuatro partidos diarios como máximo. La alternativa de equilibrio logístico conserva el cierre a las 19:00 y reduce los viajes y la espera frente a G. La variante de turnos 45/50 traslada parte de la carga a la tarde del 28.

La espera es el tiempo libre adicional al descanso obligatorio entre partidos consecutivos en la misma sede y sesión. Se excluyen el almuerzo y los viajes. Los viajes simulados se cuentan con un mismo criterio de clasificación y resultado en todos los calendarios. La cota superior suma el máximo de cada equipo entre sus posibles trayectorias y puede superar lo que ocurriría en un solo torneo.

## Resultados de las pruebas

- Se ensayaron los turnos de 45/50 minutos con el día 28 hasta las 19:45 y las 20:00. Los resultados se registran con el alcance del vecindario de búsqueda. Un estado UNKNOWN deja la cuestión abierta.
- Se ensayaron cierres a las 18:30 y 18:00. El cierre incluye el fin reservado del último partido, sea final, tercer puesto o consolación. La ampliación usada en las pruebas es una hipótesis de estudio.
- Las alternativas con reserva individual añaden hasta 12 minutos por partido usando espacio comprobado en el campo, margen hasta el próximo partido y protección de CD Génova. Una tanda que exceda la reserva asignada requiere un protocolo de contingencia.
- La proximidad al CF Sant Rafel se mide por promedio de tiempo estimado desde la sede de Sant Rafel a las sedes de sus posibles encuentros. Es una aproximación de planificación, no una medición de tráfico.
- Las variantes de carga fijan o penalizan el máximo de cuatro partidos en las trayectorias completas. Las variantes de espera y sedes prueban esas mejoras por separado. La rotación, CE Cide, CD Génova, la compatibilidad de formatos, las sedes permitidas para finales y la pausa global siempre se verifican.

| Prueba | Estado CP-SAT | Turnos F7/F8 y F11 | Reserva pedida | Límite 28 | Límite 29 |
|---|---|---|---|---|---|
| 1800-desde1830 | INFEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:00 |
| 1830-combinado | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:30 |
| 1830-con-reservas | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:45 | 18:30 |
| 1830-espera-exacta | OPTIMAL | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:30 |
| 1830-espera | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:30 |
| 1830-finales12-ampliado | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:45 | 18:30 |
| 1830-finales12 | FEASIBLE | 42/44 | 0 min en eliminatorias / 12 mínimos en finales | 19:45 | 18:30 |
| 1830-foco | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:30 |
| 1830-sin-alargar28 | UNKNOWN | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 18:30 |
| 1830-viajes | OPTIMAL | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:30 |
| 1850-foco | UNKNOWN | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:50 |
| 1900-espera-exacta | OPTIMAL | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| balance | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:30 | 19:00 |
| calidad-conjunta | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| carga | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| cierre-libre | OPTIMAL | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| cierre1800-amplio | UNKNOWN | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:00 |
| cierre1800 | INFEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 18:00 |
| cierre1830-amplio | UNKNOWN | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 18:30 |
| cierre1830 | INFEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 18:30 |
| corto-flex | UNKNOWN | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 18:30 |
| equilibrado | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| esperas | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| insulares-opt | OPTIMAL | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| local | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| penaltis-amplio | UNKNOWN | 42/44 | 12 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| penaltis-fijo | INFEASIBLE | 42/44 | 12 min en eliminatorias / 0 mínimos en finales | 19:30 | 19:00 |
| penaltis-flex | INFEASIBLE | 42/44 | 12 min en eliminatorias / 0 mínimos en finales | 19:30 | 19:00 |
| penaltis-foco | INFEASIBLE | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 19:00 |
| penaltis | INFEASIBLE | 42/44 | 12 min en eliminatorias / 0 mínimos en finales | 19:30 | 19:00 |
| rafel-opt | OPTIMAL | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| rafel | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| ref-1945 | INFEASIBLE | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| ref-cierre1830 | UNKNOWN | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 20:00 | 18:30 |
| ref-con-reservas | VERIFICADO | 45/50 | Reserva individual hasta 12 min | 20:00 | 19:00 |
| ref-desde-finales12 | FEASIBLE | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 20:00 | 19:00 |
| ref-desde1830 | UNKNOWN | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| ref-margen28 | UNKNOWN | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 20:00 | 19:00 |
| reserva-1830-espera-exacta | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:45 | 18:30 |
| reserva-1830-espera | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:45 | 18:30 |
| reserva-1830-viajes | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:45 | 18:30 |
| reserva-calidad-conjunta | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:00 | 19:00 |
| reserva-desde1830 | INFEASIBLE | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 19:00 |
| reserva-esperas | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:00 | 19:00 |
| reserva-finales | INFEASIBLE | 42/44 | 0 min en eliminatorias / 12 mínimos en finales | 19:00 | 19:00 |
| reserva-insulares-opt | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:00 | 19:00 |
| reserva-local | VERIFICADO | 42/44 | Reserva individual hasta 12 min | 19:00 | 19:00 |
| reserva-media | UNKNOWN | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 19:00 |
| reserva12-d28 | UNKNOWN | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 20:00 | 19:00 |
| reserva5-flex | INFEASIBLE | 42/44 | 5 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| reserva8-cierre1830 | UNKNOWN | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 18:30 |
| reserva8-desde-finales12 | FEASIBLE | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 19:00 |
| reserva8-menos-viajes | OPTIMAL | 42/44 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 19:00 |
| reserva8 | INFEASIBLE | 42/44 | 8 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| tempo48 | UNKNOWN | 44/48 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| turnos-amplio | UNKNOWN | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| turnos-fijo | INFEASIBLE | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| turnos-flex | INFEASIBLE | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| turnos-foco | UNKNOWN | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| turnos-y-reserva | UNKNOWN | 45/50 | 8 min en eliminatorias / 12 mínimos en finales | 19:45 | 19:00 |
| turnos | INFEASIBLE | 45/50 | 0 min en eliminatorias / 0 mínimos en finales | 19:45 | 19:00 |
| viajes-cupo4 | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| viajes-exactos | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| viajes-flex | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |
| viajes | FEASIBLE | 42/44 | 0 min en eliminatorias / 0 mínimos en finales | 19:00 | 19:00 |

## Agendas protegidas y finales

El libro [Comparativa-calidad.xlsx](Comparativa-calidad.xlsx) contiene la agenda confirmada y todos los cruces posibles de CD Génova Cadete, CD Génova Sub-11 y CE Cide, además de las seis finales de cada variante verificada. Las siguientes tablas muestran G y las dos alternativas principales.

### G

| Final | Inicio y fin reservado | Sede |
|---|---|---|
| Cadete | 15:30–16:14 | Sant Antoni |
| Benjamín Sub-9 | 16:12–16:54 | Sant Josep |
| Benjamín Sub-10 | 16:20–17:02 | Es Putxet |
| Alevín Sub-12 | 16:54–17:36 | Sant Josep |
| Infantil | 17:45–18:29 | Sant Antoni |
| Alevín Sub-11 | 18:18–19:00 | Sant Josep |

#### CD Génova · cadete

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 09:00–09:44 | Sant Rafel | CD Génova – SD Portmany A | Confirmada |
| 28 | 12:40–13:24 | Sant Rafel | CD Génova – UD Ibiza | Confirmada |
| 29 | 09:00–09:44 | Kiko Serra | CD Génova – Sherdor FC Academy | Confirmada |
| 29 | 10:28–11:12 | Kiko Serra | Blackburn Rovers FC – CD Génova | Confirmada |
| 29 | 11:56–12:40 | Kiko Serra | 5.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 12:00–12:44 | Es Putxet | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 12:00–12:44 | Sant Antoni | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 12:40–13:24 | Kiko Serra | 4.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 15:30–16:14 | Can Cantó | 3.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 15:30–16:14 | Es Putxet | Perdedor de cadete-sf1 – Perdedor de cadete-sf2 | Tercer puesto posible |
| 29 | 15:30–16:14 | Kiko Serra | 5.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 15:30–16:14 | Sant Antoni | Ganador de cadete-sf1 – Ganador de cadete-sf2 | Final posible |

#### CD Génova · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 27 | 15:00–15:42 | Sant Josep | CD Génova – CD Puig d'en Valls B | Confirmada |
| 28 | 10:24–11:06 | Can Cantó | CD Génova – CF Sant Rafel | Confirmada |
| 28 | 15:30–16:12 | Can Cantó | CD Génova – CE Cide | Confirmada |
| 28 | 16:54–17:36 | Can Cantó | CD Génova – UD Ibiza | Confirmada |
| 28 | 18:18–19:00 | Can Cantó | FC Barcelona – CD Génova | Confirmada |
| 29 | 16:54–17:36 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 16:54–17:36 | Sant Rafel | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 18:18–19:00 | Sant Josep | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 18:18–19:00 | Sant Rafel | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

#### CE Cide · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 09:00–09:42 | Can Cantó | CE Cide – CD Puig d'en Valls B | Confirmada |
| 28 | 10:24–11:06 | Can Cantó | FC Barcelona – CE Cide | Confirmada |
| 28 | 11:48–12:30 | Can Cantó | CE Cide – CF Sant Rafel | Confirmada |
| 28 | 15:30–16:12 | Can Cantó | CD Génova – CE Cide | Confirmada |
| 29 | 09:00–09:42 | Sant Rafel | CE Cide – UD Ibiza | Confirmada |
| 29 | 16:54–17:36 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 16:54–17:36 | Sant Rafel | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 18:18–19:00 | Sant Josep | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 18:18–19:00 | Sant Rafel | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

### 1830-finales12-ampliado

| Final | Inicio y fin reservado | Sede |
|---|---|---|
| Alevín Sub-11 | 15:31–16:22 | Es Putxet |
| Benjamín Sub-9 | 16:03–16:54 | Sant Josep |
| Benjamín Sub-10 | 16:22–17:13 | Es Putxet |
| Infantil | 17:02–17:57 | Sant Antoni |
| Cadete | 17:13–18:08 | Es Putxet |
| Alevín Sub-12 | 17:36–18:27 | Sant Josep |

#### CD Génova · cadete

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 10:34–11:18 | Sant Antoni | CD Génova – UD Ibiza | Confirmada |
| 28 | 12:46–13:30 | Sant Antoni | CD Génova – Sherdor FC Academy | Confirmada |
| 29 | 09:10–09:54 | Sant Rafel | CD Génova – SD Portmany A | Confirmada |
| 29 | 10:38–11:22 | Es Putxet | Blackburn Rovers FC – CD Génova | Confirmada |
| 29 | 12:46–13:30 | Can Cantó | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 12:46–13:30 | Es Putxet | 5.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 12:46–13:30 | Kiko Serra | 4.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 12:46–13:30 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 17:13–18:08 | Es Putxet | Ganador de cadete-sf1 – Ganador de cadete-sf2 | Final posible |
| 29 | 17:37–18:30 | Kiko Serra | 3.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 17:46–18:30 | Can Cantó | 5.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 17:46–18:30 | Sant Rafel | Perdedor de cadete-sf1 – Perdedor de cadete-sf2 | Tercer puesto posible |

#### CD Génova · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 27 | 15:00–15:42 | Sant Josep | CD Génova – CD Puig d'en Valls B | Confirmada |
| 28 | 09:00–09:42 | Sant Rafel | CD Génova – UD Ibiza | Confirmada |
| 28 | 15:33–16:15 | Sant Rafel | CD Génova – CF Sant Rafel | Confirmada |
| 28 | 16:57–17:39 | Sant Rafel | FC Barcelona – CD Génova | Confirmada |
| 28 | 18:21–19:03 | Sant Rafel | CD Génova – CE Cide | Confirmada |
| 29 | 11:22–12:04 | Es Putxet | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 11:22–12:04 | Es Putxet | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 15:31–16:22 | Es Putxet | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 16:20–17:02 | Es Putxet | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

#### CE Cide · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 11:24–12:06 | Sant Rafel | CE Cide – CF Sant Rafel | Confirmada |
| 28 | 12:48–13:30 | Sant Rafel | FC Barcelona – CE Cide | Confirmada |
| 28 | 16:57–17:39 | Sant Rafel | CE Cide – UD Ibiza | Confirmada |
| 28 | 18:21–19:03 | Sant Rafel | CD Génova – CE Cide | Confirmada |
| 29 | 09:56–10:38 | Es Putxet | CE Cide – CD Puig d'en Valls B | Confirmada |
| 29 | 11:22–12:04 | Es Putxet | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 11:22–12:04 | Es Putxet | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 15:31–16:22 | Es Putxet | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 16:20–17:02 | Es Putxet | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

### reserva-calidad-conjunta

| Final | Inicio y fin reservado | Sede |
|---|---|---|
| Cadete | 15:30–16:15 | Sant Antoni |
| Benjamín Sub-9 | 16:12–17:03 | Sant Josep |
| Benjamín Sub-10 | 16:20–17:11 | Es Putxet |
| Alevín Sub-12 | 17:36–18:18 | Sant Josep |
| Infantil | 17:43–18:38 | Sant Antoni |
| Alevín Sub-11 | 18:18–19:00 | Sant Josep |

#### CD Génova · cadete

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 09:06–09:50 | Sant Rafel | CD Génova – Sherdor FC Academy | Confirmada |
| 28 | 12:46–13:30 | Sant Rafel | CD Génova – UD Ibiza | Confirmada |
| 29 | 09:00–09:44 | Kiko Serra | CD Génova – SD Portmany A | Confirmada |
| 29 | 10:28–11:12 | Kiko Serra | Blackburn Rovers FC – CD Génova | Confirmada |
| 29 | 11:56–12:40 | Kiko Serra | 5.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 11:56–12:51 | Es Putxet | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 12:02–12:46 | Sant Antoni | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 12:40–13:30 | Kiko Serra | 4.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 15:30–16:14 | Can Cantó | 3.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 15:30–16:14 | Kiko Serra | 5.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 15:30–16:15 | Es Putxet | Perdedor de cadete-sf1 – Perdedor de cadete-sf2 | Tercer puesto posible |
| 29 | 15:30–16:15 | Sant Antoni | Ganador de cadete-sf1 – Ganador de cadete-sf2 | Final posible |

#### CD Génova · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 27 | 15:00–15:42 | Sant Josep | CD Génova – CD Puig d'en Valls B | Confirmada |
| 28 | 11:24–12:06 | Can Cantó | CD Génova – UD Ibiza | Confirmada |
| 28 | 15:30–16:12 | Can Cantó | CD Génova – CE Cide | Confirmada |
| 28 | 16:54–17:36 | Can Cantó | CD Génova – CF Sant Rafel | Confirmada |
| 28 | 18:18–19:00 | Can Cantó | FC Barcelona – CD Génova | Confirmada |
| 29 | 16:54–17:36 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 16:54–17:36 | Sant Rafel | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 18:18–19:00 | Sant Josep | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 18:18–19:00 | Sant Rafel | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

#### CE Cide · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 09:18–10:00 | Can Cantó | FC Barcelona – CE Cide | Confirmada |
| 28 | 10:42–11:24 | Can Cantó | CE Cide – CD Puig d'en Valls B | Confirmada |
| 28 | 12:48–13:30 | Can Cantó | CE Cide – UD Ibiza | Confirmada |
| 28 | 15:30–16:12 | Can Cantó | CD Génova – CE Cide | Confirmada |
| 29 | 10:24–11:06 | Sant Rafel | CE Cide – CF Sant Rafel | Confirmada |
| 29 | 16:54–17:36 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 16:54–17:36 | Sant Rafel | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 18:18–19:00 | Sant Josep | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 18:18–19:00 | Sant Rafel | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

### ref-con-reservas

| Final | Inicio y fin reservado | Sede |
|---|---|---|
| Benjamín Sub-9 | 15:30–16:21 | Sant Josep |
| Alevín Sub-11 | 15:31–16:16 | Es Putxet |
| Benjamín Sub-10 | 16:22–17:10 | Es Putxet |
| Infantil | 17:10–18:00 | Es Putxet |
| Cadete | 17:10–18:00 | Sant Antoni |
| Alevín Sub-12 | 17:30–18:15 | Sant Josep |

#### CD Génova · cadete

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 11:55–12:45 | Sant Josep | CD Génova – SD Portmany A | Confirmada |
| 28 | 15:30–16:20 | Sant Josep | CD Génova – Sherdor FC Academy | Confirmada |
| 28 | 17:30–18:20 | Sant Josep | CD Génova – UD Ibiza | Confirmada |
| 29 | 10:15–11:05 | Sant Rafel | Blackburn Rovers FC – CD Génova | Confirmada |
| 29 | 12:40–13:30 | Can Cantó | 5.º grupo A – 3.º grupo B | Consolación posible |
| 29 | 12:40–13:30 | Es Putxet | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 12:40–13:30 | Sant Antoni | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 12:40–13:30 | Sant Rafel | 4.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 16:51–17:41 | Sant Rafel | Perdedor de cadete-sf1 – Perdedor de cadete-sf2 | Tercer puesto posible |
| 29 | 17:10–18:00 | Sant Antoni | Ganador de cadete-sf1 – Ganador de cadete-sf2 | Final posible |
| 29 | 17:41–18:36 | Sant Rafel | 5.º grupo A – 4.º grupo B | Consolación posible |
| 29 | 18:00–18:55 | Sant Antoni | 3.º grupo A – 3.º grupo B | Consolación posible |

#### CD Génova · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 27 | 15:45–16:30 | Sant Josep | CD Génova – CD Puig d'en Valls B | Confirmada |
| 28 | 09:00–09:45 | Can Cantó | CD Génova – CF Sant Rafel | Confirmada |
| 28 | 10:30–11:15 | Can Cantó | CD Génova – CE Cide | Confirmada |
| 28 | 19:15–20:00 | Can Cantó | FC Barcelona – CD Génova | Confirmada |
| 29 | 09:00–09:45 | Sant Rafel | CD Génova – UD Ibiza | Confirmada |
| 29 | 11:05–11:50 | Sant Rafel | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 11:05–11:50 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 15:31–16:16 | Es Putxet | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 15:31–16:16 | Es Putxet | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |

#### CE Cide · u11

| Día | Inicio y fin reservado | Sede | Enfrentamiento | Participación |
|---|---|---|---|---|
| 28 | 10:30–11:15 | Can Cantó | CD Génova – CE Cide | Confirmada |
| 28 | 12:00–12:45 | Can Cantó | CE Cide – UD Ibiza | Confirmada |
| 28 | 15:30–16:15 | Can Cantó | CE Cide – CF Sant Rafel | Confirmada |
| 28 | 18:30–19:15 | Can Cantó | CE Cide – CD Puig d'en Valls B | Confirmada |
| 29 | 09:00–09:45 | Es Putxet | FC Barcelona – CE Cide | Confirmada |
| 29 | 11:05–11:50 | Sant Rafel | 1.º grupo A – 2.º grupo B | Semifinal posible |
| 29 | 11:05–11:50 | Sant Rafel | 2.º grupo A – 1.º grupo B | Semifinal posible |
| 29 | 15:31–16:16 | Es Putxet | Ganador de u11-sf1 – Ganador de u11-sf2 | Final posible |
| 29 | 15:31–16:16 | Es Putxet | Perdedor de u11-sf1 – Perdedor de u11-sf2 | Tercer puesto posible |
