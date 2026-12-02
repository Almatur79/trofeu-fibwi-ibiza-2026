# Candidato a aprobación · Trofeu fibwi Ibiza 2026

- [Calendario candidato de nueve hojas](resultados/Calendario-candidato.xlsx)
- [Informe comparativo y validación](resultados/informe.md)
- [Registro de ejecuciones](resultados/ejecuciones.json)

La base es el calendario de cinco minutos. Los huecos se cuentan desde el fin reservado del partido anterior. Se optimizaron hora con sedes fijas, sedes con horas fijas, alternativas combinadas y recortes de jornada. El informe compara el candidato verificado con la base. La clausura a las 20:30 presupone la confirmación municipal, los alojamientos y la capacidad de transporte previstos.

Para repetir la verificación y regenerar el Excel desde la solución archivada, con las dependencias de ../requirements.txt:

```bash
python verificar_entrega.py resultados ../calentamiento/resultados/calentamiento-5min.json
```
