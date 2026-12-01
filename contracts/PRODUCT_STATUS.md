# Estado del contrato rector · Peru Health Map

Estado a 2026-12-01. Este archivo distingue funciones desplegadas, datos candidatos y capacidades que siguen bloqueadas. Una tarjeta visible no cuenta como capa funcional.

## Resultado honesto

Los gates de aceptación G1–G6 del bundle final, incluido PHA-026, están cerrados en CI run `46622892168` (2026-12-01). El North Star de diez capas sigue parcial porque algunas fuentes/metodologías no pasan los criterios de activación. El cierre de datos objetivo de diez capas sigue parcial porque varias fuentes/metodologías no superan los criterios de activación. Están integradas la oferta RENIPRESS, el personal reportado por HISMINSA en consulta externa, una capa ENDES departamental de anemia infantil y tres indicadores maternos ENDES, todos con serie 2021–2025. ENDES no aporta resolución provincial/distrital para estos estimadores. El simulador continúa usando supuestos ingresados por la persona. El cruce ENDES anemia × salud materna ya está disponible a nivel departamental mediante medianas descriptivas. La accesibilidad tiene una visualización raster oficial de tiempos modelados MAP Explorer, pero no análisis de tiempos actuales, promedios distritales ni acceso ponderado por población. La capacidad operativa actual y la disponibilidad de medicamentos siguen bloqueadas. PHA-038 incorpora una serie histórica INEI de camas registradas por departamento (2012–2022), que no demuestra capacidad actual ni por establecimiento. La inversión pública tiene una capa departamental MEF separada, sin cruce con necesidades.

## Diez capas objetivo

