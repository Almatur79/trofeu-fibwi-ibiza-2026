# Ampliación del primer día y clausura

- [Informe A–E](resultados/informe.md)
- [Excel comparativo, partidos del 27 y llegadas](resultados/Estudio-ampliacion.xlsx)
- [Registro de OR-Tools](resultados/ejecuciones.json)

El estudio usa la foto deportiva del directorio de estudio y conserva los calendarios previos. Los calendarios completos exportados solo admiten hasta tres partidos diarios por equipo en todas las trayectorias. Los cruces de clasificación aparecen como posibles. El límite de llegada a Sant Rafel incluye ducha, trayecto y contingencia. El acceso al recinto sigue pendiente de confirmación municipal.

Para reproducir una búsqueda, con las dependencias de ../requirements.txt:

```bash
python optimizar.py corrida.json --base ../calidad/resultados/1830-finales12-ampliado-solucion.json --variante C --acto 1230 --estudio conjunto --movilidad 3 --turnos 45 50 --penaltis 8 --penaltis-final 12 --cierre28 1200 --solo-viabilidad --sin-pista --segundos 150
```

El registro diferencia los ajustes y resultados de cada ejecución. El estudio y la verificación solo consultan archivos de planificación.
