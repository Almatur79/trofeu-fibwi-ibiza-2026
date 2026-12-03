# Preproducción privada para dirección y responsables de campo

## Despliegue elegido

La primera sesión con dispositivos reales puede usar el entorno Codex Cloud ya disponible. El backend Python y OR-Tools CP-SAT se ejecutan juntos en esa máquina. PostgreSQL y Supabase Auth (GoTrue) se ejecutan allí en contenedores, con puertos enlazados a loopback. La aplicación y la API se entregan juntas detrás del portal HTTPS autenticado de Codex. GitHub conserva el código, la rama de trabajo y el procedimiento. La pila de ensayo no necesita un proyecto Supabase alojado adicional.

La demostración usa la base `trofeu_preprod_demostracion` y seis cuentas sintéticas nuevas de GoTrue local. Reproduce el inventario de 146 partidos, 51 equipos, seis categorías y seis instalaciones a partir de los archivos de referencia ya versionados. Arranca con marcadores vacíos y el calendario de referencia como borrador sin publicar. Los responsables podrán publicar y registrar actas únicamente en esta copia. No se transfieren usuarios, sesiones, actas ni credenciales oficiales.

El conector de Supabase solo mostró el proyecto oficial. La opción de un proyecto alojado separado queda disponible si la organización dispone de un proyecto o cupo gratuito autorizado. Las credenciales y los permisos para ese proyecto se gestionarían por separado. GitHub Pages puede servir archivos estáticos. GitHub Actions permite automatizar comprobaciones, y las Edge Functions de Supabase tienen un entorno Deno. El servidor Python persistente y el solver nativo siguen ejecutándose en el equipo existente. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) · [Supabase Edge Functions](https://supabase.com/docs/guides/functions)

## Instalación y acceso

1. Usa la rama `trabajo/certificacion-interna` y el entorno Python 3.12 con las dependencias fijadas en `planificacion/requirements.txt` y `planificador/preproduccion/requisitos.txt`. Reutiliza el Compose local de PostgreSQL y GoTrue con sus credenciales en un archivo privado. Si los contenedores ya están disponibles, consérvalos. Si se usa otra máquina, ejecuta el Compose con un volumen nuevo destinado al ensayo.
2. Genera el SQL de ensayo y crea la base y las seis cuentas. Coloca los archivos fuera del repositorio y restringe los permisos del directorio. El preparador comprueba el inventario y los eventos vacíos. Exige una base nueva para evitar sobrescribir un ensayo existente.

   ```bash
   python planificador/produccion/generar.py ensayo > /ruta/privada/demo-estructura.sql
   python planificador/preproduccion/preparar_demostracion.py /ruta/privada/compose.env /ruta/privada/demo-estructura.sql /ruta/privada/demo-cuentas.json
   python planificador/preproduccion/servir_demostracion.py /ruta/privada/demo-cuentas.json
   ```

3. La configuración actual de Codex Cloud solo tiene SSH. El propietario debe habilitar el puerto **3000** en **Edit Environment → HTTP Previews → Apply to this chat**. Cuando el portal anuncie su URL, vuelve a arrancar el mismo comando de servicio añadiendo `--origin` con ese origen HTTPS exacto. Se enlazará a todas las interfaces del entorno Cloud, con comprobación del origen en la aplicación. Verifica desde el portal la pantalla inicial y una sesión de responsable antes de distribuir el acceso. El preview es para el titular del entorno autenticado en Codex.
4. Si hay que dar acceso a varias personas con cuentas independientes, usa un equipo Linux existente, con los mismos contenedores y la pasarela ya preparada. Coloca operaciones en la red privada o VPN existente, con HTTPS y nombres autorizados. Conserva la entrada pública de ensayo, separada de operaciones, y verifica que el exterior no alcanza el puerto interno. Este modo requiere identificar el equipo y contar con acceso al DNS, certificados y red previstos. Captura estas condiciones antes de las pruebas sostenidas de 500 y del pico extraordinario de 1.000. [Configuración de entrada HTTPS](../produccion/https/README.md)
5. Facilita las credenciales de ensayo a través de un canal privado. Usa una cuenta por perfil. Prueba dirección y un responsable de campo en ordenador, tablet y móvil. Comprueba los rechazos con competición y con un responsable en terreno ajeno. Prueba comunicación y publicidad en la copia. Para cerrar la sesión de ensayo, retira el acceso al portal o detén el backend de la demostración. Conserva los registros y la copia de prueba antes de reiniciar datos.

## Costes y alcance

- Codex Cloud más los contenedores locales supone **0 € de contratación adicional prevista** y consumo de la cuota Cloud disponible. El entorno puede suspenderse. El preview del titular sirve para el ensayo personal desde dispositivos reales.
- Un Linux de la organización con HTTPS y red ya disponibles supone **0 € de contratación adicional prevista**, sujeto a que disponga de recursos de ejecución y acceso autorizado. Los certificados pueden reutilizar la infraestructura actual o un emisor gratuito si el dominio y su validación están disponibles.
- La previsualización autentica al titular delante de la aplicación. No acredita la separación de redes, el rendimiento o la disponibilidad de la configuración definitiva. Las pruebas sostenidas y de recuperación se programan después de validar ese acceso.

## Evidencia local y bloqueo actual

Se inició la demostración en loopback:3000 y se verificaron por HTTP el acceso de los seis roles, el permiso de publicar en dirección y superadmin, el rechazo a comunicación y publicidad del panel deportivo y la asignación del responsable a un único campo. Los 146 marcadores estaban vacíos y el borrador seguía sin publicar. Las ráfagas ya aceptadas se conservaron. La URL externa sigue pendiente de la habilitación del portal. El dictamen de producción sigue bloqueado.
