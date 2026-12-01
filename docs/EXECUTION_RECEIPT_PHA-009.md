# Recibo de ejecución · PHA-009 Inversión pública

## Pregunta
¿Dónde se ubican inversiones públicas de salud, qué presupuesto y ejecución reporta el MEF, y qué comparación descriptiva puede hacerse con indicadores territoriales ENDES?

## Fuente candidata oficial
- MEF, [Detalle de inversiones](https://datosabiertos.mef.gob.pe/dataset/detalle-de-inversiones), información general de inversiones 2001–2026.
- CSV directo documentado por el portal: `https://fs.datosabiertos.mef.gob.pe/datastorefiles/DETALLE_INVERSIONES.csv`.
- El catálogo informa licencia Open Data Commons Attribution License (ODC-By) y publica un diccionario asociado.
- La ficha del portal describe campos financieros y ubicación geográfica; no se activará la capa hasta revisar el diccionario y medir cobertura efectiva en la descarga.

## Validación automática
El workflow descarga el CSV, registra hora, hash SHA-256, tamaño, esquema, campos candidatos, filas geográficas, coordenadas y valores de función. El artefacto se publica como rama candidata aislada. No se incorpora el CSV masivo al sitio ni se presentan métricas antes de aprobar los gates.

## Regla de atribución
Una inversión se asigna al territorio del proyecto solo si un campo de ubicación explícito lo respalda. El presupuesto de una unidad ejecutora no se repartirá por distritos. Si el archivo no conserva función Salud, identificador CUI, periodo, montos y geografía compatibles, PHA-009 se cerrará como fuente insuficiente y la capa seguirá bloqueada.

## Estado
Candidato pendiente de descarga y revisión de esquema; todavía no hay capa de inversión habilitada.
