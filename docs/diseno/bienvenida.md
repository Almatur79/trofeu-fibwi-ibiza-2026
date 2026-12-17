# Bienvenida diaria · Trofeu 2026

Se añade un diálogo de bienvenida, posterior a la invitación privada de preproducción, con los activos existentes de identidad del Trofeu y cuatro patrocinadores principales (fibwi, Illes Balears Sostenibles, Govern y Consell). El día, el botón de entrada y el selector de idioma se adaptan a los cinco idiomas existentes. El resto de patrocinadores permanece en la portada habitual.

Al entrar o cerrar con Escape se guarda el día del torneo vigente en Ibiza (zona `Europe/Madrid`, con cambio a las 05:00 de la mañana) en `trofeu-welcome-2026-day`, en almacenamiento local y también de sesión como alternativa. El diálogo no se repite durante ese día y vuelve a aparecer en el primer acceso de un día nuevo. Las marcas antiguas de una sola visita se ignoran. Si el almacenamiento está bloqueado, se puede entrar igualmente. Si el navegador no soporta el diálogo modal, la aplicación conserva el acceso directo. Se respeta la preferencia del usuario de reducir movimiento, el foco por teclado y las áreas seguras de móvil.

No modifica datos, permisos, autenticación, calendario, resultados, equipaciones, cuentas ni costes de hosting. Las pruebas usan el servidor de ensayo local, sin contactar el servicio privado ni utilizar credenciales reales.

## Prueba propuesta
`TROFEU_WELCOME=1 node tests/propuesta-a-browser.cjs capturas-bienvenida`
`TROFEU_CALENDAR_145=1 node tests/propuesta-a-browser.cjs`

Se ensaya la recarga, nueva pestaña en el mismo día y el cruce de medianoche sin repetición y el nuevo día a las 05:00 en Ibiza. Revisión física en Safari iPhone pendiente. Solo aplicar a preproducción después de que pasen las pruebas.
