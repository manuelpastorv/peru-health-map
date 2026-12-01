# Método y límites de Salud Abierta Perú

## Tres clases de evidencia

1. **Contexto publicado:** OCDE 2025, necesidades sanitarias insatisfechas declaradas en ENAHO. Rural 37%, urbano 30%, Puno aproximadamente 40%, Lima Metropolitana 23,3%. No es un dato de noviembre de 2026 ni una estimación de acceso geográfico. [Capítulo de accesibilidad](https://www.oecd.org/es/publications/estudios-de-la-ocde-sobre-los-sistemas-de-salud-peru-2025_262a739e-es/full-report/access-and-quality-of-care-in-peru-s-healthcare-system_2304ea07.html).
2. **Registro oficial:** catálogo RENIPRESS SUSALUD, licencia ODC Attribution; el archivo debe descargarse y pasar controles antes de publicarse. Se conservan ID, territorio, clasificación, institución, categoría, estado, dirección, horario institucional y coordenadas. No se publica teléfono de origen ambiguo, imágenes, nombres de personas ni datos de pacientes. Conteo de registros no implica oferta activa; coordenadas válidas por rango no certifican ubicación precisa. No se deduce seguro ni servicios especializados de la categoría.
3. **Escenarios:** supuestos explícitos de usuario, sin valores predeterminados. Población elegible común, cobertura base, cupos, utilización y costo incrementales anuales. Cupos usados por personas únicas de la brecha, sin desplazamiento. No se modela distribución espacial ni efecto causal. Sensibilidad de utilización ±10 puntos; comparar con costos y datos de campo antes de decidir.

## Puerta de publicación

El script descarga únicamente HTTPS desde datosabiertos.gob.pe, admite CSV UTF-8/Windows-1252, resuelve alias explícitos de columnas, rechaza esquema ambiguo, identificadores duplicados, ubicaciones territoriales vacías, cortes menores de 1000 registros o menos de 25 departamentos distintos. Conserva registros sin coordenadas con null. La regla de tamaño es un control de plausibilidad, no demuestra exhaustividad. El artefacto incluye SHA-256 del archivo original y recuentos, fecha y atribución. Revisar completitud, anomalías, cambios de esquema y fecha antes de aceptar por PR.

Los censos INEI 2025, REUNIS, MEF y AccessMod son fuentes/metodologías candidatas; no se presentan métricas no integradas. Prioridades posteriores: población con UBIGEO validado; malla poblacional, rutas y tiempos de referencia; cartera de servicios y capacidad; evaluación por expertos sanitarios. La IA analítica sin backend ni claves no se habilita hasta disponer de un motor verificable y un mecanismo seguro. No se simula un asistente con respuestas inventadas.

## Operación

GitHub Pages sirve archivos estáticos bajo /peru-health-map/. Ninguna clave en navegador. El mapa opcional solicita recursos de OpenStreetMap/Leaflet. Los cálculos y los datos ingresados en el laboratorio permanecen en el navegador; las descargas son locales. La demo histórica se mantiene aislada. El portal no es un servicio oficial ni sustituye atención médica. 

## PHA-002: mapa primero
La página raíz y #atlas muestran el mapa interactivo sin clic adicional. La capa ilustrativa se muestra solo si no hay corte oficial aceptado, con etiqueta persistente, sin exportación de datos de muestra ni enlaces de atención desde puntos. En la adquisición se permite exclusivamente excluir filas con número incorrecto de columnas, hasta 25 y 0,1% del corte, registrando ordinal y razón; el portal lo identifica como corte parcial. No se corrigen campos a ojo ni se permite ambigüedad de esquema, duplicados o cobertura territorial incompleta. El candidato se revisa en rama aislada. Los conteos de puntos no miden cobertura.

Intento PHA-002 inicial: [adquisición 46563021490](https://github.com/manuelpastorv/peru-health-map/actions/runs/46563021490) rechazó el último corte por identidad o territorio vacío en fila 6105; no se altera esa regla. Se prueba un corte histórico explícito anterior, sin presentarlo como vigente. [CI 46563021499](https://github.com/manuelpastorv/peru-health-map/actions/runs/46563021499) determinístico verde, navegador bloqueado por peer dependency incompatible de markercluster 1.4.1; se fija 1.5.3 y se mantienen pruebas.

Segundo intento de adquisición PHA-002: [46563130810](https://github.com/manuelpastorv/peru-health-map/actions/runs/46563130810) rechazó también el corte anterior por identidad o territorio vacío en fila 6105. [CI 46563130912](https://github.com/manuelpastorv/peru-health-map/actions/runs/46563130912) verde en ambos jobs con Leaflet 1.9.4 y markercluster 1.5.3. Último intento histórico solo en rama aislada; las adquisiciones mensuales en main conservan por defecto el corte más reciente.


## PHA-003: el mapa como experiencia principal
La interfaz presenta las diez capacidades objetivo, pero solo permite explorar la oferta sanitaria con un corte válido; si no, señala de forma persistente que la muestra local es histórica e ilustrativa. Accesibilidad, personal, infraestructura, salud materno-infantil, anemia, medicamentos, vulnerabilidad e inversión permanecen deshabilitados hasta que sus fuentes y métodos se documenten, armonicen por geografía y periodo y puedan reproducirse. El cruce entre capas y la evolución histórica siguen bloqueados hasta contar con capas compatibles. El simulador hipotético se abre desde el panel del mapa y utiliza únicamente los supuestos ingresados por la persona; no se combina con datos territoriales no validados. La ficha territorial describe registros, fuente y fecha; no calcula acceso, cobertura, necesidad ni causalidad.


## PHA-004: primer corte oficial integrado

El CSV oficial descargado desde el catálogo SUSALUD para el 30 de noviembre de 2026 contiene 36.388 filas de origen. La validación conserva 36.387 registros con código IPRESS y departamento, provincia y distrito; una fila con número de columnas inconsistente se registra en cuarentena y no se incorpora. El corte cubre los 25 departamentos. Si un establecimiento tiene código y territorio pero el nombre oficial viene vacío, se conserva el registro con la etiqueta explícita `IPRESS sin nombre publicado (código)`; el artefacto cuenta estas etiquetas generadas para que no se confundan con valores del origen. Se omiten teléfonos e imágenes.

Las coordenadas ausentes o fuera de rango permanecen como null; en el corte revisado 23.189 de 36.387 registros tienen coordenadas dentro del rango geográfico del Perú. Esto no certifica precisión posicional ni cobertura de servicios. Los 13.198 registros restantes permanecen disponibles en la búsqueda y tabla territorial, sin marcador geográfico. El pipeline conserva fecha del corte, URL de descarga, SHA-256, mapa de columnas, filas en cuarentena y conteos de georreferencia. Un corte candidato solo se publica tras CI y revisión de PR.


## PHA-005 · Personal reportado en consulta externa

- Publicador y origen: [MINSA · REUNIS](https://www.minsa.gob.pe/reunis/?op=3&niv=9&tbl=2), archivo descargable vinculado desde “Profesionales en Consulta Externa”. El tablero atribuye los datos al Sistema Consulta Externa HISMINSA-Integración y muestra actualización del 3 de noviembre de 2026.
- [Descarga oficial observada](https://files.minsa.gob.pe/s/d5qo7bx7rEE5HLD/download). El ZIP descargado en la validación local pesó 30.789.761 bytes; SHA-256 `0f8ff4f58003bc5d96a1b2154dfe68a09a80e69f651c0a16e601a815e1a670e9`. El CSV contiene 230.067 filas, suma 474.649 reportes de profesionales y 9.426 códigos IPRESS distintos.
- Método: agregar `n_prof` por `cod_ipress` y profesión; enlazar con RENIPRESS al quitar ceros iniciales del código para comparar identidad. La geografía, nombre, categoría y coordenadas provienen únicamente de RENIPRESS. Se agregan 9.408 IPRESS a 25 departamentos; 9.187 de ellas tienen coordenada válida. El cruce cubre 229.865 de 230.067 filas (99,9122%). 18 códigos/202 filas quedan documentados como no enlazados, sin punto ni territorio inferido.
- Se omiten del artefacto público los campos de edad, sexo, contrato, red, microred y el nombre de establecimiento de la trama HISMINSA; se muestran conteos agregados por IPRESS/profesión, evitando dimensiones pequeñas que puedan facilitar reidentificación.
- La capa significa exclusivamente “personal que la fuente MINSA reporta brindando atención en consulta externa”. No es el total de trabajadores, vacantes, disponibilidad por turno, capacidad efectiva ni suficiencia frente a población. Una IPRESS sin fila no se interpreta como cero personal.
- Hay un solo corte (03/11/2026). No se ofrece evolución histórica ni razón por población. El filtro por profesión y territorio cambia el conjunto del mapa, la ficha y el CSV; el tamaño de círculo representa el conteo reportado con escala de raíz cuadrada, no una brecha.
- La página de descarga y el ZIP no declaran licencia de reutilización explícita. El portal mantiene atribución y enlaza al origen, y muestra esta limitación. La atribución no debe confundirse con una licencia abierta confirmada; retirar o impugnar el origen exige desactivar la capa y revisar el uso.


## PHA-012: auditoría de accesibilidad geográfica

Se revisó el manual rural de ENAPRES 2024 y su catálogo documental. En el documento consultado no se identificó una variable de tiempo hasta el establecimiento de salud más cercano que permita construir un mapa nacional de minutos. El catálogo ENAPRES 2025 confirma disponibilidad de una encuesta y sus archivos, pero no acredita que contenga esa variable ni su dominio estadístico. La red vial nacional MTC 2022–2026-I aporta geometría y atributos viales; no basta para estimar viajes a IPRESS sin red local apta, puntos de origen poblacional, destinos y parámetros explícitos de modo y velocidad. La capa queda apagada. No se calculará tiempo desde distancia euclidiana ni se trasladarán promedios departamentales a distritos.



## PHA-028 a PHA-031 · candidato MAP de accesibilidad

El catálogo oficial CSW de MAP describe los modos a pie y motorizado como tiempos estimados en minutos al hospital o clínica geolocalizados más cercanos, con instalaciones recopiladas a mediados de 2019. El modo a pie aplica supuestos de velocidad (5 km/h en vías y 1 km/h sobre agua); el modo motorizado usa velocidades óptimas asignadas por tipo de superficie. DescribeCoverage del servicio WCS Accessibility no incluye año, título, unidades de tiempo ni licencia y asigna al campo genérico GRAY_INDEX la unidad W.m-2.Sr-1, incompatible con el significado del catálogo. El CSW nombra recursos Explorer y capas WMS distintas, pero no el CoverageId Accessibility exacto. Dos teselas pequeñas por modo fueron procesadas en memoria: CRS EPSG:4326, 120×120 celdas, grilla 1/120°, NoData -9999 y todos los valores finitos/no negativos. La forma de los archivos no resuelve la discrepancia semántica, identidad de origen ni términos de uso. La capa sigue apagada; no se publican valores ni se calcula un promedio poblacional. PHA-031 buscará una cobertura Explorer WCS exacta y comparará dos áreas distantes antes de decidir si hay evidencia adicional de identidad.

## PHA-014: mapa de selección provincial y distrital

El servicio SERFOR/INEI expone tres capas separadas: departamento (0), provincia (1) y distrito (2), con códigos `IDPROV` / `IDDIST`. Al elegir provincia o distrito en las capas de oferta y personal, Peru Health Map deriva el UBIGEO de seis dígitos de los registros seleccionados, consulta solo el polígono solicitado y acepta exclusivamente los polígonos cuyo código coincide exactamente. Si el código no está presente o no coincide, el producto informa que el límite no está disponible y no intenta asociar por nombre. El mapa muestra el borde con relleno transparente y la nota “geometría censal referencial 2024”; los límites no son legales. Los indicadores ENDES/MEF permanecen a escala departamental.

Fuente: [SERFOR/INEI — Límites censales referenciales 2024](https://geo.serfor.gob.pe/geoservicios/rest/services/Visor/Limites_Politicos_Administrativos/MapServer).