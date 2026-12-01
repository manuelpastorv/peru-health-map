# Estado del contrato rector · Peru Health Map

Estado a 2026-12-01. Este archivo distingue funciones desplegadas, datos candidatos y capacidades que siguen bloqueadas. Una tarjeta visible no cuenta como capa funcional.

## Resultado honesto

El contrato rector continúa **parcialmente implementado**. Están integradas la oferta RENIPRESS, el personal reportado por HISMINSA en consulta externa y una capa ENDES de prevalencia departamental de anemia infantil con serie 2021–2025. La serie solo habilita evolución para ese indicador y esa unidad territorial. El simulador continúa usando supuestos ingresados por la persona. Aún no existen análisis nacionales confiables de accesibilidad, suficiencia sanitaria, inversión vinculada a necesidad o cruces multicapas.

## Diez capas objetivo

| # | Capacidad | Estado | Alcance actual y criterio pendiente |
|---|---|---|---|
| 01 | Oferta sanitaria | Funcional | RENIPRESS 2026-11-30, 36.387 registros aceptados; 23.189 con coordenadas dentro del rango. Registro no prueba operación ni servicios disponibles. |
| 02 | Accesibilidad geográfica | Bloqueada | Falta red de rutas, modo/velocidad de viaje, población y método reproducible de tiempos. Distancia a línea recta no se presentará como tiempo de viaje. |
| 03 | Recursos humanos | Parcial funcional | HISMINSA: personal reportado para consulta externa, agregado por IPRESS/profesión; corte 2026-11-03, 25 departamentos y 99,9122% de filas enlazadas. No representa brecha ni cobertura total. Falta denominador poblacional/estándares y una serie temporal. |
| 04 | Capacidad sanitaria | Bloqueada | RENIPRESS ofrece categorías registrales, no camas/equipos/capacidad operativa armonizada. Falta una fuente vigente por IPRESS y un indicador comparable. |
| 05 | Salud materno-infantil | Bloqueada | [ENDES 2025 del INEI](https://www.datosabiertos.gob.pe/dataset/encuesta-demogr%C3%A1fica-y-de-salud-familiar-endes-2025-instituto-nacional-de-estad%C3%ADstica-e-5) declara inferencia anual hasta nivel departamental, no provincial/distrital. Deben conservarse diseño muestral, ponderadores e intervalos de confianza antes de mapear estimaciones. Aún no integrada. |
| 06 | Anemia y desnutrición | Bloqueada a escala nacional | ENDES permite series departamentales con ponderación y diseño complejo. El [conjunto administrativo de GORE Apurímac](https://www.datosabiertos.gob.pe/dataset/anemia-en-ni%C3%B1as-y-ni%C3%B1os-menores-de-36-meses-casos-tratamiento-y-recuperaci%C3%B3n-por-distrito) corresponde a casos, tratamiento y recuperación; el distrito es el del establecimiento donde se atiende el niño, no necesariamente su residencia. Es parcial, no prevalencia distrital ni nacional. Declara ODC-By, corte publicado en octubre de 2026, pero Chrome bloqueó la descarga CSV en esta ejecución; no se incorporan cifras sin archivo verificable. |
| 07 | Disponibilidad de medicamentos | Bloqueada | Sin serie reciente, verificable y territorialmente compatible de abastecimiento por IPRESS. Inventarios de farmacias o datos históricos de oxígeno no responden esa pregunta. |
| 08 | Vulnerabilidad poblacional | Bloqueada | Falta combinar variables INEI con unidades y fechas compatibles, sin tratar pobreza/ruralidad como diagnóstico individual. |
| 09 | Inversión pública | Bloqueada como capa territorial | [MEF publica presupuesto y ejecución por unidad ejecutora](https://www.datosabiertos.gob.pe/dataset/presupuesto-y-ejecuci%C3%B3n-de-gasto); antes de mapearlo hace falta identificar función/programa de salud y vincular cada gasto a territorio/beneficiario con método trazable. No se asignará gasto de una UE a cada distrito sin evidencia. |
| 10 | Simulación de intervención | Hipotética | Formulario de supuestos ingresados por usuario. No calcula impacto geográfico, priorización observada, efectos causales ni recomendaciones oficiales. |

## Requisitos transversales

- **Mapa principal:** cumplido como interfaz y capa de oferta, pero todavía no integra todas las capacidades del norte.
- **Búsqueda territorial y establecimiento:** funcional para RENIPRESS; la capa HISMINSA acompaña filtros territoriales.
- **Fuentes y método:** visibles para capas desplegadas. ENDES indica la nueva directriz OMS 2024 / RM 251-2024-MINSA, escala departamental y precisión muestral; límites censales son referenciales. Cada capa adicional requiere ficha, corte, cobertura, diccionario y limitaciones.
- **Cruce por UBIGEO:** no habilitado. Solo existe enlace IPRESS↔RENIPRESS para personal. ENDES se muestra en escala departamental, pero no se ha habilitado un cruce analítico por UBIGEO con oferta u otras necesidades.
- **Historia:** parcial. La selección 2021–2025 actualiza la capa ENDES de anemia departamental. No existe un selector global que cambie todas las capas; HISMINSA mantiene un único corte. No concatenar periodos con definiciones distintas.
- **Exportación:** CSV para establecimientos, personal y selección ENDES de anemia, con procedencia. Falta descargar el gráfico compuesto con sus fuentes en un único artefacto.
- **Umbral de 30 segundos, móviles y accesibilidad:** pruebas de navegador cubren el flujo técnico, no sustituyen un estudio con usuarios ni validación móvil/tecnologías de asistencia.
- **Infraestructura:** GitHub Pages y GitHub Actions; no backend ni claves.

## Puertas para habilitar otras capas

1. Descargar o consultar fuente primaria y conservar URL, fecha, hash, licencia y diccionario.
2. Validar denominadores, cobertura geográfica, fechas, categorías, valores nulos y granularidad contra RENIPRESS/UBIGEO oficial.
3. Documentar qué afirma el indicador y qué no; impedir ceros imputados y coberturas implícitas.
4. Probar transformaciones, cálculos y flujos de navegador con datos reales; fallar cerrado ante cambios de esquema.
5. Publicar por rama y PR solo si todos los controles y la comprobación independiente de Pages pasan.

La siguiente ola prioriza una serie ENDES departamental con ponderación e intervalos de confianza; en paralelo, determinar si el archivo MEF puede atribuirse de forma defendible a UBIGEO. El recurso distrital de Apurímac solo pasa a integración cuando el CSV y su diccionario se descarguen y validen reproduciblemente.
