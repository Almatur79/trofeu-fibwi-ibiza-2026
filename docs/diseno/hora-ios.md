# Controles de hora en Incidencias de campo

Cada etiqueta de hora define una columna que puede contraerse por debajo del tamaño intrínseco del control nativo. El input conserva `type="time"`, sin sustituir el selector del sistema. El ancho se calcula con `border-box`, un máximo del 100 %, mínimo cero y márgenes laterales nulos, incluidos los que añadía la regla general de formularios. La presentación del valor nativo de WebKit se limita al ancho disponible.

La prueba de Chromium comprueba la caja de ambos controles contra su etiqueta y el formulario, con y sin foco, a 320, 375, 390, 430, 820 y 1440 px. También comprueba que conservan el tipo nativo y que se mantiene la validación del formulario. Pasaron 89 pruebas Node y 33 Python.

[Registro de Chromium](hora-ios-pruebas.txt) · [Captura a 320 px](capturas/hora-ios/320-admin-incidencias.jpg) · [Captura a 390 px](capturas/hora-ios/390-admin-incidencias.jpg)

La prueba automatizada comprueba el foco, sin reproducir el teclado ni el selector nativo de un iPhone. Queda pendiente comprobar físicamente en Safari ambos controles con el teclado abierto y cerrado.

El tag `trofeu-restauracion-hora-ios` fija el punto de restauración `e0e80d8a616bb14d686e6f92c8fa10b1bf530412`, despliegue privado `dep-dch3lr40916s739ro7a0`.
