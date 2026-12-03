# Capacidad operativa acordada por Dirección

**500 usuarios simultáneos en operación y 1.000 en una prueba extraordinaria.** Se conserva la separación entre la entrada pública y la entrada de operaciones. Las mediciones por encima de 1.000 quedan archivadas como diagnóstico histórico y quedan fuera de la decisión de capacidad.

| Nivel | Ensayo de aceptación con HTTPS | Criterios |
| --- | --- | --- |
| 500 | Carga sostenida con espectadores consultando resultados y responsables de campo registrando goles, tarjetas y actas. | Al menos 99,9 % de lecturas correctas y p95 inferior a 2 s. Confirmación p95 de actas inferior a 2 s como objetivo operativo de esta certificación. Cada escritura aceptada queda registrada una vez. |
| 1.000 | Ráfaga extraordinaria con escrituras de campo concurrentes. | Los mismos umbrales de lectura. Todas las escrituras válidas se confirman una sola vez. Una revisión obsoleta se rechaza explícitamente y conserva el acta. |

En ambos niveles se mide desde un generador independiente del equipo candidato. Se verifica la sesión de campo por su entrada protegida, el bloqueo de acceso desde fuera de la red de organización y la recuperación tras reenvíos. El laboratorio puede ensayar 30 y 60 minutos. Para medir p95 de actas se conservan las latencias individuales y se separa el pico extraordinario de la operación ordinaria. La campaña del laboratorio conserva las etiquetas de cada oleada. La prueba extraordinaria debe incluir operaciones de campo mientras aún queden consultas pendientes.

## Evidencia reutilizada

| Lectores | Lecturas correctas | p95 lectura | Confirmación del gol concurrente |
| ---: | ---: | ---: | ---: |
| 500 | 500 de 500 | 888 ms | 386 ms |
| 1.000 | 1.000 de 1.000 | 1.381 ms | 729 ms |

La evidencia corresponde al binario Go 1.27.4, dos entradas HTTPS locales con una CA de ensayo y PostgreSQL y GoTrue aislados. Ambas escrituras coincidieron con consultas en curso. El reenvío de los eventos no los duplicó. El registro de 60 minutos se conserva para el binario anterior y el perfil histórico. Las nuevas campañas ordinarias usan 500 por oleada y una ráfaga inicial de 1.000. [Ráfagas HTTPS](evidencia-https/binario-final.log) · [Registro histórico sostenido](evidencia-certificacion/sostenida-60min.jsonl)

## Pendiente en la infraestructura de destino

Verificar los nombres y certificados previstos, el acceso a la entrada de operaciones desde redes autorizadas y su rechazo desde el exterior. Medir carga mixta sostenida, uso de CPU y RAM, latencias de actas y presión sobre conexiones SQL en una copia autorizada del equipo y su red. Confirmar la ejecución de OR-Tools y los ejercicios de recuperación que dependan de ese entorno. La plantilla usa pesos relativos de CPU y mantiene la separación de entradas sin exigir cuatro núcleos. Si falla el aislamiento a la capacidad acordada, medir el cuello de botella antes de cambiar el dimensionamiento.

La rama conserva el dictamen **NO APTO** hasta verificar la infraestructura definitiva y cumplir las restantes condiciones deportivas y operativas. El nuevo calendario sigue pendiente de entrega. [Configuración HTTPS](../produccion/https/README.md) · [Dictamen](DICTAMEN-CERTIFICACION.md)
