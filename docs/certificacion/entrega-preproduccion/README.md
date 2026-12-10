# Entrega de preproducción

El editor de equipaciones guarda primera y segunda imagen por equipo. La aplicación valida los bytes, limita las dimensiones y vuelve a codificar la imagen como WebP. La ficha carga las imágenes al abrirse y muestra una alternativa neutra sin fichero. Las imágenes se sirven por equipo, fuera de la instantánea de resultados. La escritura requiere dirección y queda incluida en el historial. El validador de plantillas detiene la importación si la plantilla ya guardada contiene datos incoherentes, incluso si pertenecen a otro dorsal del mismo equipo.

| Comprobación local | Resultado |
| --- | --- |
| JavaScript | 66 superadas |
| Python | 18 unitarias, 18 de integración y siete del verificador, todas superadas |
| Ráfagas de CI | No se realizaron pruebas de carga en Render |
| Simulacro histórico | 146 partidos, 32 cruces, cero discrepancias |
| PostgreSQL sintético con permisos del trabajador | 143 partidos, dos campos simultáneos, seis perfiles, equipaciones y cero discrepancias |
| Copia y restauración en PostgreSQL desechable | 15 tablas idénticas por filas y huellas SHA-256 |
| Chromium emulado | Se verificó el recorrido móvil del importador con API simulada |

La restauración se hizo sobre una base local separada. Los dumps y las credenciales se conservan fuera de GitHub. Este ensayo no certifica una restauración de Auth alojado o una recuperación en Render.

En caso de que la preproducción nueva falle, usa la opción de reversión al despliegue anterior en el servicio Render de preproducción. Las tablas de equipaciones son aditivas y no requieren modificar el calendario para revertir el binario. Evita reactivar permisos directos que eluden la auditoría. Para probar en local usa [el despliegue privado](../../../planificador/preproduccion/DESPLIEGUE-PRIVADO.md).

La certificación final requiere contrastar el inventario oficial en lectura y verificar los perfiles alojados desde dispositivos reales. El servicio de ensayo conserva el inventario histórico. No se precisa regenerarlo ni sustituirlo.