| # | Capacidad | Estado | Alcance actual y criterio pendiente |
|---|---|---|---|
| 01 | Oferta sanitaria | Funcional | RENIPRESS 2026-11-30, 36.387 registros aceptados; 23.189 con coordenadas dentro del rango. Registro no prueba operación ni servicios disponibles. |
| 02 | Accesibilidad geográfica | Funcional como visualización raster MAP Explorer; estadísticas territoriales pendientes | WMS oficial, selector a pie/motorizado y leyenda MAP. Modelo de minutos nominal 2019, localizaciones de hospitales/clínicas recopiladas en 2019, no viajes observados ni operación actual. PHA-034: EPSG:4326, 1/120°, 99,9623% de centros de píxel válidos dentro de los 25 departamentos en ambos modos; 576 NoData por modo. PHA-035: GetMap y leyenda validados. PHA-031 halló coincidencia exacta con Accessibility solo en dos ventanas; ese servicio queda apagado porque su unidad WCS contradice metadatos. No hay promedio poblacional ni estadística distrital. Se descarga ficha HTML imprimible con mapa WMS, leyenda, fuentes y límites; requiere conexión para cargar el raster. MAP declara CC BY 3.0; UI atribuye MAP y Weiss et al. (2020). |
| 03 | Recursos humanos | Parcial funcional | HISMINSA: personal reportado para consulta externa, agregado por IPRESS/profesión; corte 2026-11-03, 25 departamentos y 99,9122% de filas enlazadas. No representa brecha ni cobertura total. Falta denominador poblacional/estándares y una serie temporal. |
| 04 | Capacidad sanitaria | Parcial: serie histórica departamental; capacidad operativa actual bloqueada | PHA-038 auditó 25 departamentos × 11 años: 275/275 valores conciliados con el PDF y 11/11 sumas nacionales exactas. Capa de camas hospitalarias registradas INEI, 2012–2022, con UBIGEO departamental, selector histórico y descarga reproducible; no es nivel IPRESS ni mide camas dotadas, disponibles, ocupadas u operativas. PR #79 añade verificación exacta de GitHub Pages tras publicar.  PHA-020: ficha V.2 redirigió a búsqueda genérica y `package_show` no devolvió recursos (run `46609551241`). PHA-021: `package_search` redirigió a 404 (run `46611629701`). PHA-022: la página archivada respondió 200, pero la sonda seleccionó un PDF institucional del pie de página por un error de filtro; no obtuvo datos F500.2 (run `46613337056`, artifact `15468707725`). La sonda y el inspector ya fueron corregidos, pero el presupuesto de esa ruta quedó agotado y no se repetirá. No se descargó un archivo de observaciones en ninguna ruta. La ficha declara ODbL y enlaza diccionario/definiciones; esas categorías no prueban capacidad actual. Mantener apagada. |
| 05 | Salud materno-infantil | Parcial funcional | ENDES 2025: primer control prenatal en el primer trimestre (cuadro 32A), seis o más controles (33A) y parto institucional (27A), con series 2021–2025 por departamento/dominio, IC95%, CV y n sin ponderar para 2025. Lima Metropolitana y Lima resto no se asignan al polígono único de Lima. Estimaciones de encuesta para último nacido vivo en cinco años; sin detalle de IPRESS, provincia o distrito. |
| 06 | Anemia y desnutrición | Parcial funcional | ENDES 2025: anemia infantil de 6–35 meses (nueva directriz OMS 2024 / RM 251-2024-MINSA) y desnutrición crónica en menores de 5 años (patrón OMS), ambas con serie departamental 2021–2025. La desnutrición conserva IC95%, CV, n sin ponderar y marcas referenciales publicadas; Lima Metropolitana y Lima resto siguen separados. Ninguna de las series permite estimaciones por provincia o distrito. El conjunto administrativo de GORE Apurímac describe casos, tratamiento y recuperación por distrito de atención, no prevalencia por residencia. |
| 07 | Disponibilidad de medicamentos | Bloqueada; auditorías PHA-010/PHA-019/PHA-023/PHA-024/PHA-025/PHA-024 | REUNIS/MINSA enlaza tableros Power BI; PHA-019 no conservó estado suficiente para probar descarga. PHA-023 confirmó que el informe mensual DIGEMID de 12 meses por DISA/DIRESA/GERESA está indexado, pero el runner recibió HTTP 403 antes de resolver archivos (run `46614992734`). PHA-024 abrió el tablero jurisdiccional REUNIS (HTTP 200), pero no encontró exportación resumida (run `46616137196`). Ninguna ruta obtuvo filas, corte, denominador, cobertura o UBIGEO; CENARES 2024 describe distribución, no stock. Capa apagada. |
| 08 | Vulnerabilidad poblacional | Bloqueada; auditoría PHA-015 y adquisición censal PHA-017 agotadas | INEI 2018: anexo oficial descargado y hash registrado; 1.873 códigos UBIGEO coinciden exactamente con un servicio con 1.874 polígonos. No coinciden el código restante (`150906`) ni los conteos de clases cartográficas frente a resultados publicados por INEI; el campo `promedio` no tiene definición verificada y no se encontró licencia explícita de redistribución. PHA-017 agotó sus tres intentos de exportación oficial del Censo 2025 sin obtener un libro. Una cuarta corrida se disparó accidentalmente por una condición de workflow demasiado amplia; volvió a recibir HTTP 500 con bloqueo del runner. La condición se acotó a su rama exacta y el desvío queda registrado en `contracts/PHA-017.json`; no se repetirán consultas. No se activa la proporción de población sin seguro. No se habilita ni redistribuye esta capa. Pobreza monetaria es contexto socioeconómico de 2018, no indicador sanitario ni diagnóstico individual. |
| 09 | Inversión pública | Funcional y verificada en Pages; alcance departamental | MEF, función exacta SALUD, corte 2026, agregado por prefijo UBIGEO 01–25; 7.883/7.888 filas asignables. Muestra conteo, PIM y devengado. Verificación de bytes publicados y smoke desktop/móvil en run `46590121025`. Sin cruce con ENDES 2025 ni inferencia de beneficiarios/impacto. El diccionario enlazado devuelve 404; UI/CSV lo revelan. |
| 10 | Simulación de intervención | Hipotética | Formulario de supuestos ingresados por usuario. No calcula impacto geográfico, priorización observada, efectos causales ni recomendaciones oficiales. |

