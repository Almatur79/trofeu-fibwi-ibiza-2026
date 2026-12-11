# Validación del calendario oficial facilitado en el mensaje

**Dictamen NO APTO para publicar.** La simulación deportiva terminó los 140 partidos en las tres ramas de Sub-11. El horario facilitado contiene conflictos con las restricciones operativas acordadas. La organización debe resolverlos y confirmar las equivalencias de catálogo antes de aplicar cambios.

**Actualización.** La preparación técnica para preproducción privada y las observaciones organizativas se documentan por separado. [Paquete actualizado](PREPRODUCCION.md)

## Inventario y cruces

Se transcribieron los literales `rows` y `groups` del HTML facilitado en el mensaje. La numeración de evidencia es la posición de cada entrada de `rows` empezando por 1. Se conservaron horas, campos, orden y cruces. Los equipos se cuentan por categoría.

- 140 partidos, 51 equipos, seis categorías y nueve etiquetas de campo. Se disputan 17, 59 y 64 partidos los días 27, 28 y 29, respectivamente.
- Los 11 grupos contienen una sola vez cada pareja prevista. No se detectaron orígenes inexistentes, duplicados dentro de una rama de consolación, enfrentamientos contra el mismo equipo ni partidos programados antes de la resolución de su dependencia.
- Sub-11 tiene grupos de 5, 4 y 4. Las semifinales corresponden a A `1A–1B / 2A–1C`, B `1A–2B / 1B–1C` y C `1A–2C / 1B–1C`. Se cotejaron las nueve consolaciones contra las referencias de cada rama. [Cruces y filas de origen](validacion.json)
- En una base desechable de PostgreSQL, se cargaron los equipos, emparejamientos, campos y horas facilitados. Se introdujeron resultados de ensayo y penaltis válidos, se cotejaron las 11 clasificaciones y se finalizaron los 140 partidos para cada rama. Las 27 comprobaciones de consolación y las seis de semifinales coincidieron. Se verificaron los participantes persistidos, la conservación de horas y campos y la reversión de cada transacción. Esta prueba del motor de clasificación y persistencia se ejecutó por código y SQL local. [Ejecución](simulacion.log)

## Incidencias para la organización

| Control | Hallazgo |
| --- | --- |
| Franjas | 36 partidos exceden las franjas incluso usando los cierres ampliados de las 20:00 del día 28 y las 18:30 del día 29. El partido 1 empieza a las 14:00 del día 27. Varias jornadas usan parte de la pausa prevista. |
| Espacio entre partidos | Las finales Sub-9 y Sub-10 de las 17:30 y 18:20 se solapan un minuto en Sant Rafel 2 si se utiliza la reserva de penaltis. Otras siete transiciones dejan tres minutos libres donde se requieren cinco. |
| Descanso y carga | SD Portmany B Infantil tiene solo diez minutos entre sus partidos confirmados de las 16:00 y 17:00 del día 28. Hay 28 pares adicionales de descanso insuficiente en posibles recorridos y 35 combinaciones de equipo y jornada que podrían superar tres partidos. |
| CD Génova | 40 pares de partidos posibles no reservan margen suficiente según las estimaciones de traslado vigentes. Incluye la posibilidad de tener partidos simultáneos a las 15:00 del día 29 en Kiko Serra y Portmany. |
| Sedes | Tres finales están fuera del conjunto acordado, seis combinaciones de categoría o grupo y día se reparten entre sedes y dos repiten sede en días consecutivos. |
| CE Cide | Ningún cruce posible empieza exactamente a las 15:30 del día 29. Sí puede jugar a las 15:00 en Kiko Serra 2 en las ramas B y C si termina segundo. Conviene verificar con el club si su indisponibilidad cubre también esa franja. |
| Clausura | El último partido del día 29 acaba a las 19:57 con la reserva incluida. Los partidos de las 19:00 en Kiko Serra y Portmany salen del terreno a las 19:47 y 19:51. No está garantizada la llegada a Sant Rafel a las 20:30 con margen para retrasos y duchas. |

Los recuentos de recorridos usan los puestos de grupo y ambos desenlaces de cada semifinal. Las incidencias condicionales pueden ser mutuamente excluyentes. Las duraciones operativas empleadas son 45/50 minutos en grupos, 47/51 en eliminatorias y 51/55 en finales. El informe enlaza los detalles a las filas del mensaje. [Incidencias detalladas](validacion.json) · [Filas y correspondencias](integracion.json)

## Paquete de integración condicionado

[`integracion.json`](integracion.json) contiene las 140 filas de preparación, el inventario de equipos y categorías, los campos y las correspondencias contra el catálogo **local**. Los identificadores de ensayo son trazables a la fila o a la semifinal indicada por la fuente. La exportación marca `autorizado_para_importar: false`.

- Hay 45 coincidencias exactas de equipo, siete campos con un ID de ensayo presente en el catálogo local y 64 parejas de grupo con un ID histórico candidato único. La fuente facilita nombres y etiquetas. Falta confirmar seis equipos sin coincidencia exacta y el significado de `Portmany`, que en el ensayo se vinculó a `antoni`. Los 64 IDs históricos son evidencia para revisión, ya que el cambio de grupo u orden local/visitante puede requerir una decisión adicional.
- `Kiko Serra 1` y `Kiko Serra 2` son dos etiquetas de la fuente y el catálogo local tiene un único `kiko` configurado para F11. La simulación creó dos filas de campo F7/F8 exclusivamente dentro de la transacción local y las revirtió. La integración operativa necesita validar ambas pistas con la organización y adaptar el listado de campos del servidor, que usa el catálogo anterior para asignaciones de operador. El importador histórico exige IDs del inventario de 146 y queda fuera de esta integración.
- Primero, solicita la resolución de las incidencias y la confirmación de los IDs. Después, verifica inventario, permisos e integridad en una copia PostgreSQL y ensaya la actualización reversible de equipos, campos, partidos y asignaciones sin alterar actas existentes. Solo tras un resultado satisfactorio y la autorización correspondiente aplica el [procedimiento SQL y de despliegue existente](../cierre-definitivo/INTEGRACION.md) con copia de seguridad, pruebas HTTPS y reversión. El paquete actual carece de una migración activa para este calendario.

Para repetir la comprobación, ejecuta `python docs/certificacion/calendario-oficial/validar.py`. Para repetir la simulación, prepara una base desechable local de esquema equivalente, sin resultados ni datos personales, con el nombre fijo `trofeu_cert_calendario_oficial_local` y el puerto 55432. Ejecuta `simular.py` con las dependencias del repositorio y las credenciales de esa copia, y `exportar.py` para regenerar la correspondencia de catálogo. Los ensayos previos de los seis roles y las once cuentas se conservan. [Evidencias técnicas previas](../cierre-definitivo/README.md)
