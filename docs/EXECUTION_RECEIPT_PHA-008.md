# Recibo de ejecución · PHA-008 Cruce territorial ENDES

## Pregunta y resultado previsto
Cruzar anemia infantil de 6–35 meses con uno de tres indicadores maternos ENDES para responder: ¿qué departamentos presentan valores relativamente desfavorables en ambos indicadores durante el mismo año publicado?

## Fuentes
- INEI, ENDES 2025, cuadro 06.1A (anemia) y cuadros 27A, 32A y 33A (salud materna): [informe oficial](https://proyectos.inei.gob.pe/endes/2025/ppr/Informe_Indicadores_de_Resultados_de_los_Programas_Presupuestales_ENDES_2025.pdf).
- Ficha y licencia ODbL declarada: [catálogo ENDES 2025](https://www.datosabiertos.gob.pe/dataset/encuesta-demogr%C3%A1fica-y-de-salud-familiar-endes-2025-instituto-nacional-de-estad%C3%ADstica-e-5).
- Los valores proceden de los snapshots versionados [anemia](../data/anemia_endes.json) y [salud materna](../data/salud_materna_endes.json), que conservan método y periodo.

## Método explícito
- Unión por código departamental ENDES exacto y por el mismo año.
- Incluye 24 unidades comparables: 23 departamentos excluyendo el dominio Lima y Callao.
- Excluye total Perú y Lima Metropolitana/Lima resto de las medianas y del color del mapa. ENDES publica dos dominios de Lima y no existe una única estimación compatible con el polígono departamental.
- Para cada indicador se calcula la mediana simple de las 24 estimaciones del año elegido. “Anemia sobre mediana” significa valor estrictamente mayor que la mediana; “indicador materno bajo mediana”, estrictamente menor.
- El color “ambos” solo señala que se cumplen las dos reglas descriptivas. No representa una categoría clínica ni un umbral de política.

## Límites
Los datos son estimaciones de encuesta y tienen incertidumbre muestral. La vista no combina los intervalos de confianza, no estima efectos causales ni recomienda acciones. Las diferencias pequeñas pueden no ser estadísticamente distinguibles. No hay detalle por provincia, distrito o IPRESS.

## Archivos
- `contracts/PHA-008.json`: alcance, reglas, límites y criterios de aceptación.
- `health-engine.mjs`: unión exacta, cálculo de medianas y exportación.
- `portal.mjs`, `index.html`, `portal.css`: mapa bivariado, dispersión, tabla, selector temporal e indicador, fuente y descarga.
- `tests/health-engine.mjs`, `tests/browser-health.cjs`: pruebas del método y de interfaz.

## Estado de verificación
Implementación en rama. Se completa al pasar CI, el navegador público y la comparación exacta de GitHub Pages. El humo de Pages debe comprobar el cruce sobre la geometría SERFOR real.

## Punto de retorno
Base PHA-008: main tras cierre de PHA-007, commit `13475fd71c0edb4ce70e94c7d9049509cad344ee`.
