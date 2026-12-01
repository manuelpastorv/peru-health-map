# Recibo de ejecución · PHA-011 Exportación visual

## Objetivo
Permitir descargar desde la experiencia cartográfica la visualización seleccionada con territorio, capa, indicador/periodo, leyenda, fuente y límites metodológicos.

## Implementación
Se añade un exportador SVG que captura las geometrías vectoriales y puntos/agrupaciones visibles, incorpora el nombre de territorio, capa y periodo, y agrega procedencia y advertencias de la ficha actual. Los mosaicos raster de OpenStreetMap no se embeben en el archivo; el SVG conserva la visualización temática disponible en el mapa.

## Aceptación
**Cerrado y verificado en producción.** CI determinístico y navegador pasaron. El run `46590121025` comprobó los bytes publicados del portal y snapshot, y ejecutó el smoke público con Chromium en desktop y mobile. El SVG se descargó y se leyó; contiene el hash MEF y la advertencia descriptiva.
