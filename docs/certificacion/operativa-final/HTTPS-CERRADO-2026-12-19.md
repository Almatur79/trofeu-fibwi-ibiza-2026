# Certificación HTTPS de la candidata cerrada

Servicio autorizado de ensayo: [preproducción privada](https://trofeu-ibiza-preproduccion.onrender.com). SHA solicitado `4dec439a46a37b397aa29b5b4665ddbf8cb64710`. Despliegue `dep-dcjfkbl9el5s739fk710`. Se guardaron explícitamente `TROFEU_PUBLIC_VIEW=off` y `TROFEU_PUBLIC_SQUADS=off` sin sustituir el resto de variables. Render sigue con despliegue automático desactivado. La rama vinculada avanzó al mismo SHA mediante fast-forward.

## Escrituras y recuperación

El inventario alojado sigue en 145 partidos, 53 equipos, 251 jugadores y 61 técnicos. Solo se consultan recuentos y huellas agregadas. No se realizan escrituras de ensayo en la base operativa.

El conector de Supabase solo muestra el destino oficial inactivo y el proyecto operativo de preproducción. La lista de ramas de este último está vacía. La carga combinada requiere un proyecto o rama aislada con cuota gratuita confirmada y datos sintéticos. No se presupone que una rama gestionada sea gratuita. Las evidencias existentes prueban lecturas HTTPS externas sobre Supabase real, escrituras bajo saturación sobre PostgreSQL desechable y conservación y reintento de la última copia ante 429 en navegadores. No prueban las tres condiciones juntas.

## Prueba física mínima

- **Safari en iPhone.** Abrir [acceso privado](https://trofeu-ibiza-preproduccion.onrender.com/acceso), entrar con la invitación habitual, abrir Mi Trofeu y girar la pantalla. Como Dirección, abrir Premios y la vista de impresión sin guardar cambios.
- **Chrome en Android.** Entrar por el mismo enlace, abrir Quiz y cambiar el idioma. Acceder con el código personal de un responsable y cotejar su campo. No registrar actas ni votos de ensayo.

## Publicación y reversión

1. Dirección confirma el resultado de las comprobaciones y decide sobre la certificación de carga pendiente. Cotejar el inventario, custodia del respaldo y disponibilidad desde una segunda red. No abrir sin autorización expresa.
2. En la ventana autorizada, fijar `TROFEU_PUBLIC_VIEW=on` y conservar `TROFEU_PUBLIC_SQUADS=off`. Confirmar que el SHA que Render desplegará es el aprobado. Tras activarse, probar portada, calendario y denegaciones públicas de actas, premios, plantillas y autenticación. Verificar el acceso legítimo por `/acceso` y el aislamiento de campo.
3. Ante degradación o exposición, cerrar ambos interruptores y recuperar desde el historial de Render el despliegue privado `dep-dcj3htgu01pc73b48u10`, SHA `5cca92c5bfc728c8b89821c14668be0804e53088`. Comprobar la negativa anónima y el acceso de organización. La reversión de código no requiere restaurar ni alterar la base. Si existen actas no confirmadas, conciliar los folios con sus identificadores originales.

[Dictamen y regresiones anteriores](DICTAMEN-LANZAMIENTO-2026.md) · [Contingencia](CONTINGENCIA.md)

## Resultado

Render marcó el despliegue del SHA solicitado como activo a las 21:43:07 UTC. La sonda externa posterior pasó y verificó la entrada anónima cerrada, el calendario y las páginas de demostración, así como la denegación de premios y autenticación de organización desde demostración. Las huellas de calendario, jugadores y técnicos coincidieron antes y después. [Sonda HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50470781583/job/155956224524)

**Apto para revisión física privada.** La publicación oficial permanece bloqueada. El ensayo combinado con escrituras sobre Supabase gestionado sigue pendiente por falta de un destino aislado autorizado. No se abrió la web ni se creó infraestructura adicional.
