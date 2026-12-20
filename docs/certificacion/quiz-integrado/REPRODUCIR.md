# Certificación del Quiz integrado

Los escenarios sustituyen los resultados únicamente en bases locales desechables. La semilla de cada torneo es 20261227 más su índice. Las tres ramas Sub-11 se recorren de forma alterna. Cada torneo usa una permutación de orden deportivo por grupo y alterna el orden inverso de entrada con un orden barajado.

```bash
node --test planner-core.test.cjs tests/*.test.* lib/quiz/*.test.mjs
python planificador/pruebas.py
python planificador/fiabilidad/pruebas.py
python tests/recorridos_publicos_browser.py
python tests/quiz-integracion-browser.py
python tests/continuidad_browser.py
python tests/premios_browser.py
python tests/editorial_ibiza_browser.py
TROFEU_CERT_MASIVA=1000 bash docs/certificacion/calendario-145/ensayar.sh
TROFEU_CERT_PREMIOS=1 TROFEU_CERT_COPIA_PREMIOS=1 bash docs/certificacion/calendario-145/ensayar.sh
```

Para los ensayos de carga, compilar `planificador/fiabilidad/gateway/main.go` y proporcionar la ubicación del binario local. El clúster usa PostgreSQL 15 en loopback. Puede ejecutarse dentro de un contenedor sin red. Los escenarios de carga emplean identidades simuladas y cada escalón del ensayo escalonado representa una solicitud por sesión en una ventana de diez segundos.

```bash
TROFEU_CERT_OPERATIVA=1 TROFEU_CERT_CARGA_SOSTENIDA=1 TROFEU_CERT_APERTURA_CARGA=1 TROFEU_CERT_ESCALONES=1 TROFEU_CERT_VENTANA_LLEGADA=10 TROFEU_CERT_PASARELA=/ruta/pasarela bash docs/certificacion/calendario-145/ensayar.sh
TROFEU_CERT_OPERATIVA=1 TROFEU_CERT_CARGA_SOSTENIDA=1 TROFEU_CERT_APERTURA_CARGA=1 TROFEU_CERT_VENTANA_LLEGADA=10 TROFEU_CERT_PASARELA=/ruta/pasarela bash docs/certificacion/calendario-145/ensayar.sh
TROFEU_CERT_CACHE=1 TROFEU_CERT_CIERRE_PUBLICO=1 TROFEU_CERT_PASARELA=/ruta/pasarela bash docs/certificacion/calendario-145/ensayar.sh
```

El ensayo masivo mide motor, persistencia, calendario, clasificación y cruces. La clasificación de referencia se calcula por separado. Los escenarios de empate absoluto, criterios sucesivos y rectificación se comprueban en las suites deportivas específicas. Cada rama de Sub-11 tiene además un ensayo de 145 partidos con prueba de rectificación y bloqueo de dependencias, 290 votos de ensayo y seis confirmaciones. El último restaura la copia con `pg_dump` y contrasta huellas de 30 tablas.

La continuidad sin red se comprobó en una pestaña abierta con una copia ya cargada. Una apertura nueva en frío requiere conectividad. El acceso de espectador sin invitación se ensaya de forma aislada y el acceso oficial requiere autorización de Dirección.
