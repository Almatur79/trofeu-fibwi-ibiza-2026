# Revisión de la propuesta A

Capturas reales de Chromium de la aplicación con la copia del calendario aprobado en el servidor local de pruebas. Los dos tamaños muestran las mismas pantallas y el mismo inventario. Se conservaron los logotipos del evento y los patrocinadores del sitio. La copia de prueba no incorpora URLs externas de escudos. Las iniciales reproducen el tratamiento previsto cuando una ficha carece de imagen.

| Pantalla | Móvil · 390 × 844 | Escritorio · 1440 × 1000 |
|---|---|---|
| Portada y patrocinadores | [Abrir](capturas/390-portada.jpg) | [Abrir](capturas/1440-portada.jpg) |
| Partidos | [Abrir](capturas/390-partidos.jpg) | [Abrir](capturas/1440-partidos.jpg) |
| Clasificación | [Abrir](capturas/390-clasificacion.jpg) | [Abrir](capturas/1440-clasificacion.jpg) |
| Eliminatorias | [Abrir](capturas/390-eliminatorias.jpg) | [Abrir](capturas/1440-eliminatorias.jpg) |
| Ficha de equipo | [Abrir](capturas/390-equipo.jpg) | [Abrir](capturas/1440-equipo.jpg) |
| Acceso personal | [Abrir](capturas/390-codigo.jpg) | [Abrir](capturas/1440-codigo.jpg) |

| Responsable de campo | [Abrir](capturas/390-operador.jpg) | [Abrir](capturas/1440-operador.jpg) |
| Dirección | [Abrir](capturas/390-direccion.jpg) | [Abrir](capturas/1440-direccion.jpg) |

En móvil, la navegación inferior mantiene Inicio, Partidos, Clasificación, Equipos y Más. Las eliminatorias, los grupos, los campos, los favoritos y las demás secciones están en Más. En escritorio se conserva una barra horizontal. La comprobación de Chromium recorrió móvil, tableta y escritorio y cambió entre los cinco idiomas. Las capturas privadas usan una identidad y un marcador simulados en el servidor local de pruebas. Pasaron 106 pruebas Node y 30 Python. La prueba de rotación del código empleó un proveedor simulado.

Punto de restauración: `trofeu-restauracion-certificada-2026-12-15`. La revisión visual y las pruebas alojadas de los códigos, incluida la revocación del código anterior y de sus sesiones, quedan pendientes. Ninguna clave ni dato personal se incluye en estas evidencias.

## Revisión privada alojada

[Abre la preproducción](https://trofeu-ibiza-preproduccion.onrender.com). Render desplegó `d4bb141ad965d9b92d967094500802bce599c799` en `dep-dcgi1ijl550s73f5or3g`. El [control HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49405456088/job/152481406041) devolvió 200 en salud y 401 sin invitación tanto en portada como en la API de inventario. La lectura de preproducción mantuvo los 140 partidos, 51 equipos, nueve campos y doce cuentas. La huella de partidos coincide con la certificada.

El modo de transición admite código e inicio de sesión habitual. El ensayo de los once códigos [se detuvo antes de autenticar](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/49526982388) porque el entorno carece del secreto de dos líneas descrito en [acceso personal](codigo-personal.md). Se mantiene el procedimiento de restauración y continúa bloqueada la publicación oficial.
