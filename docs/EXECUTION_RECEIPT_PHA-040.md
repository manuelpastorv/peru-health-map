# PHA-040 · recibo de ejecución

## Resultado

Rediseño editorial y móvil del atlas en la misma URL y sin alterar datos, métodos, fuentes ni interpretaciones. La portada del mapa orienta con una pregunta común, resume fuente/fecha/límite, muestra el territorio y prioriza el mapa. El registro RENIPRESS usa filas nativas expandibles para que el listado inicial sea breve y cada detalle siga disponible.

## Evidencia visual

Capturas generadas desde la ruta raíz de la aplicación:

- [Móvil 390 × 844](evidence/PHA-040/mobile.png)
- [Móvil estrecho 320 × 844](evidence/PHA-040/mobile-320.png)
- [Ampliación equivalente a 200%](evidence/PHA-040/mobile-zoom.png)
- [Escritorio](evidence/PHA-040/desktop.png)

La revisión externa de acabado confirmó pase en escritorio y en los tres tamaños pequeños. A 390 px el mapa empieza en y=534 con 310 px visibles; a 320 px empieza en y=652 con 192 px visibles. A 195 px CSS (aproximación a 200% de ampliación) no hay desbordamiento horizontal y la lectura continúa verticalmente.

## Verificación local

- `node --test tests/*.mjs`: 26/26.
- `python3 -m unittest discover -s tests -p 'test_*.py'`: 46/46.
- `node tests/browser-health.cjs`: pase completo en Chrome local; incluye flujo de territorio, fuentes disponibles/no disponibles, capas, personal, inversiones, camas, accesibilidad del mapa, detalles RENIPRESS, búsqueda y paginación.
- `node --check portal.mjs` y `node --check tests/browser-health.cjs`: pase.
- `git diff --check`: pase.
- La fuente Newsreader se sirve localmente y se incluye su licencia OFL.

El detector Impeccable registró 191 hallazgos en el conjunto del sitio (39 warnings y 152 advisory), principalmente estilos de páginas y visualizaciones heredadas fuera del atlas rediseñado. Marcó una imagen de leyenda que se crea sin `src` y recibe la URL al activar esa capa, además de etiquetas decorativas en otras rutas. No se presenta el escaneo global como limpio. Las capturas y la revisión manual se centraron en el flujo raíz PHA-040.

## Límites y publicación

No cambiaron snapshots de datos ni contratos de fuentes. La ficha RENIPRESS sigue sin afirmar operación o disponibilidad actual. CI, merge y verificación pública exacta de GitHub Pages se completan y enlazan en el PR #81 antes del cierre.
