# Clausura y entrega de premios · 29 de diciembre de 2026

Simulación interna. Horas locales de Ibiza. Entrega conjunta de las seis categorías en Sant Rafel. El calendario deportivo no reserva actos después de cada final.

## Resultado

| Hora del acto | Calendario deportivo | Montaje desde | Llegada límite |
|---|---|---:|---:|
| 20:00 | Sin calendario completo verificado | 18:00 | 19:45 |
| 20:30 | Sin calendario completo verificado | 18:30 | 20:15 |

El máximo de tres partidos al día por equipo se aplica a todas las trayectorias posibles, incluidas las eliminatorias. Los calendarios anteriores auditados alcanzan cuatro partidos en alguna trayectoria, por lo que sirven como semillas de búsqueda. El registro distingue INFEASIBLE en los modelos ensayados de UNKNOWN al terminar el tiempo de cálculo.

## Por qué ninguna hora resuelve el límite deportivo

Cada uno de los seis equipos de Infantil B tiene cinco partidos de grupo. Cualquiera puede clasificarse para semifinales y sumar un séptimo encuentro en la final o en el tercer puesto. Con un máximo de tres el 28 y tres el 29, los seis necesitan jugar al menos una vez el 27. Eso exige tres partidos de Infantil B el primer día. El grupo B puede estar en una sede distinta del A, pero juega en una sola sede con un campo F11. La ventana 15:00–17:00 dura 120 minutos y tres partidos requieren al menos 129, aun sin margen operativo. Con turnos de 50 minutos hacen falta 150 minutos. El certificado de OR-Tools confirma este conflicto incluso retirando las reglas de la ceremonia.

Como referencia para decidir, ampliar el 27 a las 17:30 permitiría esos tres turnos F11 de 50 minutos. Autorizar dos sedes para Infantil B ese día también eliminaría este bloqueo de capacidad. Cada cambio necesitaría autorización y una nueva validación de los 146 partidos. No se aplicó ninguno al calendario.

## Presupuesto de llegada

El fin reservado del partido ya incluye el margen de penaltis. Se ensayaron 8 minutos en todos los cruces eliminatorios y 12 en las finales. A partir de ese fin se presupuestan 15 minutos de contingencia adicional y 25 de duchas. Desde otra sede se añaden 10 para embarcar, 20–25 de ruta estimada en autobús, 10 de tráfico y 5 de desembarque. En Sant Rafel se asignan 5 minutos de recorrido a pie. En ambos casos se exige llegar 15 minutos antes del acto.

| Origen | Último fin reservado para acto 20:00 | Último fin reservado para acto 20:30 |
|---|---:|---:|
| Es Putxet | 18:20 | 18:50 |
| Sant Josep | 18:15 | 18:45 |
| Sant Rafel | 17:45 | 18:15 |
| Can Cantó | 18:20 | 18:50 |
| Sant Antoni | 18:20 | 18:50 |
| Kiko Serra | 18:15 | 18:45 |

Si el acto empieza a las 20:00, recepción objetivo entre las 19:15 y las 19:45. Si empieza a las 20:30, entre las 19:45 y las 20:15. El Excel calcula por sede la hora límite de embarque y de salida. Los equipos con jornada cerrada con antelación pueden salir desde sus alojamientos al inicio de la recepción. Los últimos partidos alimentan la segunda oleada. Hay que validar el número de autobuses, los alojamientos y la capacidad de desembarque para convertir las ventanas en servicios confirmados.

## Montaje y disponibilidad

Sant Rafel debe terminar sus partidos antes de las 17:45 para acto a las 20:00, o antes de las 18:15 para acto a las 20:30. Los 15 minutos siguientes permiten despejar el campo. El montaje entra a las 18:00 o 18:30 y dispone de 75 minutos hasta la apertura de la recepción. La comprobación de fútbol y montaje corresponde al modelo. La ficha pública confirma el recinto municipal. No se encontró una agenda de reservas del campo de fútbol que confirme el permiso para el 29, ni un servicio público de consulta para este uso. El anuncio de Sporttia identifica las pistas de tenis de Sant Rafel entre sus instalaciones y no el campo de fútbol.

La confirmación pendiente debe cubrir acceso exclusivo al terreno, zonas de vestuarios, iluminación, sonido y espacio de llegada de autocares. El teléfono publicado del complejo es **971 198 028**. La ordenanza remite a la Oficina de Atención al Ciudadano y la sede electrónica para solicitudes de uso.

- [Ficha municipal del complejo](https://visit.santantoni.net/deporte/instalaciones-deportivas/complejo-deportivo-de-sant-rafel/)
- [Ordenanza municipal y autorización de uso](https://transparencia.santantoni.net/t/normativa/1022)
- [Programa público de Navidad 2026](https://lavozdeibiza.com/que-hacer-en-ibiza-y-formentera/navidad-en-sant-antoni-2026-programa-completo-dia-por-dia/)
- [Cobertura de Sporttia en Sant Antoni](https://www.noudiari.es/noticias-ibiza-formentera-sidebar/sant-antoni-habilita-una-aplicacion-para-la-reserva-de-las-instalaciones-deportivas-municipales/)

[Excel con límites de llegada, auditoría y pruebas](Clausura-Sant-Rafel.xlsx) · [Registro de OR-Tools](ejecuciones.json)
