# Certificación operativa de la candidata 53433c6

## Rendimiento HTTPS externo

| Métrica | Referencia 14aea4c | Candidata 53433c6 |
|---|---:|---:|
| Perfil | 50 lecturas/s durante 60,03 s | 50 lecturas/s durante 60,01 s |
| HTTP 200 | 3.000 | 3.000 |
| HTTP 429 y 5xx | 0 | 0 |
| Actas escritas y reenvíos confirmados | 11 y 11 | 11 y 11 |
| Confirmación más lenta | 15.522,8 ms | 14.205,2 ms |
| Reenvío más lento registrado por separado | — | 8.390,8 ms |
| Transferencia computada con reserva por respuesta | 25.891.877 bytes | 26.092.433 bytes |

La comparación usa Render externo, Supabase gestionado y partidos ficticios del mismo inventario de ensayo. El generador salió de la instancia Render por su URL HTTPS externa. Las tandas representan 1.500 espectadores que consultan cada 30 segundos, con llegadas repartidas. La segunda observación del máximo fue 1,32 s menor, un 8,5 %. No constituye un límite de latencia.

La consulta agrupada elimina hasta 42 viajes a PostgreSQL por escritura cuando todos los cruces siguen programados. En el escalón local comparable de 500 sesiones con 7 ms artificiales por consulta, el máximo observado pasó de 7.140,9 a 1.813,8 ms. En el proyecto gestionado, las estadísticas agregadas del ensayo registraron 29 consultas agrupadas con 0,123 ms de ejecución SQL media. La sentencia de adquisición del bloqueo de revisión registró 40 llamadas, con 1,32 s de media y 6,40 s de máximo. Estas estadísticas se agregan en el servidor y no permiten repartir el tiempo HTTPS de una operación concreta entre autenticación, transporte y bloqueo.

Se contrastaron directamente 9 actas cerradas, 11 eventos, 11 autores y 11 identificadores únicos posteriores al inicio del ensayo. El servicio temporal quedó suspendido y sin variables de entorno. El proyecto desechable se pausó. [Ensayo gestionado](https://dashboard.render.com/web/srv-dchpsjc0916s73e5mus0/deploys/dep-dcjqsrqfngtc73epnlf0) · [Referencia alojada](../limites-publico-42cfa/HTTPS-EXTERNO.md)

## Sesiones concurrentes locales

| Sesiones solapadas | Entradas desde cero | HTTP 200 / 304 | p95 inventario | Acta más lenta |
|---:|---:|---:|---:|---:|
| 500 | 20 % | 956 / 244 | 3,60 ms | 1,81 s |
| 1.000 | 20 % | 1.866 / 534 | 17,87 ms | 2,28 s |
| 1.500 | 20 % | 2.735 / 865 | 2,32 ms | 1,79 s |
| 500 | 100 % | 1.356 / 244 | 1,43 ms | 1,79 s |
| 1.000 | 100 % | 2.618 / 582 | 1,95 ms | 1,87 s |
| 1.500 | 100 % | 3.934 / 866 | 1,26 ms | 1,77 s |

Todas las tandas de confirmación terminaron sin 429, 5xx ni errores de transporte. Confirmaron 11 escrituras y 11 reenvíos cada una. En el perfil mixto se observaron picos de 3, 40 y 15 solicitudes simultáneamente en curso. El primer marcador actualizado se observó entre 4,24 y 5,13 s desde el comienzo de la tanda. Se atribuyó un gol al dorsal ficticio correcto y se comprobó que seguía existiendo un solo evento activo después del reenvío. Un ensayo exploratorio anterior, ejecutado con generadores y regresión deportiva superpuestos, registró 105 respuestas 503 en navegación en el escalón de 1.000 sesiones. Las actas de ese escalón se confirmaron. Las tandas de confirmación se ejecutaron sucesivamente.

Los cuerpos de respuesta sumaron aproximadamente 306 MB en la tanda mixta local de 1.500 sesiones y 1,25 GB en la tanda de entradas simultáneas desde cero, antes de cualquier transformación de un proveedor. Estas cifras no representan tráfico facturado ni certifican el margen mensual de Render con una audiencia pública sostenida.

[Perfil mixto](carga-mixta.jsonl) · [Entradas en frío](carga-frio.jsonl) · [Reproducción](REPRODUCIR.md)

## Integridad funcional

- 1.000 torneos y 145.000 partidos procesados. Se contrastaron 11.000 clasificaciones con el oráculo, se cubrieron las tres ramas de Sub-11 y se comprobó la actualización de cruces y el bloqueo de rectificaciones incompatibles con partidos ya iniciados.
- Los ensayos de premios registraron 870 votos ficticios y 18 ganadores. Se restauró una copia aislada y se cotejaron 30 tablas.
- La prueba de caché confirmó la propagación de resultados, la clasificación y dos cruces de semifinales. La prueba operativa confirmó 72 denegaciones de lectura y 72 de escritura de actas ajenas, reautenticación de las 11 sesiones de ensayo, correcciones con auditoría y restauración de 13 tablas.
- Se superaron 141 pruebas JavaScript, 30 pruebas Python y la regresión Chromium de navegación, filtros, escudos, Quiz, idiomas, premios y continuidad. Se conserva la evidencia WebKit de los mismos componentes de interfaz, cuyo código permanece intacto.
- La certificación autenticada de Dirección en la instancia privada sigue pendiente. Tras el despliegue de la candidata, el workflow volvió a cotejar el HTML y los módulos y confirmó el acceso del operador, su aislamiento y el cierre anónimo. El entorno protegido carece de credenciales utilizables de Dirección.

[Regresión deportiva](deporte.jsonl) · [Verificación HTTPS y permisos](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50610119870) · [Restauración de preproducción](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjqj5u1egvs73cinv50)


## Estado de entrega

**APTO CON CONDICIONES para el lanzamiento.** Está activa en preproducción privada la candidata `53433c61a62f0de8919202c66f7b42198661220d`. La referencia de recuperación es `14aea4c`, etiquetada como `trofeu-restauracion-14aea4c`. Antes de abrir quedan la certificación autenticada de Dirección, la validación del margen de tráfico de entradas en frío en el alojamiento y la autorización de apertura.

Tras el despliegue, Supabase devolvió 145 partidos programados, 53 equipos, 9 asignaciones, 12 cuentas, 251 jugadores, 61 técnicos, 0 eventos y 0 votos. La huella del calendario coincide con la referencia, `1e6ab86642500a3d7508788b5862963d`. [Render privado](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dcjqudafngtc73eps1k0)
