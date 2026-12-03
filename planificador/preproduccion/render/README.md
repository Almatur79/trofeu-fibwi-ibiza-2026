# Render Free · preproducción privada

## Valores del servicio web

| Campo | Valor |
| --- | --- |
| Name | `trofeu-ibiza-preproduccion` |
| Branch | `trabajo/certificacion-interna` |
| Root Directory | Vacío, raíz del repositorio |
| Dockerfile Path | `./planificador/preproduccion/render/Dockerfile` |
| Docker Build Context Directory | `.` |
| Docker Command | Vacío |
| Health Check Path | `/healthz` |
| Auto-Deploy | Desactivado |

| Environment Variable | Valor |
| --- | --- |
| `PREPROD_SUPABASE_REF` | Referencia de 20 caracteres del proyecto Supabase nuevo, visible en su URL de panel |
| `PREPROD_POOLER_HOST` | Solo el nombre del host que muestra Supabase en **Connect → Session pooler**, sin protocolo ni puerto |
| `PREPROD_DB_PASSWORD` | Contraseña privada y aleatoria de la cuenta `trofeu_preprod`, de 16 caracteres o más |
| `PREPROD_SUPABASE_KEY` | Clave **Publishable** del proyecto de pruebas, empieza por `sb_publishable_` |
| `PREPROD_INVITATION` | Clave privada de invitación, aleatoria, de 32 a 128 caracteres ASCII imprimibles sin espacios |

En **Secret Files**, crea `supabase-ca.crt` con el certificado raíz que descarga Supabase en **Database → Settings → SSL Configuration**. Render lo monta en `/etc/secrets/supabase-ca.crt`. No definas `PORT` ni `RENDER_EXTERNAL_URL`: Render los proporciona. El puerto PostgreSQL del Session pooler es 5432. [Render Docker](https://render.com/docs/docker) · [Conexión PostgreSQL de Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres)

## Supabase independiente

1. Crea un proyecto nuevo `trofeu-ibiza-preproduccion` en la región Frankfurt si está disponible. Antes de crearlo, revisa que el panel muestre coste adicional cero. Usa una contraseña de proyecto exclusiva de ensayo y guárdala en el gestor de contraseñas. Confirma la referencia nueva en la URL del panel. No abras el SQL Editor del proyecto oficial.
2. En **Authentication**, desactiva el registro público y, si figura la opción, desactiva la Data API en **Integrations**. Este backend accede a PostgreSQL y Auth directamente. Registra como Site URL el dominio HTTPS exacto que asigne Render.
3. En **SQL Editor del proyecto nuevo** ejecuta [la semilla](semilla-plantilla.sql) tras sustituir el valor `abcdefghijklmnopqrst` por la referencia nueva. El script aborta si detecta tablas del torneo. Conserva el esquema Auth administrado. Inserta un inventario de ensayo con nombres de equipo sintéticos, seis categorías y marcadores y horarios públicos vacíos. El borrador usa la estructura del ensayo previo para poder probar el planificador. La semilla y las migraciones se aplican en una única transacción.
4. Activa el inicio de sesión para la cuenta técnica ya creada por la semilla. En el SQL Editor de pruebas ejecuta `alter role trofeu_preprod login password 'CONTRASEÑA_GENERADA';` sustituyendo el marcador solo en la consulta privada. Usa una contraseña aleatoria sin apóstrofos si introduces el literal a mano. Es distinta de la contraseña del proyecto. Introduce el mismo valor en Render como `PREPROD_DB_PASSWORD`. El usuario del pooler será `trofeu_preprod.REF_PRUEBAS` y el servicio lo construye automáticamente.
5. En **Authentication → Users**, crea y confirma de forma administrativa las cuentas de ensayo. Usa una cuenta distinta para cada perfil que vayas a probar. Copia sus UUID. Para vincularlos, ejecuta en el SQL Editor del nuevo proyecto `insert into public.user_roles (user_id,role) values ('UUID','admin');`. Repite con los UUID correspondientes y los roles `superadmin`, `competition`, `field_operator`, `communication` y `advertising`. Para asignar un campo a la cuenta de campo, ejecuta `insert into public.field_assignments (user_id,pitch_id) values ('UUID_DE_CAMPO','rafel1');`.
6. Cuando termine la configuración anterior, despliega. Comprueba en una ventana privada que la URL raíz pide invitación y `/api/publico` devuelve 401. Solo `/healthz` responde sin credenciales y devuelve `OK` sin datos. Tras la invitación, inicia sesión con una cuenta de ensayo. Verifica una cuenta de dirección, una de campo y el rechazo de un campo ajeno antes de compartir el enlace.

El arranque compone las URLs de Auth y PostgreSQL a partir de la referencia nueva. Rechaza la referencia oficial, hosts de otro tipo y bases sin la marca de ensayo coincidente. La imagen elimina el fallback del navegador al endpoint oficial. La invitación emite una cookie de cuatro horas firmada, Secure, HttpOnly y SameSite, y cubre la interfaz, las rutas de Auth y toda la API. Supabase Auth mantiene los permisos individuales. Rotar la invitación invalida las cookies previas. Mantén en Render los secretos del servicio y conserva las credenciales individuales por un canal privado.

La semilla pasó una reconstrucción PostgreSQL local. La puerta de acceso se probó por HTTP local, simulando el origen que recibirá detrás de Render. Falta la comprobación real con la CA, el pooler, el proyecto nuevo y el navegador HTTPS de destino.
