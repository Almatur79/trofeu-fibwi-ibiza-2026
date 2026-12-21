# Ensayo externo pendiente · 60 consultas/s durante 30 minutos

## Condiciones para comenzar

- Confirmar importe previsto hasta finalizar el torneo, impuestos y cambio en Render Billing y Supabase Billing. El gasto total debe permanecer en 60 EUR. Las métricas de transferencia por servicio no son un contador facturable.
- Disponer de una base de ensayo independiente, exclusivamente sintética, con cuentas y claves de ensayo, y una identidad de base verificada antes de habilitar al generador. El proceso de ensayo debe fallar si detecta la referencia operativa. El laboratorio Render sigue suspendido y su proyecto independiente está inactivo.
- Si se requiere el mismo dominio, instancia y ruta para las lecturas y escrituras concurrentes, reservar una ventana de mantenimiento y obtener autorización para un cambio temporal del destino de datos del servicio oficial a ese entorno aislado. Conservar configuración y despliegue actual, mantener cerrada la admisión pública y restaurar el destino anterior al terminar. Una prueba simultánea en dos servicios independientes no mide su contención en la misma instancia. Si se usan invitaciones, la prueba desarrolla evidencia del circuito privado. El tráfico anónimo tiene otra admisión y proyección.
- Reutilizar el generador `planificador/preproduccion/render/ensayo/https_externo.py` como referencia. Está fijado a la URL de ensayo con un límite específico de 35 MB y 3.000 lecturas. Adaptar el perfil y las guardas en el generador aislado antes de lanzarlo. No sustituir su URL por el dominio oficial en un generador que también escriba.

## Perfil y control

Repartir 500, 1.000 y 1.500 sesiones sobre intervalos de 20 a 30 segundos, con escalones aproximados de 20, 40 y 60 solicitudes/s. Mantener el último escalón 30 minutos conforme al margen confirmado. Conservar ETag por sesión, cargar un porcentaje explícito de portadas y archivos fríos y contabilizar navegación y reintentos aparte del marcador. Medir carga ofrecida, 200, 304, 429, 5xx, errores de transporte y p95/p99 por ruta y escalón. Los 304 no llevan cuerpo. Los 429 cuentan como limitaciones y sus reintentos deben respetar Retry-After.

Realizar actas sintéticas de nueve operadores y dos administradores bajo concurrencia con la lectura. Confirmar autorización, atribución, persistencia y reenvío idempotente. Vigilar CPU y RSS de Render, conexiones activas y memoria de Supabase y consumo de transferencia de ambos. Tras el pico, reducir el ritmo y confirmar recuperación del marcador y de las actas, sin duplicados. Después de volver al entorno operativo, cotejar inventario y cierre anónimo.

Condiciones propuestas de parada: 5xx o errores de transporte superiores al 1 % durante 60 segundos, 429 superiores al 5 % durante dos minutos, CPU por encima del 85 % durante tres minutos, RAM o conexiones en el 80 % del límite verificado, cualquier acta perdida o duplicada, pérdida del acceso privado o agotamiento del techo de bytes autorizado. Detener la generación en origen y mantener las actas prioritarias.

## Presupuesto del ensayo

A 60/s durante 30 min son 108.000 consultas. Con la medición histórica de 6.218 bytes de cuerpo comprimido y una reserva de 600 bytes por respuesta, la fase sostenida de solo marcador se estima en 0,20 GB al 80 % de 304 o 0,74 GB si todos devuelven 200. No incluye escalones previos, entrada de página, imágenes, reintentos ni tráfico Supabase. Si se suman 1.500 entradas completamente nuevas, el modelo previo añade aproximadamente 1,51 GB. Confirmar por separado cobro de transferencia y cómputo. El cargo incremental de tráfico puede ser cero dentro de las cuotas, pero requiere confirmar el saldo real. Una rama Micro adicional tiene cómputo publicado de 0,01344 USD/h antes de transferencia, disco e impuestos y requiere autorización si se usa. No se contrató ni activó.