## PHA-031–PHA-036 · accesibilidad raster MAP Explorer

El producto público usa las capas WMS Explorer exactas validadas en CSW/WCS y no las coberturas Accessibility. PHA-031 comparó los modos a pie y motorizado en una ventana de Lima y otra amazónica: 14.400/14.400 celdas por ventana coincidieron exactamente; esto no se presenta como equivalencia global. Los DescribeCoverage Explorer identifican los datos como minutos estimados. PHA-034 consultó una sola cobertura nacional por modo (bbox -81.5,-18.5,-68.5,0.1) en grilla EPSG:4326 de 1/120°, y aplicó los polígonos referenciales de los 25 departamentos en memoria: 1.527.700 de 1.528.276 centros interiores fueron válidos (99,9623%); hubo 576 NoData por modo, cero valores negativos y percentiles en el artifact 15497395485. Hashes de respuestas: walking 8c2901ae3afa08a2b96ea81d35c0a94934c86e5f46d3337372e1bda82bd68a58; motorized d9e1a07e7c249f29b647d5052ea71b59ba7f1bf8267b7840c5dd8db3e64c3625. PHA-035 validó estilo RASTER_2020_Travel_Times, imágenes GetMap 256×256 y leyenda MAP 56×182 para ambos modos (run 46667644839, artifact 15499545863). La política oficial de MAP aplica CC BY 3.0 a sus mapas; la interfaz atribuye a MAP y Weiss et al. (2020). El mapa es global pero queda limitado al bbox nacional de Perú. El contorno seleccionado se obtiene por UBIGEO del servicio SERFOR/INEI; la capa no calcula valores agregados por distrito, promedios por población ni una serie histórica. Accessibility WCS permanece desactivado: su ficha declara unidad incompatible, y la igualdad de dos ventanas no prueba equivalencia nacional. PHA-037 añade ficha HTML descargable e imprimible con imagen WMS, leyenda, fuentes y límites; la imagen requiere conexión al servicio oficial. Smoke público desktop/móvil y comparación de assets pasan en Pages run 46676445050.

## PHA-014 · Navegación territorial

El visor de SERFOR/INEI ofrece capas separadas para departamentos, provincias y distritos y expone códigos UBIGEO. La capa de oferta/personal solicita solo la unidad seleccionada, verifica coincidencia exacta de UBIGEO antes de dibujar y ajusta el mapa al territorio. No hace geocodificación por nombre ni une límites de forma aproximada. La geometría está rotulada como censal referencial 2024 y no como límite legal. PR #31 está integrada en commit `2f3a61361a1e438e4abd17ce6d34a17afbc7e452`; acceptance local `46594507866` y verificación de archivos Pages exactos + smoke público desktop/móvil `46594507821` pasaron. ENDES y MEF siguen agregados al departamento.

## PHA-027 · Selector territorial independiente

El selector nacional usa un catálogo de 1.892 códigos y nombres distritales sin depender de filas RENIPRESS. El conjunto de códigos coincide exactamente con el catálogo distrital INEI descargado para la reconciliación; SERFOR expone los límites geométricos bajo demanda. No se distribuyen geometrías ni valores de población desde este contrato. La capa de oferta/personas solicita geometría por coincidencia exacta de UBIGEO incluso cuando no hay registros de IPRESS. Ese estado comunica “sin registros coincidentes en el corte” y no “sin atención”.

