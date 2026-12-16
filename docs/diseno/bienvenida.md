# Bienvenida de primera visita · Trofeu 2026

Se añade un diálogo de bienvenida, posterior a la invitación privada de preproducción, con los activos existentes de identidad del Trofeu y cuatro patrocinadores principales (fibwi, Illes Balears Sostenibles, Govern y Consell). El día, el botón de entrada y el selector de idioma se adaptan a los cinco idiomas existentes. El resto de patrocinadores permanece en la portada habitual.

Al entrar o cerrar con Escape se guarda `trofeu-welcome-2026-v1=seen` en el almacenamiento local, y se usa también almacenamiento de sesión como alternativa; el diálogo no se repite al recargar. Si el almacenamiento está bloqueado, se puede entrar igualmente. Si el navegador no soporta el diálogo modal, la aplicación conserva el acceso directo. Se respeta la preferencia del usuario de reducir movimiento, el foco por teclado y las áreas seguras de móvil.

No modifica datos, permisos, autenticación, calendario, resultados, equipaciones, cuentas ni costes de hosting. Las pruebas usan el servidor de ensayo local, sin contactar el servicio privado ni utilizar credenciales reales.

## Prueba propuesta
`TROFEU_WELCOME=1 node tests/propuesta-a-browser.cjs capturas-bienvenida`
`TROFEU_CALENDAR_145=1 node tests/propuesta-a-browser.cjs`

Revisión física en Safari iPhone pendiente. Solo aplicar a preproducción después de que pasen las pruebas.
