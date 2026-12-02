# Planificador dinámico · versión de pruebas

El planificador se abre desde **Acceso organización → Planificador** en una copia de la aplicación existente. Carga los 146 partidos del candidato aprobado provisionalmente. Conservar, mover o publicar turnos en esta copia solo afecta a su base SQLite local.

## Iniciar la versión

Con Python 3.11 o posterior, ejecuta desde la raíz del repositorio:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r planificacion/requirements.txt
TROFEU_TEST_PASSWORD='elige-una-clave-de-pruebas' .venv/bin/python planificador/servidor.py --db .planificador/pruebas.sqlite
```

Abre **http://127.0.0.1:8090/** en ese mismo equipo. La contraseña es la que elegiste al iniciar el servidor.

| Cuenta de prueba | Acceso |
|---|---|
| admin@trofeu.test | Borrador, reorganización, bloqueos, historial, Excel, publicación local y marcadores manuales |
| superadmin@trofeu.test | Mismas operaciones del planificador, con el rol de superadministrador |
| campo@trofeu.test | Vista de solo lectura limitada a Sant Rafel 1 |

Usar otro fichero SQLite crea un espacio nuevo con el candidato original. El servidor escucha solo en la dirección local. Las cuentas son independientes de Supabase y expiran al cabo de una hora.

## Cómo usarlo

- Selecciona fecha, sede, campo y categoría. Para mover un partido arrástralo a una franja. Arrástralo sobre otro partido para intercambiar ambos. En tablet y móvil toca la ficha y usa los controles de hora, campo e intercambio.
- Para un cambio por minutos, filtra el alcance. Puedes seleccionar todas las fechas si hay otro filtro activo. Los partidos bloqueados se omiten en cambios masivos y quedan protegidos en los movimientos individuales.
- Registra un cierre con día, sede, campo opcional y horas. Pulsa **Reorganizar** para que CP-SAT busque una propuesta. Primero mantiene los partidos fuera de la incidencia en su sitio. Si esa búsqueda falla, amplía el conjunto de partidos modificables. Si la búsqueda agota el tiempo o incumple una protección, conserva el borrador.
- Se pueden guardar cambios provisionales con conflictos para revisarlos. La publicación y el Excel requieren un borrador válido. **Deshacer** actúa sobre el borrador. Para cambiar el calendario publicado hay que publicar de nuevo con confirmación.
- **Publicar en pruebas** copia los turnos validados al calendario local que muestra la aplicación. La vista pública local arranca con los horarios vacíos para comprobar la separación. El Excel exporta el calendario deportivo con vistas por instalación, campo, categoría, equipo, validación y finales.
- En el **Centro de control deportivo** puedes consultar el estado de la competición y registrar resultados manuales una vez publicado el calendario de pruebas. Los cruces toman sus equipos de las clasificaciones y resultados previos. Un empate sin criterio de desempate suficiente se resuelve desde la confirmación de clasificación de la aplicación.

## Arquitectura y alcance

La interfaz original vive en index.html. Conserva sus cinco idiomas, activos de patrocinadores y módulos de competición. La integración añade un punto de entrada en la zona organizativa. Los controles del planificador existen en español, catalán, inglés, portugués y uzbeko.

La inspección de Supabase se hizo en lectura. La aplicación existente consulta categories, teams, matches, venues y pitches. Los cambios autorizados de matches usan la política de administradores. user_roles permite al usuario consultar su propio rol y field_assignments delimita a los responsables de campo. El catálogo de competición y el candidato JSON sirven de semilla. Los campos locales representan ambas mitades o el terreno completo en las instalaciones mixtas.

La API comprueba autorización al ejecutar cada acción. SQLite separa borrador y copia publicada. La revisión evita sobrescribir una edición concurrente. El historial conserva autor, hora y estado anterior para deshacer. Los conflictos incluyen compatibilidad de formato, cierres, margen entre partidos, descansos, máximo diario, precedencias, CD Génova y CE Cide. La validación completa reutiliza el verificador del candidato, incluida la protección de CF Sant Rafel. Las reservas se cuentan antes del margen de calentamiento.

El entorno usa cuentas y asignaciones de prueba. La copia local permite probar marcadores manuales y confirmaciones de clasificación. Los eventos por jugador requieren los datos y servicios del entorno original. La integración con cuentas reales y la publicación remota siguen pendientes de un entorno de preproducción autorizado.

## Pruebas

```bash
node --test planner-core.test.cjs
.venv/bin/python planificador/pruebas.py
npm install --no-save playwright
TROFEU_TEST_PASSWORD='elige-una-clave-de-pruebas' node planificador/pruebas-navegador.cjs
```

La prueba de navegador necesita Chromium instalado. Se puede seleccionar su ruta con CHROMIUM y la URL del servidor con TROFEU_TEST_URL. Usa una base SQLite de pruebas, porque la prueba publica localmente al final.

Se simulan retrasos de 30, 60 y 120 minutos, intercambio y cambio de campo, solapamiento F11 con F7/F8, cierre meteorológico parcial, cierre durante toda la jornada y protección de partidos bloqueados. Se prueban la revisión concurrente, peticiones sin sesión, origen cruzado, el rol de campo, el requisito de confirmar y el bloqueo de publicación con conflictos. Chromium verifica los movimientos visuales, deshacer, los cinco idiomas, cierre de sesión y vistas de ordenador, tablet y móvil. Consulta [los resultados y el alcance de las pruebas](PRUEBAS.md).
