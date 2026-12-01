# Estado del contrato rector · Peru Health Map

Estado a 2026-12-01. Este archivo distingue funciones desplegadas, datos candidatos y capacidades que siguen bloqueadas. Una tarjeta visible no cuenta como capa funcional.

## Resultado honesto

El contrato rector continúa **parcialmente implementado**. Están integradas la oferta RENIPRESS, el personal reportado por HISMINSA en consulta externa, una capa ENDES departamental de anemia infantil y tres indicadores maternos ENDES, todos con serie 2021–2025. ENDES no aporta resolución provincial/distrital para estos estimadores. El simulador continúa usando supuestos ingresados por la persona. El cruce ENDES anemia × salud materna ya está disponible a nivel departamental mediante medianas descriptivas. Aún no existen análisis confiables de accesibilidad geográfica, capacidad operativa ni disponibilidad de medicamentos. La inversión pública tiene una capa departamental MEF separada, sin cruce con necesidades.

## Diez capas objetivo

| # | Capacidad | Estado | Alcance actual y criterio pendiente |
|---|---|---|---|
| 01 | Oferta sanitaria | Funcional | RENIPRESS 2026-11-30, 36.387 registros aceptados; 23.189 con coordenadas dentro del rango. Registro no prueba operación ni servicios disponibles. |
| 02 | Accesibilidad geográfica | Bloqueada; auditoría PHA-012 | ENAPRES 2024 rural revisada: no se encontró un indicador publicado de tiempo a la IPRESS más cercana que permita mapear accesibilidad; la encuesta no reemplaza una red de viaje. MTC publica geometrías y atributos viales, pero falta integrar red local transitable, población georreferenciada, destinos asistenciales y reglas de modo/velocidad. No se estiman minutos desde distancia en línea recta. |
| 03 | Recursos humanos | Parcial funcional | HISMINSA: personal reportado para consulta externa, agregado por IPRESS/profesión; corte 2026-11-03, 25 departamentos y 99,9122% de filas enlazadas. No representa brecha ni cobertura total. Falta denominador poblacional/estándares y una serie temporal. |
| 04 | Capacidad sanitaria | Bloqueada; fuente candidata | SUSALUD publica F500.2 con camas disponibles/ocupadas e IPRESS, pero sus definiciones distinguen zonas COVID y no COVID. La página indica modificación 2026; falta descargar, medir cobertura actual y decidir un indicador de capacidad no pandémica. No confundir modificación de metadatos con fecha del dato. |
| 05 | Salud materno-infantil | Parcial funcional | ENDES 2025: primer control prenatal en el primer trimestre (cuadro 32A), seis o más controles (33A) y parto institucional (27A), con series 2021–2025 por departamento/dominio, IC95%, CV y n sin ponderar para 2025. Lima Metropolitana y Lima resto no se asignan al polígono único de Lima. Estimaciones de encuesta para último nacido vivo en cinco años; sin detalle de IPRESS, provincia o distrito. |
| 06 | Anemia y desnutrición | Parcial funcional | ENDES 2025: anemia infantil de 6–35 meses (nueva directriz OMS 2024 / RM 251-2024-MINSA) y desnutrición crónica en menores de 5 años (patrón OMS), ambas con serie departamental 2021–2025. La desnutrición conserva IC95%, CV, n sin ponderar y marcas referenciales publicadas; Lima Metropolitana y Lima resto siguen separados. Ninguna de las series permite estimaciones por provincia o distrito. El conjunto administrativo de GORE Apurímac describe casos, tratamiento y recuperación por distrito de atención, no prevalencia por residencia. |
| 07 | Disponibilidad de medicamentos | Bloqueada; tablero oficial encontrado | REUNIS/MINSA enlaza tableros Power BI de disponibilidad por IPRESS y ámbito jurisdiccional. No se validó un snapshot público reproducible, su fecha/cobertura ni descarga CSV; el CENARES hallado registra distribución de 2024, no stock actual. Mantener apagada hasta auditar endpoint/exportación y cumplimiento de reporte SISMED. |
| 08 | Vulnerabilidad poblacional | Bloqueada; auditoría PHA-015 y adquisición censal PHA-017 agotadas | INEI 2018: anexo oficial descargado y hash registrado; 1.873 códigos UBIGEO coinciden exactamente con un servicio con 1.874 polígonos. No coinciden el código restante (`150906`) ni los conteos de clases cartográficas frente a resultados publicados por INEI; el campo `promedio` no tiene definición verificada y no se encontró licencia explícita de redistribución. PHA-017 agotó sus tres intentos de exportación oficial del Censo 2025 sin obtener un libro. Una cuarta corrida se disparó accidentalmente por una condición de workflow demasiado amplia; volvió a recibir HTTP 500 con bloqueo del runner. La condición se acotó a su rama exacta y el desvío queda registrado en `contracts/PHA-017.json`; no se repetirán consultas. No se activa la proporción de población sin seguro. No se habilita ni redistribuye esta capa. Pobreza monetaria es contexto socioeconómico de 2018, no indicador sanitario ni diagnóstico individual. |
| 09 | Inversión pública | Funcional y verificada en Pages; alcance departamental | MEF, función exacta SALUD, corte 2026, agregado por prefijo UBIGEO 01–25; 7.883/7.888 filas asignables. Muestra conteo, PIM y devengado. Verificación de bytes publicados y smoke desktop/móvil en run `46590121025`. Sin cruce con ENDES 2025 ni inferencia de beneficiarios/impacto. El diccionario enlazado devuelve 404; UI/CSV lo revelan. |
| 10 | Simulación de intervención | Hipotética | Formulario de supuestos ingresados por usuario. No calcula impacto geográfico, priorización observada, efectos causales ni recomendaciones oficiales. |

