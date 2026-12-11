# Compatibilidad del cuadro Sub-11 de 140 partidos

La revisión congelada `4d738e5` conserva su historial. Este cambio responde al nuevo formato comunicado por la organización. Se verificó sobre datos ficticios. El calendario definitivo, Supabase alojado, Render, producción y main quedan fuera de esta intervención.

## Contrato de integración

El motor construye los grupos desde los enfrentamientos activos y presenta los nombres y grupos usando los equipos del catálogo normalizado. Para reconocer el cuadro nuevo debe encontrar exactamente 13 equipos Sub-11 distintos en A, B y C, con grupos de 5, 4 y 4. La comprobación de preimportación debe cotejar esa pertenencia con los 51 equipos del calendario final, los 140 ID únicos y las dependencias aprobadas. El calendario permanece en modo consulta mientras no exista un modelo de edición autorizado.

Los campos existentes `home_source` y `away_source` representan el origen de cada plaza. No se requiere una tabla nueva.

| Partido | Local | Visitante |
| --- | --- | --- |
| Semifinal 1 | `SF:1H` | `SF:1V` |
| Semifinal 2 | `SF:2H` | `SF:2V` |

Las cuatro plazas anteriores codifican la matriz comunicada. No dependen del nombre ni del orden de los ID de semifinal. Final y tercer puesto referencian los ID reales con `W:<id>` y `L:<id>`. Los cruces de consolación necesitan orígenes explícitos para cada lado y al menos un origen condicional de la forma `BR:<origen si A>|<origen si B>|<origen si C>`. Cada origen es una plaza de grupo o una referencia a un partido de la misma categoría. Los dos partidos de consolación ensayados son ejemplos ficticios. **No se deben importar esos ejemplos.**

El motor conserva los cruces pendientes hasta que dirección registra en «Confirmar clasificaciones y asignar cruces» la decisión documentada del Comité. Comprueba los puestos de los tres grupos, la pertenencia del segundo, la revisión y que ningún cruce Sub-11 esté iniciado. Registra la referencia en el historial interno y guarda los puestos y cruces en una transacción. Las rectificaciones y los cambios de orden que afecten a los grupos antes de disputar cruces invalidan la selección. Los orígenes incoherentes, los equipos duplicados en un partido y las dependencias circulares se rechazan.

No se ha podido contrastar un criterio aprobado de comparación entre segundos de grupos de distinto tamaño. El enlace al reglamento publicado devolvió 403 desde este entorno. La aplicación no calcula un mejor segundo por puntos, coeficientes o partidos descartados sin una regla aprobada. La confirmación documentada del Comité permite avanzar con un resultado oficial. [Reglamento citado por el proyecto](https://www.trofeuibiza.com/_files/ugd/e7f2df_8764b4c0981a42d0aaa7d94786fc559c.pdf)

## Evidencias aisladas

- [140 partidos y 51 equipos](sub11-140.jsonl). El proceso HTTP integrado con PostgreSQL guardó las tres matrices A, B y C. Rechazó una cuenta sin permiso, un equipo que no era segundo, una revisión obsoleta y un cambio tras el inicio de una semifinal. No publicó la referencia del Comité.
- Las pruebas Python comprueban dos consolaciones ficticias para cada rama, semifinal decidida por penaltis, final y tercer puesto, grupos incompletos y referencias inválidas. El paquete utiliza los ID explícitos para garantizar la resolución.
- [Regresión 143 en PostgreSQL](sub11-143.jsonl) · [Regresión histórica 146](sub11-146.jsonl). Ambas sin discrepancias. La huella del escenario histórico se conservó.

**NO APTO para certificación del calendario definitivo** hasta contrastar en lectura el calendario de 140, recibir la tabla oficial de consolación de las tres ramas y confirmar la regla aprobada o el procedimiento de decisión del Comité. Tampoco se verificó la interfaz nueva en la infraestructura alojada. La importación y el despliegue corresponden a su coordinación separada.

Pasaron 22 pruebas unitarias Python, 18 de integración histórica y 8 del oráculo. Las 68 pruebas Node y cuatro Go, con detector de carreras, también pasaron. Chromium local mostró el total de 140 y el Grupo C de Sub-11 a 390 px. Este recorrido fue de lectura.
