# Criterios confirmados del mejor segundo Sub-11

Fuente de la implementación del mejor segundo: página 3, apartado 03, según la confirmación de organización. Cada cociente usa todos los partidos de grupo del equipo. Los productos cruzados de enteros determinan el mayor coeficiente de puntos y de diferencia de goles, y después el menor coeficiente de Fair Play y de goles encajados. Se limita la diferencia a nueve por encuentro y la concesión a los goles propios más nueve. En acta, una doble amarilla suma dos en total, con un punto por la primera amonestación y otro al registrar la segunda. Una roja directa suma tres.

El servidor publica los cuatro numeradores, el número de partidos y el criterio determinante. El cuadro se resuelve en la transacción que cierra los grupos o confirma las posiciones intragrupo que aún estén empatadas. Dirección solo puede registrar un sorteo exacto con referencia del Comité y un equipo entre los empatados. Un reenvío del mismo sorteo no crea otra revisión. Se rechazan cambios de sorteo con un cruce iniciado. SF y BR mantienen el [contrato de orígenes](../2026-12-11-sub11/README.md).

## Evidencia local

- [Simulación de 140](coef-140.jsonl). Se cerraron los 140 partidos en una base PostgreSQL local. Se probaron y persistieron las ramas automáticas A, B y C. Un empate B/C dejó los cruces pendientes hasta un sorteo válido. Se verificaron la idempotencia y cinco rechazos, incluido un cambio tras el inicio de una semifinal. Las consolaciones eran ficticias.
- [Regresión 143](coef-143.jsonl) y [regresión 146](coef-146.jsonl), ambas sin discrepancias. La huella histórica se conservó.
- Pasaron 25 pruebas unitarias, 18 de integración histórica y 8 del oráculo en Python, además de 68 Node. Las pruebas nuevas verifican cada coeficiente, los empates exactos entre cuatro y tres partidos, la diferencia superior a nueve y las sanciones de Fair Play.
- Chromium local a 390 px mostró los coeficientes sin redondear y el criterio del sorteo en la clasificación Sub-11.

Para las otras categorías se mantuvo el orden de criterios del motor y se contrastó con el oráculo del repositorio. La clasificación integrada presenta el orden del servidor incluso antes de finalizar los grupos. No había un PDF adjunto accesible en el entorno y el [reglamento enlazado](https://www.trofeuibiza.com/_files/ugd/e7f2df_8764b4c0981a42d0aaa7d94786fc559c.pdf) devolvió HTTP 403. El cotejo documental independiente de los criterios generales queda pendiente.

La versión se mantiene en la rama de certificación. No se importó el calendario definitivo ni se aplicaron cambios en Supabase, Render, producción o main. La certificación definitiva de los 140 requiere la tabla oficial de consolación y un contraste en lectura del inventario y los orígenes oficiales.
