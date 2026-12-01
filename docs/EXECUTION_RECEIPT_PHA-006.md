# Recibo de ejecución · PHA-006 ENDES anemia

## Resultado
La rama agrega una capa departamental de prevalencia de anemia infantil en la experiencia cartográfica.

- Fuente de indicador: INEI, ENDES 2025, cuadro 06.1A.
- Definición: porcentaje de niños de 6 a 35 meses con prevalencia de anemia bajo la nueva directriz OMS 2024 / RM 251-2024-MINSA.
- Serie publicada: 2021–2025.
- Para 2025 se conservan IC95%, coeficiente de variación y tamaño muestral sin ponderar.
- Datos y exportación incluyen indicador, método, periodo, fuente, licencia indicada en ficha ENDES y unidad geográfica.
- Lima Metropolitana y departamento de Lima conservan sus filas separadas. No se calcula un agregado ni se colorea una sola geometría con una estimación parcial.
- El mapa usa el servicio de límites censales referenciales 2024 publicado por SERFOR. La geometría solo se muestra si contiene al menos 25 códigos de departamento válidos.
- Seleccionar año actualiza el polígono, la ficha y el CSV. Lima sin asignación territorial exacta aparece como geometría sin dato.

## Cobertura del dato
El archivo incluye la estimación nacional y 26 ámbitos reportados: 24 departamentos más Callao, con los dos dominios ENDES de Lima en lugar de una tasa única para Lima. ENDES ofrece esta capa por departamento, no por provincia, distrito o establecimiento. No se incluye desnutrición ni microdatos de la encuesta.

## Límite de atribución
La ficha de Datos Abiertos de ENDES declara ODbL. El servicio cartográfico entrega límites censales referenciales; no se presenta como delimitación legal definitiva. La prevalencia es una estimación de encuesta y no un conteo administrativo de niños atendidos.

## Artefactos
- `data/anemia_endes.json`: resumen público validado con 2021–2025.
- `contracts/PHA-006.json`: criterio y limitaciones de la capa.
- `health-engine.mjs`: validación, selección temporal y exportación.
- `index.html`, `portal.mjs`, `portal.css`: capa, mapa, ficha y selector.
- `tests/health-engine.mjs`, `tests/browser-health.cjs`: validación de esquema, Lima, precisión y flujo interactivo.

## Validación
- Acceptance determinista + browser CI: run [46578343250](https://github.com/manuelpastorv/peru-health-map/actions/runs/46578343250), ambos jobs en verde.
- Publicación de GitHub Pages: run [46578341968](https://github.com/manuelpastorv/peru-health-map/actions/runs/46578341968), éxito.
- Verificación de archivos exactos contra el commit aceptado 555f9d00309dad783507b30c920ac1feecb5148a: run [46578343313](https://github.com/manuelpastorv/peru-health-map/actions/runs/46578343313), éxito.
- La verificación comparó la página, JavaScript y los datos ENDES publicados. El browser CI ejercitó selección de año, mapa, ficha territorial y descarga CSV.
- Los límites de SERFOR son referenciales; la capa no asigna las dos estimaciones de Lima al polígono único de Lima.
