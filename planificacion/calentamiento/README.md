# Calentamiento entre partidos

- [Informe de las pruebas](resultados/informe.md)
- [Auditoría de huecos de la alternativa 2](resultados/Auditoria-huecos.xlsx)

La auditoría se basa en la alternativa 2 de la franja autorizada, idéntica al Excel adjunto. Cada transición se analiza en el campo físico de juego. El calendario anterior y sus archivos se conservan.

Con las dependencias de ../requirements.txt:

```bash
python optimizar.py prueba.json --base ../franja-autorizada/resultados/2-mas-concentrado.json --acto 1230 --cierre28 1140 --cierre29 1080 --calentamiento 5 --estudio conjunto --movilidad 3 --solo-viabilidad --sin-pista --segundos 100
```

El modo usar-margen-grupos prueba si el tramo final del turno de un partido de grupo puede destinarse al calentamiento. En todo caso, conserva la reserva de penaltis y el descanso por equipo.
