# Escudos alojados en WebKit con perfil de iPhone 13

El navegador visitó la preproducción privada mediante invitación. Verificó geometría visible y decodificación de las imágenes de los 53 equipos. El recorrido cubrió las seis categorías, los grupos, las listas y fichas individuales y Favoritos. Después de recorrer esas vistas, también decodificó los 53 escudos en Partidos. Las preferencias de favoritos se guardaron únicamente en el navegador de ensayo.

El control frío sobre la versión anterior detectó 21 respuestas HTTP 503 en peticiones de escudos. Algunas tarjetas acababan mostrando iniciales. La candidata configura la carga diferida antes de asignar el origen de la imagen y reintenta una vez los escudos alojados si hay un error transitorio. La regresión aislada inyectó HTTP 503 y verificó la recuperación en Chromium y WebKit. El resultado frío de la candidata se evalúa separadamente una vez que Render confirme su despliegue.

[Prueba alojada y capturas](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50611246089) · [Regresión WebKit de la candidata](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50609975718)

Estas pruebas emplearon WebKit automatizado con un perfil de iPhone, sin utilizar un dispositivo físico.