La carga MEF ya no altera el selector territorial. La vista inicial conserva Perú completo; solo cambia el ámbito cuando la persona selecciona un territorio. Comprobación de navegador real en desktop y móvil sobre Pages, incluida selección de distrito y límite SERFOR: acceptance `46654010617`, Pages `46654007328`, smoke público `46654010693`. El cotejo del catálogo se conserva en el artifact de Actions `15488102531` (run `46648379656`).

## PHA-015 · Auditoría de vulnerabilidad distrital

Se descargó el anexo estadístico oficial del Mapa de Pobreza Monetaria Provincial y Distrital 2018 (553.923 bytes; SHA-256 `fcc465d75abe7f7e20107d67fc3a947d606e2176d0c00fecb02ceafcca913f00`). En el cruce por código exacto, 1.873 UBIGEO del anexo coinciden con el servicio cartográfico IDEP; este informa 1.874 polígonos y contiene un código adicional (`150906`). Cuatro campos comparados (población proyectada 2020, límites inferior/superior del IC95% y grupo robusto) no muestran discrepancias en los 1.873 códigos coincidentes.

No se habilita la capa: el código adicional no queda reconciliado; los conteos por clase del servicio (117/597/718/299/143) difieren de los publicados por INEI (116/597/715/299/143); el significado de `promedio` no se verificó como estimación puntual y no se identificó una licencia explícita de redistribución. No se resuelven estas diferencias pintando por nombre, calculando el punto medio del intervalo ni copiando las clases del servicio.

