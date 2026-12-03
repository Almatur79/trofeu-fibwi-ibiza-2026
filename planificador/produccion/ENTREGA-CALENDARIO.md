# Recepción del calendario de dirección

Conserva el Excel original firmado y trabaja sobre una copia. En la hoja «Calendario general» deben figurar las columnas «Fecha», «Inicio», «Instalación», «Campo» e «ID». Usa fecha Excel o día numérico 27, 28 o 29, hora local de Ibiza, el nombre oficial de la instalación y F11, 1 o 2 para campo. Conserva los 146 ID. El importador toma únicamente esos campos. Reconstruye automáticamente equipos, cruces, categorías, duraciones y reservas desde los datos deportivos.

```bash
python planificador/produccion/importar_calendario.py DIRECTOR.xlsx ENTREGA-NUEVA
```

El proceso verifica el inventario, las reglas de la aplicación, el oráculo independiente y el calendario de clausura. Emite una huella SHA-256 del Excel, el JSON canónico y el ZIP de emergencia con esa referencia. Un horario inválido devuelve error. Usa siempre un destino nuevo, de modo que sea posible recuperar los paquetes anteriores. La fecha y hora del premio siguen la configuración deportiva vigente.

En la copia aislada, ensaya la sustitución del borrador con `--stage-local CREDENCIALES.json --revision NUMERO --actor UUID --approved-sha256 HUELLA`. La revisión debe ser la observada antes de la operación. Se conservan bloqueos, cierres, actas, clasificaciones, calendario publicado y versiones. Si ya hay actividad, el procedimiento protege los partidos afectados. Se registra la revisión anterior para que dirección pueda deshacer el cambio. Ante fallo de revisión o validación, vuelve a comparar el estado antes de reintentar. El paquete local sigue disponible.

La opción `--stage-authorized` usa las mismas guardas y exige una referencia de autorización y un DSN Supabase con TLS verificado. Solo se usará después de autorización expresa para modificar el borrador alojado. Antes de usarla verifica la restauración de la copia, valida la huella con dirección y congela ediciones simultáneas. Después coteja la nueva revisión y el manifiesto. La publicación es una segunda decisión explícita de dirección desde el planificador. Si falla la importación, la transacción conserva la revisión anterior. Si hay que deshacer una entrega ya publicada, restaura la versión anterior como borrador y sométela a las guardas de publicación y de actividad deportiva.

[Configuración HTTPS](https/README.md)
