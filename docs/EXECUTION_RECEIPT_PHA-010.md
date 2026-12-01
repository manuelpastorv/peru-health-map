# Recibo de ejecución · PHA-010 Capacidad y medicamentos

## Hallazgo
Se identificaron fuentes oficiales actuales para consultar tableros, pero la localización de un tablero no equivale a disponer de una base reproducible. Peru Health Map mantiene desactivadas las capas 04 y 07, actualiza la explicación junto al selector y lista los enlaces y límites en Fuentes.

## Capacidad sanitaria
SUSALUD publica el registro histórico F500.2 de camas hospitalarias y UCI disponibles y ocupadas. El catálogo lo describe por zonas COVID y no COVID y enlaza definiciones operacionales y un diccionario; el catálogo registra una modificación en 2026. Esta modificación no demuestra por sí sola que las observaciones sean actuales o que midan capacidad general no pandémica. La descarga y cobertura por IPRESS aún requieren auditoría.

## Medicamentos
REUNIS enlaza tableros SISMED de disponibilidad de medicamentos por IPRESS y ámbito jurisdiccional. Los enlaces públicos encontrados son reportes Power BI; esta ola no obtuvo una tabla descargable con corte, cobertura y método verificables. DIGEMID documenta que el reporte ICI puede ser diario o mensual según establecimiento y cronograma, por lo que la falta de reporte no debe convertirse en stock cero.

CENARES publica seguimiento de distribuciones del año 2024. Sus campos de despacho y destino sirven para estudiar movimientos de suministro, pero no muestran existencias actuales en la farmacia receptora ni prueban desabastecimiento.

## Cambios en producto
- La capa 04 explica que el candidato F500.2 requiere validar alcance temporal y significado COVID/no COVID.
- La capa 07 explica que existe tablero SISMED, pero todavía no snapshot reproducible.
- Fuentes, README y matriz de estado distinguen los tableros candidatos de las capas activas.
- La prueba de navegador comprueba las explicaciones y enlaces; ambas capas permanecen deshabilitadas.

## Criterios de cierre técnico de las capas
Obtener archivo/endpoint oficial reproducible, registrar hash y fecha del dato (no solo del catálogo), medir cobertura y faltantes contra RENIPRESS, validar definición y unidad, y pasar pruebas determinísticas, desktop, móvil y verificación pública. Hasta entonces, no se pinta una tasa ni se infiere cero.

## Estado
Auditoría de descubrimiento de fuente completada. Implementación de capas: bloqueada por evidencia descargable y cobertura aún no verificadas.
