# Segunda fase · Calidad organizativa

La primera solución viable permanece en [el estudio original](../estudio/resultados/G-calendario.xlsx). Este directorio es independiente y contiene los calendarios de la segunda fase.

- [Informe comparativo y agendas protegidas](resultados/informe.md)
- [Excel comparativo, con finales y agendas protegidas](resultados/Comparativa-calidad.xlsx)
- [Cierre 18:30 y reserva de 12 minutos en las seis finales](resultados/1830-finales12-ampliado-calendario.xlsx)
- [Cierre 18:30 con menos traslados](resultados/reserva-1830-viajes-calendario.xlsx)
- [Cierre 19:00 con menos traslados y esperas](resultados/reserva-calidad-conjunta-calendario.xlsx)
- [Turnos 45/50, cierre 20:00 el 28](resultados/ref-con-reservas-calendario.xlsx)

- [Ocho minutos en todas las eliminatorias y doce en cada final, con menos traslados](resultados/reserva8-menos-viajes-calendario.xlsx)

## Reproducción

Los scripts leen el catálogo y las reglas deportivas del estudio original. Instala las dependencias de `../requirements.txt`. Desde este directorio:

```bash
python optimizar.py prueba.json --base ../estudio/resultados/G-solucion.json --estudio conjunto --cupo4 --segundos 80
python reservar.py resultados/1830-finales12-ampliado-solucion.json copia-reservada.json
python comparar.py ../estudio/resultados/G-solucion.json resultados ./revalidado
```

El registro de ejecuciones detalla los turnos, horas de cierre, límites de tiempo y vecindarios probados. Una búsqueda de CP-SAT que mantiene parte de G fija prueba solamente ese vecindario. Los archivos son para decisión de la organización y no se conectan a producción.
