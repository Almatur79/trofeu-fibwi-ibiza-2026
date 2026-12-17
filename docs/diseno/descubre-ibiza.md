# Actualización editorial y de patrocinio

El texto español de la introducción se cotejó con la portada de la web oficial, incluida la corrección solicitada de «Fiwbi» a «fibwi». Se mantiene completo y se acompaña de seis bloques en español, catalán, inglés, portugués y uzbeko. Las propuestas al aire libre se presentan con recomendaciones de diciembre. Las actividades programadas y los horarios se consultan en los portales oficiales. [Texto y recursos oficiales](https://www.trofeuibiza.com/)

Los seis logotipos incorporados se obtuvieron de originales servidos por Wix en la portada y en Acompañantes. Se conservaron las versiones blancas y se optimizaron en WebP. La reducción del 15 % se aplica a los logotipos de patrocinio y organización. [Acompañantes](https://www.trofeuibiza.com/acompanantes)

| Recurso | Original | SHA-256 del original |
|---|---|---|
| afb | [Archivo original](https://static.wixstatic.com/media/e7f2df_9cff583b2a044edd8ef4b7d8d16307a2~mv2.png) | `0d055afaeb45815f6cd703f5d6dbf0ca38367a3b9783c1709ca8ab2d17b71172` |
| carrer-conquista | [Archivo original](https://upload.wikimedia.org/wikipedia/commons/6/68/Carrer_de_la_Conquista%2C_Dalt_Vila%2C_Ibiza_%2842767813785%29.jpg) | `fde07d744ceeff13ab9ea15e041c42abcbd03d251e800e285cd95c5551004f90` |
| dalt-vila | [Archivo original](https://static.wixstatic.com/media/e7f2df_233ecb61f4e8409c9c86745d40bbe6a4~mv2.png) | `c9850508d1231f328042caa9e0a521895eb68d89f5615a84cee2cba77e0dd23d` |
| genova | [Archivo original](https://static.wixstatic.com/media/e7f2df_5c37aa6a788541a5b9d37f5de27db02b~mv2.png) | `dcfcb56c30079b6fd33225f56b6f50d8374ff80b09ae47c276d9e0ae51ae37e3` |
| marca | [Archivo original](https://static.wixstatic.com/media/e7f2df_311fade3d08043ed92e47d1507fc6c97~mv2.png) | `086681bffdd79074b3b620c26d95d0e07e2173322347e26244ce53a1579a6a57` |
| ses-salines | [Archivo original](https://live.staticflickr.com/8018/7102136691_c562e21480_b.jpg) | `a021e5022100f666f548529818ed8447a7281903232fd02d17412403d1068cbc` |
| tribuna-sol | [Archivo original](https://static.wixstatic.com/media/e7f2df_ac3b4cf7e0534106badb9991f58cd2bb~mv2.png) | `f0d42f5be3db5a2a3dda2ae6ce412f9296afce02e95ac9dcf5915f015071643b` |
| ultima-hora | [Archivo original](https://static.wixstatic.com/media/e7f2df_8a278b1885d64ec19f5b94acf657d16b~mv2.png) | `b0ff26ad2cd5222e768e803e99f0c6c9561abfe161090bb8f87840abf33cf1ed` |
| veloviajes | [Archivo original](https://static.wixstatic.com/media/e7f2df_77e867c9e8d542d9b3a40eaf25a6926e~mv2.png) | `e7863ee2da255c0024108c99eac2cbceb1358077eb86aad3ce038083bbed322c` |

El banner de Dalt Vila procede de la web oficial del torneo y mantiene su identidad de Illes Balears Travel. Las otras fotos se redimensionaron y convirtieron a WebP. La app muestra autor, fuente, licencia y adaptación.

- Carrer de la Conquista, Dalt Vila. steve p2008, CC BY 2.0. [Fuente](https://commons.wikimedia.org/w/index.php?curid=175245111) · [Licencia](https://creativecommons.org/licenses/by/2.0/)
- Ses Salines. Michela Simoncini, CC BY 2.0. [Fuente](https://www.flickr.com/photos/59422190@N00/7102136691) · [Licencia](https://creativecommons.org/licenses/by/2.0/)

## Comprobaciones antes de desplegar

Chromium a 320, 390, 820 y 1440 px. Se verificaron 22 logotipos, sus filas y el orden de los medios y organizadores, las tres imágenes editoriales, los seis bloques, los cinco idiomas y la ausencia de desplazamiento horizontal. La pasarela superó nueve pruebas Go con detector de carreras, incluido el acceso de solo lectura al contenido editorial desde la demostración.

Reproducción desde la raíz con `python3 tests/editorial_ibiza_browser.py`.

## Resultado en preproducción

Render dejó activo `dep-dchrhllbedkc73fuqok0` con el commit `858521c0cc6ace14edbd4cb6c1284b2fdae940cd`. El ensayo HTTPS de la demostración cotejó fila a fila 145 partidos, 53 equipos y nueve campos. Descargó el módulo, los nueve WebP editoriales y tres muestras de escudos y equipaciones. También comprobó que la invitación general sigue siendo necesaria y que la demostración rechaza la descarga de plantillas y la autenticación privada. Los tres destinos turísticos de la guía respondieron HTTP 200.

[Comprobación HTTPS](https://github.com/Almatur79/trofeu-fibwi-ibiza-2026/actions/runs/50031472875/job/154230058231) · [Patrocinadores en móvil](capturas/patrocinadores-22-movil.jpg) · [Descubre Ibiza en móvil](capturas/descubre-ibiza-movil.jpg)
