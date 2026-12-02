# Franja autorizada del 27 de diciembre

- [Informe de validación](resultados/informe.md)
- [Comparativa y citaciones del 27](resultados/Comparativa.xlsx)
- [Calendario con menos traslados](resultados/1-menos-traslados.xlsx)
- [Calendario con mayor concentración](resultados/2-mas-concentrado.xlsx)
- [Calendario con menos espera](resultados/3-menos-espera.xlsx)

Se utiliza la misma foto deportiva del estudio original. Los archivos son propuestas para revisión. El uso del campo de Sant Rafel para la ceremonia requiere confirmación municipal.

Para repetir una prueba, con las dependencias de ../requirements.txt:

```bash
python optimizar.py corrida.json --base ../ampliacion/resultados/C-2030-solucion.json --acto 1200 --estudio conjunto --movilidad 3 --cierre28 1140 --cierre29 1080 --solo-viabilidad --sin-pista --segundos 90
```

Para revalidar el paquete desde este directorio, ejecutar python validar_paquete.py resultados. Los informes distinguen una búsqueda inconclusa de una configuración probada inviable.
