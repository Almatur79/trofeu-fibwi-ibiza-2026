# Regresión de actas y sesiones de espectadores

La comparación se realiza en PostgreSQL desechable y contra la pasarela en loopback. El perfil mixto admite un 20 % de entradas desde cero, y el resto representa sesiones que ya han abierto la aplicación. Cada visitante consulta el inventario y lo vuelve a consultar entre 20 y 30 segundos después. Se conserva el ETag por sesión y una quinta parte abre un recurso diferido del Quiz. Los cambios de sección del calendario y las clasificaciones son locales en la SPA. La regresión de navegador comprueba sus controles y la recuperación ante 429 y 503 por separado.

Se aplican 7 ms por consulta en el adaptador de prueba para hacer visible el coste de los viajes a PostgreSQL bajo el bloqueo de la escritura. Esta demora es artificial. Las mediciones por HTTPS hacia Supabase gestionado utilizan sus latencias habituales.

```bash
TROFEU_CERT_OPERATIVA=1 TROFEU_CERT_CARGA_SOSTENIDA=1 TROFEU_CERT_APERTURA_CARGA=1 TROFEU_CERT_SESIONES=1 TROFEU_CERT_RTT_SQL_MS=7 TROFEU_CERT_PASARELA=/ruta/pasarela bash docs/certificacion/calendario-145/ensayar.sh
```

Para el estrés en que todas las sesiones arrancan desde cero, añadir `TROFEU_CERT_FRIO_PCT=100`. Los posibles 503 de navegación se registran como degradación en esa modalidad. Las actas, los reenvíos y la integridad del marcador siguen siendo requisitos de aprobación. Ejecutar ambas modalidades sucesivamente para evitar interferencias entre generadores y pruebas de base de datos.

```bash
TROFEU_CERT_MASIVA=1000 bash docs/certificacion/calendario-145/ensayar.sh
TROFEU_CERT_PREMIOS=1 TROFEU_CERT_COPIA_PREMIOS=1 bash docs/certificacion/calendario-145/ensayar.sh
TROFEU_CERT_CACHE=1 TROFEU_CERT_PASARELA=/ruta/pasarela bash docs/certificacion/calendario-145/ensayar.sh
```

El manejador conserva la transacción y el bloqueo de la revisión. Los cruces pendientes se comparan en una única sentencia SQL. Los partidos ya iniciados se excluyen y solo se actualizan filas cuyos participantes cambian. Se conserva el control de permisos y los identificadores de las solicitudes para que el reenvío siga siendo idempotente.
