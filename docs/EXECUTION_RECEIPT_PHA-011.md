# Recibo de ejecución · PHA-011 Exportación visual

## Objetivo
Permitir descargar desde la experiencia cartográfica la visualización seleccionada con territorio, capa, indicador/periodo, leyenda, fuente y límites metodológicos.

## Implementación
Se añade un exportador SVG que captura las geometrías vectoriales y puntos/agrupaciones visibles, incorpora el nombre de territorio, capa y periodo, y agrega procedencia y advertencias de la ficha actual. Los mosaicos raster de OpenStreetMap no se embeben en el archivo; el SVG conserva la visualización temática disponible en el mapa.

## Aceptación
Pendiente de correr CI determinístico y navegador desktop/móvil con lectura del archivo descargado. El contrato solo podrá cerrarse después del smoke público y la comparación del portal desplegado.