## PHA-014 · Navegación territorial

El visor de SERFOR/INEI ofrece capas separadas para departamentos, provincias y distritos y expone códigos UBIGEO. La capa de oferta/personal solicita solo la unidad seleccionada, verifica coincidencia exacta de UBIGEO antes de dibujar y ajusta el mapa al territorio. No hace geocodificación por nombre ni une límites de forma aproximada. La geometría está rotulada como censal referencial 2024 y no como límite legal. PR #31 está integrada en commit `2f3a61361a1e438e4abd17ce6d34a17afbc7e452`; acceptance local `46594507866` y verificación de archivos Pages exactos + smoke público desktop/móvil `46594507821` pasaron. ENDES y MEF siguen agregados al departamento.

## PHA-015 · Auditoría de vulnerabilidad distrital

Se descargó el anexo estadístico oficial del Mapa de Pobreza Monetaria Provincial y Distrital 2018 (553.923 bytes; SHA-256 `fcc465d75abe7f7e20107d67fc3a947d606e2176d0c00fecb02ceafcca913f00`). En el cruce por código exacto, 1.873 UBIGEO del anexo coinciden con el servicio cartográfico IDEP; este informa 1.874 polígonos y contiene un código adicional (`150906`). Cuatro campos comparados (población proyectada 2020, límites inferior/superior del IC95% y grupo robusto) no muestran discrepancias en los 1.873 códigos coincidentes.

No se habilita la capa: el código adicional no queda reconciliado; los conteos por clase del servicio (117/597/718/299/143) difieren de los publicados por INEI (116/597/715/299/143); el significado de `promedio` no se verificó como estimación puntual y no se identificó una licencia explícita de redistribución. No se resuelven estas diferencias pintando por nombre, calculando el punto medio del intervalo ni copiando las clases del servicio.

Fuentes: [publicación oficial y anexo](https://www.gob.pe/institucion/inei/informes-publicaciones/3204872-mapa-de-pobreza-provincial-y-distrital-2018), [metodología INEI](https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Libro.pdf), [servicio cartográfico consultado](https://www.idep.gob.pe/geoportal/rest/services/INSTITUCIONALES/MAPA_POBREZA/MapServer/0). La adquisición se automatizó desde Actions porque el entorno local no resuelve la descarga externa. Por un cambio del flujo de artifact se disparó una cuarta adquisición automática tras el límite de tres; el desvío queda asentado en el contrato PHA-015 y no se repetirá esta unidad.

## PHA-012 · Auditoría de accesibilidad

La ficha oficial consultada para ENAPRES 2024 incluye cuestionario y manuales urbano/rural. La búsqueda del manual rural no identificó una variable de tiempo al establecimiento de salud más cercano apta para generar una capa nacional. Esto no prueba que toda encuesta peruana carezca de preguntas de traslado: delimita esta fuente y este corte. ENAPRES 2025 confirma una encuesta y descarga pública, pero el catálogo no acredita una variable de recorrido sanitario. MTC publica la red vial nacional y atributos de la vía; ese insumo por sí solo no entrega tiempo puerta-a-puerta, acceso fuera de la red nacional ni población de origen. Se conserva como candidato, sin producir minutos estimados.

Fuentes auditadas: [manual rural ENAPRES 2024](https://proyectos.inei.gob.pe/iinei/srienaho/Descarga/DocumentosMetodologicos/2024-18/24_Manual_01B_Rural.pdf), [ficha ENAPRES 2025](https://www.datosabiertos.gob.pe/dataset/encuesta-nacional-de-programas-presupuestales-enapres-2025-instituto-nacional-de-estad%C3%ADstica), [red vial nacional MTC 2022–2026-I](https://www.datosabiertos.gob.pe/dataset/red-vial-nacional-del-sistema-nacional-de-carreteras-2022-2026-i-semestre-ministerio-de).

## Requisitos transversales

- **Mapa territorial:** las capas de oferta y personal permiten seleccionar territorio y, cuando el UBIGEO del registro coincide con el servicio de límites censales referenciales 2024, dibujan el polígono de provincia o distrito seleccionado. No se presentan esos límites como legalmente vigentes; los indicadores ENDES y MEF siguen con sus escalas documentadas.
- **Búsqueda territorial y establecimiento:** funcional para RENIPRESS; la capa HISMINSA acompaña filtros territoriales.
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

La capa infantil incorpora el Cuadro 04A de ENDES 2025 (menores de cinco años, patrón OMS), 27 dominios con cinco estimaciones anuales y precisión publicada para 2025. Los valores entre paréntesis se conservan como `referential_years`, pues el INEI los califica referenciales cuando el CV supera 15%. La selección comparte mapa, periodo, ficha y CSV con anemia. La descarga del PDF oficial y el hash de origen quedan como gate antes del cierre de PHA-018; no se habilita detalle subdepartamental.
