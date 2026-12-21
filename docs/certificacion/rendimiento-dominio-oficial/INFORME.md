# Certificación de rendimiento · dominio oficial · 21/12/2026

**Dictamen: NO APTO para autorizar la apertura pública con el objetivo de hasta 1.500 espectadores simultáneos.** La candidata privada evaluada es `1530a08`. [Render](https://dashboard.render.com/web/srv-dc8rr7a9lscs73cvmr7g/deploys/dep-dckme7favr4c73f56a90)

## Evidencias y límites

- **Validación física comunicada por Dirección:** acceso general, perfil administrador y responsable de Can Cantó F11 desde iPhone real. Se registra como comprobación del titular. Las pruebas automatizadas y el ensayo de carga son evidencias separadas.
- **Dominio oficial:** los contextos Chromium y WebKit verificaron el formulario, el rechazo comprensible de una invitación incorrecta, la cookie segura, el calendario y el cierre de un contexto anónimo. La sonda complementaria utiliza únicamente lecturas espaciadas de inventario tras un acceso autorizado. [Validación previa](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50862673962) · [Sonda HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50865525599)
- **Render sin carga inducida:** en la hora consultada, máximo muestreado de 0,0213 CPU sobre 1 y 87,93 MB de memoria sobre 2 GiB. Supabase mostró 4 conexiones cliente ajenas a la consulta, ninguna activa en ese instante, y 60 como máximo configurado de PostgreSQL. Son valores de referencia de reposo y no acreditan el margen a plena carga.
- **Integridad de solo lectura:** 145 partidos programados, huella `1e6ab86642500a3d7508788b5862963d`, 53 equipos, 423 jugadores, 99 técnicos, 12 cuentas, 9 asignaciones, cero eventos y cero votos. Las plantillas se contabilizaron respetando sus incorporaciones posteriores.
- **Ensayo alojado histórico:** Render y Supabase gestionado aislado atendieron 3.000 consultas en 60 segundos, con 11 escrituras y 11 reenvíos sin duplicación ni 429 o 5xx. La escritura más lenta tardó 14,21 segundos. Esta referencia corresponde a una versión anterior, una URL de ensayo y 50 consultas/s. El pico objetivo a 1.500 espectadores con cadencia media de 25 segundos equivale a 60 consultas/s antes de descargas iniciales. [Evidencia histórica](../final-14a/RESULTADOS.md)

## Bloqueos de apertura

El dominio oficial comparte el servicio con la base del torneo. El servidor temporal de Render está suspendido y su proyecto independiente de Supabase inactivo. Las escrituras de carga se realizaron exclusivamente en PostgreSQL desechable local. No se conectó el dominio oficial a un entorno desechable ni se abrió el acceso anónimo para probar. No se certifican los tres escalones a través del dominio oficial ni 30 minutos sostenidos en el alojamiento. Lecturas con invitación usarían un carril distinto del público y no resolverían esa falta de cobertura.

El servicio oficial usa una instancia 1c-2g y el conector no proporciona la factura devengada. El presupuesto total de 60 € no se puede certificar con telemetría de tráfico. Treinta minutos de 1.500 espectadores a una consulta cada 25 segundos representan unas 108.000 consultas y, con el modelo anterior al 80 % de respuestas 304, aproximadamente 0,20 GB solo de actualización. Las 1.500 entradas nuevas adicionales pueden sumar unos 1,51 GB de portadas y archivos. No es un coste facturable ni un margen comprobado. [Modelo de consumo](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/trabajo/cierre-tarea-4/docs/certificacion/cierre-tarea-4/CIERRE.md)

## Resultado de la candidata exacta

El binario y el código de `1530a08` se ejecutaron con un PostgreSQL y credenciales sintéticos en un contenedor sin red externa. El perfil simuló un 20 % de entradas iniciales, navegación con descarga de portada y Quiz, consultas de inventario y revalidación a los 20–30 segundos. Partidos, clasificación y equipos consumen el mismo inventario en la aplicación. Se inyectaron 7 ms por consulta SQL para el ensayo. [Datos medidos](ensayo-aislado.jsonl) · [Reproducción](../final-14a/REPRODUCIR.md)

| Sesiones solapadas | Peticiones en vuelo observadas | p95 inventario | p95 navegación | Acta o reenvío más lento | 429 / 5xx |
|---:|---:|---:|---:|---:|---:|
| 500 | 3 | 2,37 ms | 7,58 ms | 1,74 s | 0 / 0 |
| 1.000 | 6 | 2,59 ms | 12,07 ms | 1,96 s | 0 / 0 |
| 1.500 | 16 | 2,83 ms | 39,54 ms | 1,81 s | 0 / 0 |

Cada escalón duró aproximadamente 40 s y confirmó 11 escrituras y 11 reenvíos sin duplicar la operación. El escalón máximo entregó 2.134 inventarios HTTP 200 y 866 revalidaciones HTTP 304. El primer marcador actualizado se observó a los 4,235 s desde el inicio de la tanda. Pasaron 72 denegaciones de escrituras ajenas, 72 denegaciones de lecturas ajenas, 18 accesos administrativos y 11 reautenticaciones con reenvío. Se verificaron suspensión y reanudación, rectificación reservada a Dirección y restauración de 13 tablas. Para recuperación por limitación se conserva el [ensayo de apertura aislado anterior](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/blob/trabajo/cierre-tarea-4/docs/certificacion/cierre-tarea-4/ensayo-aislado.jsonl), con 14 HTTP 200 y 58 HTTP 429 y posterior recuperación a 200.

El contenedor conjunto, incluidos PostgreSQL y el generador, alcanzó 80,72 % de un núcleo y 1,573 GiB en las muestras. El muestreo espaciado de conexiones locales no captura sus picos. Las cuatro conexiones observadas en Supabase corresponden a reposo. No hay medición gestionada de CPU, memoria o conexiones durante el pico solicitado.

En la sonda oficial, Chromium devolvió 343, 174 y 172 ms, y WebKit 161, 152 y 144 ms. Las seis lecturas dieron 200. No aparecieron 429 ni 5xx en esas lecturas y los contextos anónimos recibieron 401. El resultado representa tráfico ligero. [Ejecución oficial](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50865525599)
