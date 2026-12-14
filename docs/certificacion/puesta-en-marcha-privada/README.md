# Puesta en marcha privada

## Comprobaciones ejecutadas

- El servicio privado de Render mantiene activo el despliegue `dep-dcg47pk0916s739mtutg`, SHA `456cac46eb0cd4dac0e4395f6ed28b1c8ef9a115`.
- En Supabase `xlazediodcplxnkusakb` se verificaron 146 partidos, cero eventos, jugadores, técnicos y objetos de Storage, y una cuenta de Auth. La corrección SQL de argumentos nulos está presente. La de penaltis y las dos pistas Kiko todavía faltan. El campo F11 anterior de Kiko cuenta con cero partidos y cero asignaciones. No hay cuentas con rol `admin` o `field_operator` ni asignaciones de campo.
- Desde Codex Cloud se obtuvo una **copia parcial real** de cinco tablas de inventario. Se capturaron las huellas antes y después de la lectura y se restauraron las filas en PostgreSQL desechable. La restauración coincide fila a fila. Las huellas se cotejaron en el orden de origen para evitar diferencias de intercalación entre servidores.

| Tabla | Filas restauradas | Huella contrastada |
|---|---:|---|
| categories | 6 | `517ef344808885bdbc2e41d5ac4c0b93` |
| venues | 6 | `68d3e62943bd984b7d3e0fc3d6fb51c4` |
| pitches | 14 | `2b7bea11b4e65b5b3034d0d7a2179391` |
| teams | 51 | `d1ba732a632ce63d4992bdef1c3057eb` |
| matches | 146 | `35e984efac166a7d4a9c1e21395ac7ae` |

La copia de catálogo se conserva en un directorio privado de Codex Cloud con permisos 0600 para el archivo. SHA-256 `5b1b5311daef2ed101220398a79b443677a0710d6e7503ae6405a2e58f53618b`. Para desbloquear las escrituras se requiere un respaldo integral restaurado, incluyendo Auth, estado privado, funciones y permisos. El conector permite consultas de lectura y la cuenta de ejecución de Render carece de SELECT sobre `auth.users`. Hace falta una conexión de respaldo autorizada al proyecto de pruebas, inyectada en Codex Cloud mediante un canal de secretos y verificada con TLS. [Restauración de un proyecto Supabase](https://supabase.com/docs/guides/self-hosting/restore-from-platform)

## Cuentas e invitación

[Dotación preparada](dotacion.json) enumera nueve operadores por campo y dos cuentas independientes de administración general. Los UUID se incorporarán desde Auth en la ventana autorizada, con correos y credenciales ficticios. El control de dotación existente coteja IDs, roles y asignaciones sin escribir en la base. [Control de dotación](../cierre-definitivo/comprobar-cuentas.psql)

Render confirma que existe la variable `PREPROD_INVITATION`. Para copiar la clave, abre **Render Dashboard → trofeu-ibiza-preproduccion → Environment → PREPROD_INVITATION** con una cuenta autorizada. Usa la opción de mostrar o copiar el valor si tu rol la permite. Guárdala en el gestor de contraseñas y compártela solo por el canal privado de la organización. Si el panel carece de opción para ver el valor, la persona administradora del servicio puede sustituirlo por una clave aleatoria de 32 a 128 caracteres ASCII imprimibles sin espacios y desplegar de nuevo el mismo commit. La rotación invalida las cookies de invitación anteriores y no altera las cuentas individuales de Supabase. [Configuración en Render](https://render.com/docs/configure-environment-variables)

Mientras se verifica el respaldo integral, conserva el despliegue existente. El [paquete de integración](../calendario-oficial/PREPRODUCCION.md) contiene la secuencia SQL y la reversión de Kiko, y documenta las equivalencias de catálogo que deben confirmarse antes de cargar los 140 partidos aprobados. No se hicieron escrituras en Supabase ni cambios de configuración en Render durante esta intervención.
