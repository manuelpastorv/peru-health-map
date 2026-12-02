# Peru Health Map · Salud Abierta Perú

Mapa nacional para explorar evidencia sanitaria territorial en una sola experiencia, alojado en [GitHub Pages](https://manuelpastorv.github.io/peru-health-map/). Sin cuentas, backend, claves ni servicios de pago.

## Contexto territorial

El selector territorial usa un catálogo independiente de los registros de establecimientos: 1.892 UBIGEO distritales con nombres, reconciliados exactamente con el conjunto publicado por INEI. Así puede elegirse un distrito aunque no haya registros RENIPRESS coincidentes; ese resultado se informa como ausencia de registros en el corte y no como ausencia de atención. Se publican códigos y topónimos atribuidos a SERFOR / INEI, sin geometrías ni cifras de población. El servicio geográfico no declara una licencia explícita de redistribución. [Contrato PHA-027](contracts/PHA-027.json) · [recibo de ejecución](docs/EXECUTION_RECEIPT_PHA-027.md). Búsqueda y límites públicos probados en escritorio y móvil (acceptance `46654010617`, Pages `46654007328`, smoke publicado `46654010693`).
En las capas de oferta y personal, el mapa enfoca el polígono de provincia o distrito cuando coincide exactamente el UBIGEO seleccionado con la geometría censal referencial 2024 de SERFOR/INEI. Si el código no coincide, el mapa avisa y no busca equivalencias por nombre. La geometría no es un límite legal. ENDES y MEF siguen mostrando indicadores en escala departamental. [Contrato PHA-014](contracts/PHA-014.json) · [recibo](docs/EXECUTION_RECEIPT_PHA-014.md).

## Capas publicadas

- **Oferta registrada:** SUSALUD RENIPRESS, corte mensual validado con código IPRESS, territorio, categoría, estado y coordenadas publicadas. El registro no prueba que una IPRESS esté operativa ni que tenga citas, personal, servicios o capacidad disponible.
- **Personal reportado en consulta externa:** MINSA / REUNIS / HISMINSA, corte 3 de noviembre de 2026. Agregado por código IPRESS y profesión, cruzado con RENIPRESS. La fuente informa 230.067 filas y 474.649 reportes de profesionales en 9.426 códigos; 9.408 IPRESS se enlazan con RENIPRESS y 9.187 tienen coordenadas válidas. No es una medición de vacantes, dotación total, disponibilidad ni brecha frente a población. La descarga no declara licencia explícita.

**Inversión pública · MEF:** capa departamental independiente para inversiones con `FUNCION = SALUD` en el archivo de 2026. Muestra número de proyectos, PIM y devengado, con agregación por prefijo UBIGEO válido (7.883 de 7.888 proyectos de salud; cinco no se imputan). No es una serie histórica ni demuestra beneficio territorial; no se compara con ENDES 2025. La capa declara que el diccionario enlazado por el catálogo devolvió 404. El corte está integrado en main y verificado por comparación exacta de archivos y smoke público desktop/móvil (run `46590121025`). [Contrato PHA-009](contracts/PHA-009.json) · [recibo y auditoría](docs/EXECUTION_RECEIPT_PHA-009.md).

**Cruce territorial ENDES:** compara anemia infantil con uno de tres indicadores maternos en el mismo periodo; une 24 unidades territoriales (23 departamentos y Callao), calcula medianas descriptivas, colorea cuatro grupos en el mapa y descarga los datos con ambos valores y método. Lima no se asigna al polígono único y el cruce no es causal ni un umbral de política.

**Anemia infantil · ENDES:** capa departamental activa con prevalencia 2021–2025 según el cuadro 06.1A del INEI, nueva directriz OMS 2024 / RM 251-2024-MINSA. El año cambia mapa, ficha y CSV. Para 2025 se muestran IC95%, coeficiente de variación y n sin ponderar; esos valores no se inventan para años anteriores. ENDES no ofrece esta estimación por provincia o distrito. Lima Metropolitana y el departamento de Lima se mantienen separados; no se combinan ni se pinta el único polígono de Lima con una estimación parcial. La geometría censal de SERFOR 2024 es referencial. No se muestra desnutrición en esta capa.

**Salud materna · ENDES:** tres estimaciones departamentales 2021–2025: primer control prenatal en el primer trimestre (cuadro 32A), seis o más controles prenatales (33A) y parto institucional (27A). Los selectores de indicador y año actualizan mapa, ficha, serie y CSV. Para 2025 se muestran IC95%, CV y casos sin ponderar. Lima Metropolitana y Lima resto se mantienen separados; estas cifras no miden disponibilidad por IPRESS ni acceso geográfico.

La accesibilidad se muestra como raster del producto MAP Explorer, con selector de modo a pie o motorizado, leyenda oficial y foco territorial mediante límites UBIGEO. El modelo estima minutos al hospital o clínica geolocalizados más cercanos y usa localizaciones de establecimientos recopiladas en 2019; no representa recorridos observados, operación actual, tiempos puerta-a-puerta ni promedios ponderados por población. PHA-031 encontró coincidencia exacta de píxeles entre Explorer y Accessibility en dos ventanas de Perú, pero no afirma equivalencia global; la capa pública usa Explorer, cuya metadata declara minutos. PHA-034 validó una grilla de 1/120° en EPSG:4326 dentro de los 25 departamentos: 99,9623% de centros de píxel con valores válidos en ambos modos. PHA-035 validó teselas WMS y la leyenda oficial. La política MAP declara CC BY 3.0 para sus mapas; se muestra atribución a MAP y Weiss et al. (2020). No existe serie temporal comparable; no se inventa un selector de años. El raster no calcula estadísticas distritales. Se puede descargar una ficha HTML imprimible con el mapa WMS, la leyenda oficial, la cita y los límites; necesita conexión a internet para cargar la imagen. La accesibilidad puerta-a-puerta actual requiere población, destinos y redes locales compatibles; no se infiere desde distancia recta. La vulnerabilidad sigue bloqueada. La capacidad (SUSALUD F500.2) sigue desactivada: PHA-020 y PHA-021 no resolvieron un archivo; PHA-022 alcanzó una página archivada, pero una falla de la sonda descargó un PDF ajeno, sin datos de camas. La ruta distinta al reporte directo de camas REUNIS respondió HTTP 403 de Cloudflare antes de renderizar (PHA-026); tampoco produjo datos y no se repetirá. Medicamentos (REUNIS/SISMED) sigue desactivada: el tablero no dejó un corte y una exportación reproducibles. DIGEMID publica un informe de 12 meses por DISA/DIRESA/GERESA, pero el corte de octubre 2026 respondió HTTP 403 al runner de auditoría antes de exponer archivos; no se validaron definición, cobertura ni correspondencia geográfica (PHA-023). El tablero separado de REUNIS por ámbito jurisdiccional cargó, pero no ofreció una exportación resumida utilizable (PHA-024). El reporte REUNIS “EESS con disponibilidad >80%” mostró solo un fragmento de indicador nacional (Oct-26, 79,67%; 6.925 EESS), sin descarga ni tabla territorial completa; no permite clasificar los establecimientos omitidos (PHA-025). CENARES 2024 informa distribución, no stock actual. Cada limitación se muestra en Fuentes. Inversión MEF está disponible solo como agregado departamental 2026 y separado de las necesidades ENDES 2025. Las otras capas no heredan el selector temporal ENDES. No se ha habilitado todavía el cruce estadístico de ENDES con oferta o personal por UBIGEO.

La simulación usa únicamente supuestos que ingresa la persona usuaria. No calcula resultados observados, acceso geográfico ni recomendaciones clínicas.

## Contratos y método

- [Contrato rector PHA-001](contracts/PHA-001.json)
- [Contrato de rediseño móvil y atlas PHA-040](contracts/PHA-040.json)
- [Matriz honesta de cumplimiento del contrato rector](contracts/PRODUCT_STATUS.md)
- [Contrato de personal HISMINSA PHA-005](contracts/PHA-005.json)
- [Contrato de salud materna ENDES PHA-007](contracts/PHA-007.json)
- [Contrato de cruce ENDES PHA-008](contracts/PHA-008.json)
- [Auditoría de fuentes candidatas para capacidad y medicamentos PHA-010](contracts/PHA-010.json)
- [Auditoría de disponibilidad de medicamentos DIGEMID PHA-023](contracts/PHA-023.json)
- [Sonda acotada de accesibilidad MAP WCS PHA-028](contracts/PHA-028.json)
- [Comparación de productos MAP Explorer y Accessibility PHA-031](contracts/PHA-031.json)
- [Auditoría nacional MAP Explorer PHA-034](contracts/PHA-034.json)
- [Validación WMS MAP Explorer PHA-035](contracts/PHA-035.json)
- [Capa de accesibilidad MAP Explorer PHA-036](contracts/PHA-036.json)
- [Exportación de mapa con fuentes PHA-037](contracts/PHA-037.json)
- [Auditoría del tablero jurisdiccional REUNIS PHA-024](contracts/PHA-024.json)
- [Auditoría del tablero EESS >80% PHA-025](contracts/PHA-025.json)
- [Auditoría del reporte de camas REUNIS PHA-026](contracts/PHA-026.json)
- [Sonda de recurso histórico SUSALUD F500.2 PHA-022](contracts/PHA-022.json)
- [Candidato de auditoría de inversión pública MEF PHA-009](contracts/PHA-009.json)
- [Método, fuentes y límites](docs/METODO.md)
- Recibos: [PHA-004](docs/EXECUTION_RECEIPT_PHA-004.md), [PHA-005](docs/EXECUTION_RECEIPT_PHA-005.md), [PHA-006](docs/EXECUTION_RECEIPT_PHA-006.md) y [PHA-007](docs/EXECUTION_RECEIPT_PHA-007.md) y [PHA-008](docs/EXECUTION_RECEIPT_PHA-008.md) y [PHA-010](docs/EXECUTION_RECEIPT_PHA-010.md)
- [Demo histórica de 152 registros](demo.html), rotulada como ilustrativa y separada del registro oficial.

## Revisión visual PHA-040

Capturas de la entrada principal en [390 × 844](docs/evidence/PHA-040/mobile.png), [320 × 844](docs/evidence/PHA-040/mobile-320.png), [zoom equivalente al 200%](docs/evidence/PHA-040/mobile-zoom.png) y [escritorio 1440 × 900](docs/evidence/PHA-040/desktop.png). La tipografía Newsreader se sirve desde el repositorio; su licencia está en [assets/fonts/OFL.txt](assets/fonts/OFL.txt).

## Reproducir

```sh
python3 -m http.server 8000
node --test tests/*.mjs
python3 -m unittest discover -s tests -p 'test_*.py'
```

El workflow de datos descarga RENIPRESS desde su catálogo y valida candidatos. Para HISMINSA, Chrome descargó el ZIP enlazado desde REUNIS; el runner de GitHub recibió HTTP 403 al intentar descargarlo directamente. `scripts/refresh_personnel.py --source-file ...` reproduce la agregación a partir de ese archivo; Actions valida la fecha, los hashes, el cruce y el corte guardado. La actualización HISMINSA requiere volver a descargar el archivo desde la página oficial y revisar un PR. RENIPRESS se atribuye según la licencia indicada por su catálogo; el ZIP de HISMINSA no declara licencia explícita. La licencia del código no se extiende a esas fuentes.

Recibo de contrato y verificación: [PHA-040](docs/EXECUTION_RECEIPT_PHA-040.md).
