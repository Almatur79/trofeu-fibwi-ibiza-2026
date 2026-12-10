# Motor deportivo con inventario activo

**NO APTO para certificación final.** La aplicación integrada calcula los partidos y grupos con el inventario activo de PostgreSQL. Las operaciones de acta y asignación usan los partidos y campos vigentes. La proyección pública incluye su propio total. El navegador y la pasarela comprueban que ese total coincide con los registros y rechazan identificadores vacíos o duplicados.

La edición de horarios, publicación desde el planificador y exportación de su borrador quedan bloqueadas si el inventario activo difiere del modelo histórico. En ese caso el calendario se consulta en modo lectura y la dirección conserva el panel deportivo. Se mantienen los archivos, la semilla y las migraciones del escenario histórico. Las reglas deportivas de desempate se han conservado.

## Evidencias finales

| Ensayo | Resultado |
| --- | --- |
| JavaScript | 65 superadas, 0 fallidas |
| Python | 15 unitarias, 18 de integración y regresión y 7 del verificador, todas superadas |
| Go con detector de carreras | 4 superadas, incluidos 143 y 146, proyección incompleta y duplicados |
| Chromium emulado a 390 px, aplicación local y PostgreSQL | La pantalla pública mostró 143 partidos sin desbordamiento horizontal |
| Simulación histórica HTTP con SQLite | 146 partidos, 32 cruces, cero discrepancias. La huella coincide con la regresión previa |
| Simulación HTTP con PostgreSQL 17 y permisos de `trofeu_worker` | 143 partidos, 29 cruces, diez grupos, seis perfiles y dos campos simultáneos. Cero discrepancias |

En el escenario de 143 se retiraron tres cruces de consolación sin dependencias solo de una copia local desechable. Se compararon tablas y desempates con el oráculo, se confirmaron empates por dirección y se comprobó la asignación de ganadores y perdedores, con tandas de penaltis. Se verificaron los reenvíos sin duplicados, el rechazo a un campo ajeno, los conflictos de revisión, la rectificación bloqueada tras activar cruces y la separación de comunicación y publicidad. La identidad se simuló en el adaptador de Auth. La resolución de roles y los accesos a datos sí usaron la aplicación y PostgreSQL reales.

- [Escenario sintético de 143](143-postgresql.jsonl)
- [Regresión histórica de 146](146-historico.jsonl)

No se modificaron ni se importaron los horarios oficiales. Los resultados acreditan compatibilidad funcional con el tamaño de 143 en una topología de ensayo. Falta contrastar los identificadores, las dependencias y las asignaciones del inventario definitivo mediante lectura y verificar perfiles y sesiones reales en el despliegue. Esta fase no aplicó correcciones en Supabase ni desplegó Render. La pasarela y el servidor que emite `matchCount` se deben actualizar juntos cuando el equipo de despliegue realice su intervención.
