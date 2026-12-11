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

## Estado alojado del 11 de diciembre

Render confirmó en estado `live` el commit `a66f112`, despliegue `dep-dcdl64i9lscs73f9llv0`. La revisión local de la imagen Docker también se construyó satisfactoriamente. El destino fue únicamente el servicio gratuito [de preproducción](https://trofeu-ibiza-preproduccion.onrender.com).

En el Supabase de preproducción se aplicaron el esquema de equipaciones y la sincronización de plantillas con actas. Se verificaron la revocación del permiso de inserción directa de técnicos y el acceso de escritura del rol interno a equipaciones. La huella de todas las filas de partidos fue igual antes y después (`35e984efac166a7d4a9c1e21395ac7ae`, 146 filas). La regresión de plantillas se ejecutó en una transacción con reversión y dejó cero jugadores, técnicos y entradas de auditoría de la prueba.

Pasaron además cuatro pruebas Go con detector de carreras. Se conserva el dictamen **NO APTO para producción**. El estado de Render verifica el despliegue y queda pendiente comprobar el acceso autenticado y los dispositivos reales. El proxy de este ejecutor bloquea las peticiones directas al dominio de Render. Quedan fuera de esta entrega la validación del inventario oficial y las pruebas de restauración de Auth alojado.
