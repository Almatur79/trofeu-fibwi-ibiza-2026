# Preparación técnica privada y observaciones de organización

El calendario aprobado de 140 partidos se conserva íntegro. El ensayo técnico de Kiko Serra se completó en local. Queda preparada la integración privada en una ventana autorizada, con la publicación oficial bloqueada. Las observaciones horarias son un registro para dirección y quedan fuera de la decisión sobre si abrir un entorno técnico privado.

## Correspondencias de equipos

Las propuestas distinguen los IDs ya existentes de los IDs de ensayo que figuran en el archivo de integración. El catálogo consultado es el local. Las equivalencias ortográficas se proponen para reutilizar los datos existentes. Ante dos candidatos, conserva sus datos separados hasta que dirección identifique la plantilla correcta.

| Equipo en el calendario aprobado | ID anterior y nombre de catálogo local | ID propuesto para integración |
| --- | --- | --- |
| Sub-9 · AD Penya Independent | `u9-06` · A.D. Penya Independent | `u9-06` |
| Sub-9 · AD Colegio San Pedro | `u9-01` · AD Col. San Pedro | `u9-01` |
| Sub-10 · Club Calcio Oldenburg | Sin ID Sub-10. El ID `u9-05` corresponde a Sub-9 | Alta `u10-ol` |
| Sub-10 · Vitoria SC | `u10-01` · Vitoria de Guimaraes | `u10-01` |
| Sub-11 · Sherdor FC Academy | Sin ID Sub-11. `u12-06` corresponde a Sub-12 | Alta `u11-sh` |
| Infantil · Sherdor FC Academy | `inf-03` · Sherdor FC Academy U13 y `inf-08` · Sherdor FC Academy U14 | Propuesta `inf-08` por coincidencia de grupo B. `inf-03` era del grupo A. Confirma la plantilla antes de migrar datos y conserva `infantil-sh` como ID de ensayo. |

## Campos y orden de integración

- **Portmany** se corresponde con **Camp Municipal d'Esports de Sant Antoni** en el catálogo local. Usar `venue_id=antoni`, `pitch_id=antoni` en PostgreSQL y `antoni-0` en la webapp, conservando el rótulo «Portmany» de la fuente. La referencia es una correspondencia de catálogo para el ensayo. Confirma la instalación física con dirección antes de asignar el operador.
- **Kiko Serra 1** usa sede `kiko`, campo PostgreSQL `kiko1` y campo de la aplicación `kiko-1`. **Kiko Serra 2** usa sede `kiko`, `kiko2` y `kiko-2`. Ambas pistas tienen formatos 7 y 8. El carril F11 anterior queda inactivo tras comprobar que carece de partidos y asignaciones. Los operadores reciben un único campo cada uno. La API lee las pistas activadas desde PostgreSQL y mantiene el control de ámbito en el servidor.

1. Sigue la [preparación de Supabase y Render](../cierre-definitivo/INTEGRACION.md). Comprueba la referencia `xlazediodcplxnkusakb`, verifica la huella de partidos, conserva el último despliegue sano y obtén copia de los esquemas, las ACL y el catálogo de campos. Mantén Render Free y el despliegue automático desactivado.
2. Sigue el orden SQL ya documentado. Aplica al final [la migración Kiko](../../../fixes/kiko_serra_preproduccion.sql) en la ventana autorizada. Aborta si falla la comprobación de identidad o el campo F11 tiene referencias. Comprueba que la huella de partidos siga siendo idéntica. La migración ajusta exclusivamente el catálogo de pistas.
3. Despliega manualmente la revisión de esta entrega en Render privado. Comprueba `/healthz`, invitación HTTPS y bloqueo de la API anónima. Repite el control de las 11 cuentas con datos ficticios y comprueba, con una cuenta para cada Kiko, que puedan gestionar su propia pista y que la pista vecina devuelva 403. Conserva los seis perfiles existentes.
4. Si necesitas revertir, vuelve al binario sano y restaura el catálogo anterior. [Reversión SQL](../../../fixes/kiko_serra_revertir_preproduccion.sql) exige que las pistas nuevas carezcan de partidos, asignaciones e incidencias. Si surgieron referencias, congela escrituras y reconcilia antes de revertir. [Ensayo SQL](kiko-sql.log) · [Ensayo HTTP](kiko-http.log)
5. Mantén bloqueadas la publicación oficial y la carga del calendario en hosting. El despliegue técnico privado y las pruebas de HTTPS no dependen de aceptar las incidencias horarias. La carga posterior exige cotejar las equivalencias de catálogo con los datos del destino y la autorización correspondiente.

## Incidencias horarias

| Clase | Control | Resultado |
| --- | --- | --- |
| Confirmado | Descanso de SD Portmany B Infantil | Diez minutos entre los turnos de las 16:00 y 17:00 del día 28, con el bloque operativo de 50 min. Filas 58 y 63. |
| Dependiente de la reserva | Finales Sub-9 y Sub-10 en Sant Rafel 2 | Turnos de las 17:30 y 18:20 del día 29. Un minuto de solapamiento si se utiliza íntegramente la reserva. Filas 130 y 137. |
| Dependiente de la reserva | Calentamiento de campo | Siete pares dejan tres minutos tras reservar el bloque completo. El CSV identifica cada transición. |
| Potencial | Descanso, carga y CD Génova | 28 pares de descanso, 35 casos de carga diaria y 40 pares de partidos para los dos CD Génova. Dependen de puestos, resultados o estimaciones de traslado. |
| Referencia anterior | Franjas, sedes de finales, concentración y rotación | 36 partidos fuera de las franjas previas, tres finales fuera del conjunto anterior, seis repartos de sede y dos repeticiones entre jornadas. Son diferencias frente al marco de planificación anterior. |

[Tabla completa por partido y hora local](incidencias-horarias.csv) · [Calendario e identificadores de ensayo](integracion.json) · [Evidencia deportiva existente](simulacion.log)

La regresión HTTP de las once cuentas se repitió porque cambió la validación del catálogo en el servidor. Se conservaron las garantías de aislamiento, concurrencia, auditoría y recuperación. Las simulaciones de 140 partidos se conservaron tal como se ejecutaron. [Regresión de cuentas](kiko-once-cuentas.log)
