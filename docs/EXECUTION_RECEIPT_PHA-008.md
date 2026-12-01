# Recibo de ejecución · PHA-008 Cruce territorial ENDES

## Pregunta y resultado previsto
Cruzar anemia infantil de 6–35 meses con uno de tres indicadores maternos ENDES para responder: ¿qué departamentos presentan valores relativamente desfavorables en ambos indicadores durante el mismo año publicado?

## Fuentes
- INEI, ENDES 2025, cuadro 06.1A (anemia) y cuadros 27A, 32A y 33A (salud materna): [informe oficial](https://proyectos.inei.gob.pe/endes/2025/ppr/Informe_Indicadores_de_Resultados_de_los_Programas_Presupuestales_ENDES_2025.pdf).
- Ficha y licencia ODbL declarada: [catálogo ENDES 2025](https://www.datosabiertos.gob.pe/dataset/encuesta-demogr%C3%A1fica-y-de-salud-familiar-endes-2025-instituto-nacional-de-estad%C3%ADstica-e-5).
- Los valores proceden de los snapshots versionados [anemia](../data/anemia_endes.json) y [salud materna](../data/salud_materna_endes.json), que conservan método y periodo.

## Método explícito
- Unión por código departamental ENDES exacto y por el mismo año.
- Incluye 24 unidades comparables: 23 departamentos distintos de Lima más Callao.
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
**Completado y verificado en producción.** PHA-008 está en `main` en `c87d26e0c6795cf192d5c8cd96932ec7509405cd`. Pasaron las pruebas determinísticas, la identidad exacta de los archivos desplegados y el smoke test con Chromium sobre la URL pública y la geometría SERFOR real. El flujo publicado comprobó 24 unidades, el selector de periodo, la interacción del mapa y la descarga CSV.

- [Aceptación determinística y de producto](https://github.com/manuelpastorv/peru-health-map/actions/runs/46583110584)
- [Smoke test de GitHub Pages](https://github.com/manuelpastorv/peru-health-map/actions/runs/46583110566)
- [Build y despliegue de Pages](https://github.com/manuelpastorv/peru-health-map/actions/runs/46583108517)

El alcance sigue siendo descriptivo, departamental y no causal, con Lima excluida del polígono único. No equivale a completar las diez capas del contrato rector.

## Punto de retorno
Base PHA-008: main tras cierre de PHA-007, commit `13475fd71c0edb4ce70e94c7d9049509cad344ee`.
