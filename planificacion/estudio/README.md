# Estudio de viabilidad A–H

Este directorio contiene simulaciones para revisión, la foto deportiva de los 146 encuentros y un verificador independiente. Los cruces conservan su origen de clasificación hasta que se conozcan los participantes. Los archivos no controlan la aplicación pública ni se conectan a Supabase.

- [Informe comparativo](resultados/estudio.md)
- [Calendario del escenario G](resultados/G-calendario.xlsx)
- [Ejecuciones registradas](resultados/ejecuciones.json)

## Reproducir el estudio

Con Python y las dependencias de `../requirements.txt`:

```bash
python solver.py A --salida A.json
python solver.py B --salida B.json
python solver.py C --salida C.json
python solver.py D --salida D.json
python solver.py E --salida E.json
python solver.py F --salida F.json
python solver.py G --combinacion B D F --rejilla minute --salida G.json
python solver.py H --salida H.json
python cotas.py
python revisar.py G resultados/G-solucion.json verificado
```

Por defecto se usan turnos compactos de 42 minutos en F7/F8 y 44 minutos en F11. `--referencia` utiliza 45/50 minutos. `--descanso-referencia` permite probar turnos compactos con descansos de 45/50 minutos. El estado `UNKNOWN` indica tiempo agotado o búsqueda sin certificado. `OPTIMAL` en una ejecución sin objetivo significa que se encontró un calendario factible. Una ejecución guiada por una plantilla solo cubre las colocaciones de esa plantilla.

Para ensayar la combinación amplia, utilizar `--combinacion C D E F --casillas`. Los modos `--pista` y `--fijar` reutilizan horarios de referencia como sugerencia o asignación fija, respectivamente. `--preferencias` mejora los viajes, la pausa de mediodía, los cruces insulares el día 27, la cercanía a Sant Rafel y los campos A/B. `resumen.py` verifica las soluciones completas y genera los libros Excel.
