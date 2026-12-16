# Certificación HTTPS de las once cuentas para el calendario de 145 partidos

El ensayo usa las cuentas y códigos existentes. Solo contacta el Render privado. Abre once sesiones con un punto de sincronización, coteja el calendario contra el Excel, verifica el ámbito de cada campo, comprueba los permisos administrativos y cierra las sesiones. Las peticiones de comprobación no registran actas, incidencias, plantillas, imágenes ni resultados. No genera artefactos.

## Acceso temporal

En el entorno GitHub `cuentas-preproduccion` crear `TROFEU_PREPROD_145_TEST_INPUT`. Pegar la invitación privada de Render en la primera línea, pulsar Intro y pegar el contenido completo del archivo descifrado `cuentas.json`, incluidos los corchetes. Se admite JSON en una sola línea o con sangría. Se admite el archivo de códigos y el exporte original que contiene correo y contraseña. El verificador deriva el código del segundo formato en memoria.

El entorno admite exclusivamente la rama `trabajo/certificacion-interna`. El flujo enmascara por separado la invitación, los valores del JSON, los códigos derivados, las credenciales extraídas y los tokens de sesión. Antes de contactar con Render comprueba que haya once identidades distintas, dos administradores generales y un operador para cada campo. Después coteja rol, identidad autenticada y campo asignado. Los errores se registran sin los valores introducidos.

El flujo se inicia con un cambio en `.github/cuentas-preproduccion/verificar-145.txt`. Tras guardar los resultados, eliminar exclusivamente `TROFEU_PREPROD_145_TEST_INPUT`. Las claves vigentes y los códigos originales se conservan.

La prueba cubre la denegación de importación de plantillas y edición de escudos para los perfiles operativos. La comprobación positiva de superadministración utiliza su sesión existente y queda fuera de esta automatización. Comprobar la descarga de la plantilla Excel, el selector de equipos y la gestión de escudos. En el iPhone, revisar ambos campos de hora de Incidencias con el teclado abierto y cerrado.
