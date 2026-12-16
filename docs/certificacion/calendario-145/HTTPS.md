# Certificación HTTPS de las once cuentas para el calendario de 145 partidos

El ensayo usa las cuentas y códigos existentes. Solo contacta el Render privado. Abre once sesiones con un punto de sincronización, coteja el calendario contra el Excel, verifica el ámbito de cada campo, comprueba los permisos administrativos y cierra las sesiones. Las peticiones de comprobación no registran actas, incidencias, plantillas, imágenes ni resultados. No genera artefactos.

## Acceso temporal

En el entorno GitHub `cuentas-preproduccion` crear `TROFEU_PREPROD_145_TEST_INPUT`. Pegar la invitación privada de Render en la primera línea, pulsar Intro y pegar el contenido completo del archivo descifrado `cuentas.json`, incluidos los corchetes. Se admite JSON en una sola línea o con sangría. Se admite el archivo de códigos y el exporte original que contiene correo y contraseña. El verificador deriva el código del segundo formato en memoria.

El entorno admite exclusivamente la rama `trabajo/certificacion-interna`. El flujo enmascara por separado la invitación, los valores del JSON, los códigos derivados, las credenciales extraídas y los tokens de sesión. Antes de contactar con Render comprueba que haya once identidades distintas, dos administradores generales y un operador para cada campo. Después coteja rol, identidad autenticada y campo asignado. Los errores se registran sin los valores introducidos.

### Alternativa desde el iPhone con el archivo cifrado

1. En Atajos crea un atajo con las acciones **Seleccionar archivo**, **Codificar en Base64** y **Copiar al portapapeles**. Conecta cada acción con la salida anterior. Ejecuta el atajo y selecciona `cuentas.json.gpg` en Archivos. Base64 transporta el archivo cifrado como texto.
2. En los secretos del entorno `cuentas-preproduccion`, crea `TROFEU_PREPROD_145_GPG` y pega el resultado del atajo. El repositorio es público. Guarda el archivo cifrado exclusivamente en el secreto.
3. Sustituye el valor de `TROFEU_PREPROD_145_TEST_INPUT` por dos líneas. Primera línea, la invitación privada de Render. Segunda línea, la frase original de cifrado. El runner descifra con GPG en memoria y valida las once identidades. El archivo temporal contiene exclusivamente el GPG cifrado.
4. Al terminar el ensayo, retirar ambos secretos temporales y conservar la copia privada del archivo cifrado. Las credenciales operativas siguen vigentes.

El flujo se inicia con un cambio en `.github/cuentas-preproduccion/verificar-145.txt`. Tras guardar los resultados, eliminar los secretos temporales usados por el ensayo. Las claves vigentes y los códigos originales se conservan.

La prueba cubre la denegación de importación de plantillas y edición de escudos para los perfiles operativos. La comprobación positiva de superadministración utiliza su sesión existente y queda fuera de esta automatización. Comprobar la descarga de la plantilla Excel, el selector de equipos y la gestión de escudos. En el iPhone, revisar ambos campos de hora de Incidencias con el teclado abierto y cerrado.
