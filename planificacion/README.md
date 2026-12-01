# Trofeu fibwi Ibiza 2026

**Resultado: no existe un calendario con las condiciones simultáneas descritas en el informe.** Este directorio contiene la foto deportiva, un Excel de diagnóstico y el código reutilizable. Las horas se expresan en hora local de Ibiza.

1. [Informe de validación](validacion.md)
2. [Excel de diagnóstico](Trofeu-Ibiza-2026-diagnostico.xlsx)
3. [Datos deportivos](datos.json)
4. [Planificador CP-SAT](planificar.py)
5. [Certificado reproducible](certificar.py)
6. [Exportador y verificador](exportar.py)

## Reproducción técnica

Desde este directorio, con Python 3.11 o posterior:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python certificar.py
.venv/bin/python planificar.py --segundos 150
.venv/bin/python planificar.py --compacto --flexible --segundos 240
```

El certificado trabaja a minutos exactos y verifica dos condiciones necesarias simplificadas. El planificador completo admite adelantar eliminatorias cuando sus dependencias lo permitan. El modo compacto utiliza franjas de 42 minutos para F7/F8 y 44 minutos para F11. La rejilla flexible añade inicios cada cinco minutos y conserva las rejillas por modalidad. El modo de optimización pondera traslados, partidos del día 27, pausa de mediodía, cercanía a Sant Rafel y campo preferido. El código de salida 2 indica que no se encontró una solución, y la salida distingue `INFEASIBLE` de `UNKNOWN`.

Si un cambio autorizado vuelve viable el problema, genera las cuatro vistas y el Excel con:

```bash
.venv/bin/python exportar.py solucion.json resultados
```

Los scripts solo leen y escriben archivos locales. El modelo incorpora Can Cantó, Carrer des Cubells 12, Eivissa. El JSON conserva también el campo de prueba de la foto de Supabase como dato de origen. El planificador lo ignora. La adscripción Ibiza/Mallorca es una estimación a partir de los clubes identificados y se usa solo para ordenar preferencias.