Fuentes: [publicación oficial y anexo](https://www.gob.pe/institucion/inei/informes-publicaciones/3204872-mapa-de-pobreza-provincial-y-distrital-2018), [metodología INEI](https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Libro.pdf), [servicio cartográfico consultado](https://www.idep.gob.pe/geoportal/rest/services/INSTITUCIONALES/MAPA_POBREZA/MapServer/0). La adquisición se automatizó desde Actions porque el entorno local no resuelve la descarga externa. Por un cambio del flujo de artifact se disparó una cuarta adquisición automática tras el límite de tres; el desvío queda asentado en el contrato PHA-015 y no se repetirá esta unidad.

## PHA-012 · Auditoría de accesibilidad

La ficha oficial consultada para ENAPRES 2024 incluye cuestionario y manuales urbano/rural. La búsqueda del manual rural no identificó una variable de tiempo al establecimiento de salud más cercano apta para generar una capa nacional. Esto no prueba que toda encuesta peruana carezca de preguntas de traslado: delimita esta fuente y este corte. ENAPRES 2025 confirma una encuesta y descarga pública, pero el catálogo no acredita una variable de recorrido sanitario. MTC publica la red vial nacional y atributos de la vía; ese insumo por sí solo no entrega tiempo puerta-a-puerta, acceso fuera de la red nacional ni población de origen. Se conserva como candidato, sin producir minutos estimados.

Fuentes auditadas: [manual rural ENAPRES 2024](https://proyectos.inei.gob.pe/iinei/srienaho/Descarga/DocumentosMetodologicos/2024-18/24_Manual_01B_Rural.pdf), [ficha ENAPRES 2025](https://www.datosabiertos.gob.pe/dataset/encuesta-nacional-de-programas-presupuestales-enapres-2025-instituto-nacional-de-estad%C3%ADstica), [red vial nacional MTC 2022–2026-I](https://www.datosabiertos.gob.pe/dataset/red-vial-nacional-del-sistema-nacional-de-carreteras-2022-2026-i-semestre-ministerio-de).

## Requisitos transversales

- **Mapa territorial:** las capas de oferta y personal permiten seleccionar territorio y, cuando el UBIGEO del registro coincide con el servicio de límites censales referenciales 2024, dibujan el polígono de provincia o distrito seleccionado. No se presentan esos límites como legalmente vigentes; los indicadores ENDES y MEF siguen con sus escalas documentadas.
- **Búsqueda territorial y establecimiento:** departamento, provincia y distrito se eligen desde un catálogo independiente de los registros sanitarios; una selección vacía abre Perú completo. RENIPRESS y HISMINSA acompañan el territorio y reportan con claridad cuando no hay registros coincidentes.
- **Fuentes y método:** visibles para capas desplegadas. ENDES indica la nueva directriz OMS 2024 / RM 251-2024-MINSA, escala departamental y precisión muestral; límites censales son referenciales. Cada capa adicional requiere ficha, corte, cobertura, diccionario y limitaciones. Para PHA-010 se registran fuentes oficiales de camas y medicamentos; no se activan por estar disponibles solo en un tablero o porque el catálogo haya cambiado.
- **Cruce territorial:** PHA-008 habilita un cruce de anemia ENDES × indicador materno por el código departamental compartido y el mismo año (24 unidades territoriales (23 departamentos y Callao)). Medianas simples y cuatro grupos descriptivos recalculados por indicador/año; Lima Metropolitana y Lima resto excluidos de la geometría y total Perú excluido. No es un cruce de seis dígitos UBIGEO ni enlaza ENDES con IPRESS/oferta.
- **Historia:** parcial. La selección 2021–2025 actualiza las capas ENDES de anemia, salud materna y el cruce bivariado; el periodo y la variable cambian mapa, ficha, grupos y CSV. No existe un selector global para capas incompatibles; HISMINSA mantiene un único corte. No concatenar periodos con definiciones distintas.
- **Exportación:** CSV para establecimientos, personal, anemia ENDES, salud materna ENDES y cruce bivariado, con procedencia, puntos medianos y limitaciones. La vista de mapa se descarga como SVG con leyenda, corte, fuente/hash y límites; falta validación de usabilidad con usuarios.
- **Umbral de 30 segundos, móviles y accesibilidad:** pruebas de navegador cubren el flujo técnico, no sustituyen un estudio con usuarios ni validación móvil/tecnologías de asistencia.
- **Infraestructura:** GitHub Pages y GitHub Actions; no backend ni claves.

## Puertas para habilitar otras capas

1. Descargar o consultar fuente primaria y conservar URL, fecha, hash, licencia y diccionario.
2. Validar denominadores, cobertura geográfica, fechas, categorías, valores nulos y granularidad contra RENIPRESS/UBIGEO oficial.
3. Documentar qué afirma el indicador y qué no; impedir ceros imputados y coberturas implícitas.
4. Probar transformaciones, cálculos y flujos de navegador con datos reales; fallar cerrado ante cambios de esquema.
5. Publicar por rama y PR solo si todos los controles y la comprobación independiente de Pages pasan.

PHA-008 quedó completada y verificada sobre GitHub Pages en el run de aceptación `46583110584` y el smoke publicado `46583110566`. PHA-009 está integrada en main y verificada en producción con comparación de archivos publicados y smoke público desktop/móvil (run `46590121025`); su capa departamental MEF permanece separada de ENDES por diferencia de año. El recurso distrital de Apurímac solo pasa a integración cuando el CSV y su diccionario se descarguen y validen reproduciblemente.

## PHA-018 · Desnutrición crónica ENDES

La capa infantil incorpora el Cuadro 04A de ENDES 2025 (menores de cinco años, patrón OMS), 27 dominios con cinco estimaciones anuales y precisión publicada para 2025. Los valores entre paréntesis se conservan como `referential_years`, pues el INEI los califica referenciales cuando el CV supera 15%. La selección comparte mapa, periodo, ficha y CSV con anemia. El PDF oficial se descargó en Actions con HTTP 200 (34.650.235 bytes; SHA-256 `d3c9220633b8e0b712f6f490ac2e7b58b0ee15fdb530c15bf81a63a75b3a867b`, run `46605775404`). Aceptación funcional y publicada completada: PR #45 integró la capa; PR #46 añadió prueba exacta del JSON desplegado y smoke público de selector, estimación nacional 2025 (12,1%) y CSV. Despliegue Pages `46607649077` y verificación pública `46607652186` pasaron. No se habilita detalle subdepartamental.


## PHA-019 · Auditoría de exportación REUNIS

La sonda pública del tablero de medicamentos se ejecutó dos veces (Actions `46607970837` y `46608010154`) por falta de acotación del trigger durante la preparación de la rama, aunque PHA-019 permitía una. La primera ejecución terminó con fallo posterior a la sonda por el artefacto RENIPRESS que no aplicaba; la segunda terminó en éxito, pero las revisiones de workflow aún no tenían configurada la carga del JSON/captura de la sonda. Por ello no se conserva evidencia suficiente para afirmar exportación, corte, cobertura ni definición. Se registró el desvío; la sonda quedó limitada a un SHA y no se repetirán consultas. La capa de medicamentos sigue apagada.


## PHA-020 · Auditoría de SUSALUD F500.2 V.2

Se confirmó en el índice oficial la ficha V.2, la licencia ODbL y la disponibilidad declarada de definiciones/diccionario, pero la navegación Chromium de la ficha redirigió a `/search/type/dataset`; el endpoint `package_show` respondió 200 JSON sin recursos utilizables. No hubo descarga del registro. La inspección del artefacto (run `46610132891`) confirmó `no-source-file-downloaded`. La capa de capacidad permanece bloqueada, sin inferir fechas ni cobertura de la modificación del catálogo.


## PHA-021 · Búsqueda de paquete SUSALUD

La segunda ruta consultó `package_search` para resolver el nombre canónico de F500.2 V.2. El host oficial la redirigió a `/F500.2?rows=100` y devolvió HTTP 404. La evidencia se conservó en el run `46611629701` y artifact `15469301331`; el resumen no contiene filas ni datos personales y confirma que no hubo archivo. PHA-020 y PHA-021 agotaron sus rutas; la capa de capacidad permanece apagada.


## PHA-022 · Recurso archivado SUSALUD F500.2

La única ejecución llegó a la página oficial con HTTP 200, pero el filtro de enlaces coincidió con el vínculo interno `#main-content` y acabó descargando un PDF ajeno a las camas (279.283 bytes, SHA-256 `e4f05757ebbfe7c853095f010d5cacadf08086be40369ce593898ea7c7f37201`). El primer inspector también tenía un defecto: leyó ese PDF como texto delimitado y produjo un conteo inválido de una columna. El error está asentado en `contracts/PHA-022.json`; el PDF no se conserva en el artefacto ni se interpreta como datos. Se corrigieron el filtro y la validación de formato. No se reconsulta esta página porque su presupuesto de una ejecución ya se consumió. PHA-020, PHA-021 y PHA-022 no obtuvieron observaciones; la capa sigue desactivada.


## PHA-023 · Reporte DIGEMID de disponibilidad de medicamentos

El índice oficial identifica un corte mensual de octubre de 2026 con análisis de 12 meses por DISA/DIRESA/GERESA e incluye almacenes especializados y farmacias institucionales. La ejecución acotada llegó al control Cloudflare del informe y recibió HTTP 403, sin acceder al listado de archivos. No hubo descarga, por lo que no se pudieron verificar periodo de observación, cobertura, denominador, licencia ni correspondencia con UBIGEO. La ruta exacta no se repetirá; el contrato PHA-023 y su artifact guardan la evidencia del bloqueo. La capa continúa desactivada.


## PHA-024 · Tablero jurisdiccional REUNIS

El tablero público distinto del reporte por establecimiento cargó con HTTP 200; la sonda detectó contenido relacionado con disponibilidad y jurisdicciones, pero no un control de exportación resumida. No obtuvo tabla, archivo, corte, denominador, cobertura ni valores por jurisdicción. El artifact `15469759591` conserva solo metadatos de pantalla, sin filas. La ruta de una ejecución quedó agotada y no se repetirá. La capa de medicamentos permanece apagada.


## Cierre de transparencia en Fuentes

El panel Fuentes informa ahora el resultado verificable de PHA-019, PHA-020, PHA-021, PHA-022, PHA-023 y PHA-024 junto a las fuentes oficiales de medicamentos y camas. Muestra qué falló, qué no se obtuvo y por qué esas capas continúan desactivadas; no convierte auditorías fallidas en indicadores.


## Cierre de aceptación PHA-001

PHA-001 mide la experiencia y controles implementados; no convierte las diez capas objetivo en una promesa de que toda fuente ya existe. Resultado global de producto: **funcional con elegibilidad de datos parcial**. La oferta, personal reportado, indicadores ENDES, cruce departamental descriptivo, inversión MEF y simulador de supuestos están disponibles dentro del mapa. Accesibilidad está activa como raster MAP Explorer con exportación HTML imprimible; no ofrece estadísticas territoriales. Capacidad sanitaria, medicamentos y vulnerabilidad siguen bloqueados o parciales por brechas de fuente, reconciliación y derechos. No se simulan tiempos de viaje ni se infieren stock, operación o capacidad.

| Gate | Criterio ejecutable | Resultado de cierre |
|---|---|---|
| G1 | Portada responsive, navegación y mapa principal en navegador | PASS · CI run `46622892168` |
| G2 | RENIPRESS oficial, esquema, unicidad, procedencia, coordenadas y cobertura controlada | PASS · snapshot/pipeline RENIPRESS, CI run `46622892168`; 23.189/36.387 registros georreferenciados, cobertura explícita |
| G3 | Búsqueda territorial, clasificación, estado, conteos y exportaciones con fuente/fecha | PASS · CI run `46622892168` |
| G4 | ENDES materno-infantil con método y precisión, y simulación basada en supuestos ingresados | PASS · CI run `46622892168` |
| G5 | Sin PII, diagnósticos, claves ni backend; rutas históricas preservadas | PASS · diff final sin PII, diagnósticos, claves ni backend; CI run `46622892168` |
| G6 | Assets de main comparados byte por byte con la URL pública y smoke desktop/móvil | PASS · assets comparados byte por byte; smoke público desktop/móvil, CI run `46622892168` |

La prueba de publicación se ejecuta desde una rama basada en el main integrado. El verificador compara los archivos publicados que componen la experiencia con sus copias del repositorio y recorre la URL pública en Chromium en escritorio y móvil.


## PHA-025 · EESS con disponibilidad >80%

La ruta oficial REUNIS enlaza un tablero Power BI distinto de PHA-019 y PHA-024. La ejecución con Chromium recibió HTTP 200 y detectó términos de disponibilidad, ámbito jurisdiccional, EESS y umbral. La etiqueta accesible muestra un fragmento de indicador nacional para Oct-26 (79,67%; 6.925 EE.SS.), truncado antes de describir por completo qué mide y cuál es el universo. No apareció una opción de exportación resumida y no se obtuvo tabla territorial, periodo completo, denominador, cobertura o archivo. Como el reporte es de EESS que superan 80%, los omitidos no pueden interpretarse como baja disponibilidad. La corrida única está agotada; no se habilita la capa. Run `46619400241`, artifact `15471178706` (solo metadatos de pantalla).


## PHA-026 · Reporte REUNIS de disponibilidad de camas

La ruta directa de MINSA REUNIS respondió HTTP 403 de Cloudflare y redirigió a la página de bloqueo antes de renderizar el reporte. No hubo contenido de camas, controles, tabla ni archivo descargable. El artifact `15472318777` conserva únicamente metadatos de pantalla. La corrida única está agotada; no se repetirá esa URL. La capacidad permanece desactivada. La sonda inicialmente marcó un falso positivo en `exportControlVisible` porque buscaba la palabra “export” dentro de las claves JSON; se corrigió a posteriori sin volver a consultar la fuente. Run `46621751270`.
