# Trofeu Quiz Challenge — banco y motor local
Preparación del 17 de diciembre de 2026. No implica publicación o despliegue.

- 160 preguntas originales: 50 Mundial, 30 fútbol, 30 Ibiza, 30 clubes participantes y 20 Trofeu.
- Español, catalán, inglés, portugués y uzbeko; cuatro opciones y un índice correcto (base cero). Revisar las traducciones con la organización, especialmente el uzbeko.
- Fuentes registradas en cada pregunta. Las preguntas del torneo y de clubes corresponden al inventario vigente utilizado para generar el banco; si se modifica el calendario o los equipos, revisar esas preguntas antes de publicar.
- El motor elige una pregunta por tema cada día según la fecha de Europe/Madrid. Orden determinista, idéntico en los cinco idiomas y sin reutilización del 17 al 30 de diciembre de 2026 inclusive. No requiere peticiones adicionales, cuentas, IA en ejecución ni datos de menores.
- El módulo entrega texto y opciones sin incluir la respuesta en la visualización inicial y calcula el resultado localmente. El banco completo se enviaría al navegador, por lo que este diseño no garantiza integridad para sorteos, premios ni clasificaciones competitivas.
- El contenido y el módulo todavía no están conectados a la interfaz, el servicio HTTPS ni los resultados reales. Para integrar: revisar la rama y el despliegue, cargar el banco solo al entrar en el juego, implementar la pantalla en Mi Trofeu, persistir únicamente el resultado local si se desea, y probar navegación, cinco idiomas, cambio de fecha, teclado y dispositivos. Las preguntas dinámicas a partir de resultados confirmados quedan fuera de esta entrega.
- No modificar las rutas deportivas, las cuentas, los permisos, el calendario ni la base de datos. No activar servicios de pago.

Pruebas: `node --test lib/quiz/quiz-bank.test.mjs`.
