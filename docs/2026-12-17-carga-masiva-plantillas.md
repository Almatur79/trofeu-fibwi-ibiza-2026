# Carga masiva privada de plantillas — 17/12/2026

## Alcance
La interfaz existente de superadministración conserva el importador Excel individual y añade «Importar varias plantillas (JSON)». No se cambian RLS, RPC, cuentas, autenticación, calendario, datos deportivos, servidor ni rutas públicas. El nuevo código vive en el módulo de importación ya autorizado por la pasarela privada. No hay nuevas dependencias ni servicios externos.

## Archivo de lote
JSON UTF-8, hasta 2 MiB. Esquema estricto:
- objeto raíz: `format: "trofeu-rosters-v1"` y `teams` (array);
- cada equipo: `p_team`, `p_category`, `p_players`, `p_coaches`;
- cada jugador: `team_id`, `category_id`, `full_name`, `shirt_number` (entero 1–99);
- cada técnico: `team_id`, `category_id`, `full_name`, `role: "Técnico"`.

Se rechazan campos no reconocidos, nombres peligrosos, duplicados, equipos inexistentes, categorías incoherentes, dorsales inválidos y conflictos con registros alojados. El archivo real de la organización debe mantenerse **fuera del repositorio y de los logs**. No incluir DNI, fechas de nacimiento, teléfono, correo, datos sanitarios, credenciales u otros datos ajenos a la operación. El nombre se normaliza al formato indicado por la organización, respetando nombres y apellidos compuestos.

## Procedimiento
1. Abrir la preproducción privada con la clave de invitación, entrar al torneo y acceder como superadministrador desde Más → Acceso organización.
2. En «Importar plantillas», desplegar «Importar varias plantillas (JSON)».
3. Elegir el archivo. Se cotejan todos los equipos con las plantillas existentes, sin escribir datos.
4. Si todo es válido, se muestra el resumen por equipo. Marcar confirmación explícita de importación sin publicación y pulsar «Guardar lote».
5. El cliente llama secuencialmente a la función existente `import_roster`. Cada equipo es transaccional y auditado. No se garantiza atomicidad entre equipos; si uno falla, el proceso se detiene, se informa de los confirmados y se requiere seleccionar y validar otra vez el archivo. Los equipos completamente cargados no se vuelven a escribir. La RPC es responsable de `published=false`.

## Evidencia local
108 pruebas Node (87 regresiones anteriores + 20 pruebas de lote + 1 de montaje simulado del panel) con datos ficticios. Incluye confirmación obligatoria, lote de 16 equipos, rechazo de datos extra, duplicados, fallo intermedio, pérdida de sesión, reimportación y ausencia de campo published. La prueba Chromium móvil se amplió para el flujo JSON, pero Chromium no está instalado funcionalmente en el entorno local: el lanzador no encontró el binario. No afirmar prueba física iPhone/Safari ni importación HTTPS real. Verificar el flujo alojado mediante sesión real y sólo importar los registros reales a petición de la organización.
