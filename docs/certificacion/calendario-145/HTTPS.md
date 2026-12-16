# Certificación HTTPS de las once cuentas para el calendario de 145 partidos

El ensayo usa las cuentas y códigos existentes. Solo contacta el Render privado. Abre once sesiones con un punto de sincronización, coteja el calendario contra el Excel, verifica el ámbito de cada campo, comprueba los permisos administrativos y cierra las sesiones. Las peticiones de comprobación no registran actas, incidencias, plantillas, imágenes ni resultados. No genera artefactos.

## Acceso temporal

En el entorno GitHub `cuentas-preproduccion` crear `TROFEU_PREPROD_145_TEST_INPUT` con doce líneas. La primera es la invitación privada de Render. Las once siguientes son los códigos personales existentes, uno por línea y en cualquier orden. Sin nombres, espacios adicionales ni etiquetas. El entorno admite exclusivamente la rama `trabajo/certificacion-interna`. Cada valor se enmascara por separado y las respuestas de autenticación no se imprimen.

El flujo se inicia con un cambio en `.github/cuentas-preproduccion/verificar-145.txt`. Tras guardar los resultados, eliminar exclusivamente `TROFEU_PREPROD_145_TEST_INPUT`. Las claves vigentes y los códigos originales se conservan.

La prueba cubre la denegación de importación de plantillas y edición de escudos para los perfiles operativos. La comprobación positiva de superadministración utiliza su sesión existente y queda fuera de esta automatización. Comprobar la descarga de la plantilla Excel, el selector de equipos y la gestión de escudos. En el iPhone, revisar ambos campos de hora de Incidencias con el teclado abierto y cerrado.
