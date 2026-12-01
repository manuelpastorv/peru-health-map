# Recibo de ejecución · PHA-009 Inversión pública

## Pregunta y alcance
¿Dónde registra el MEF las inversiones cuya función es exactamente SALUD y qué presupuesto institucional modificado (PIM) y devengado reporta en 2026? El mapa agrega proyectos por departamento usando el prefijo UBIGEO válido. La ubicación administrativa del proyecto no demuestra dónde viven sus beneficiarios, quién recibe el gasto ni si se cerró una brecha sanitaria.

## Fuentes oficiales y reproducibilidad
- MEF, [Detalle de inversiones](https://datosabiertos.mef.gob.pe/dataset/detalle-de-inversiones), conjunto descrito para 2001–2026 y licencia ODC-By indicada en el catálogo.
- Archivo descargado: [CSV oficial](https://fs.datosabiertos.mef.gob.pe/datastorefiles/DETALLE_INVERSIONES.csv).
- Última modificación observada: Mon, 30 Nov 2026 19:02:01 GMT.
- Hash SHA-256: `cdf6eaff83e892eeebe7dc77808414c5a7f839698e1d4ddbc505cddb528b5663`; tamaño: 246,560,577 bytes; 149,623 filas totales.
- La descarga y agregación reproducibles están en `scripts/inspect_mef_investments.py` y `.github/workflows/health-data.yml`. Se publica solo un snapshot departamental pequeño; el CSV fuente de 246 MB no se incluye en Pages.

## Auditoría de cobertura
- `FUNCION = SALUD` por coincidencia exacta: 7,888 filas y 7,888 CUI únicos. Se excluye `SALUD Y SANEAMIENTO`.
- UBIGEO departamental válido 01–25: 7,883 de 7,888; cinco filas no se asignan ni imputan.
- Coordenadas válidas: 7,758 filas.
- PIM 2026 positivo en 1,694 proyectos; suma reportada: S/ 5,807,751,148.
- Devengado 2026 positivo en 1,320 proyectos; suma reportada: S/ 4,540,390,695.93.
- Huancavelica: 299 proyectos, PIM S/ 131.848.314 y devengado S/ 85.658.938,39 en el snapshot auditado.

## Diccionario y límites metodológicos
El catálogo enlaza un diccionario oficial, pero el archivo asociado y el endpoint de metadatos consultado devolvieron HTTP 404. Por tanto, no afirmamos haber revisado ese diccionario: conservamos encabezados de la descarga y descripciones de campo del catálogo, y revelamos esta limitación en la interfaz y CSV.

El indicador del mapa es descriptivo. Los montos son nominales reportados por MEF; no se normalizan por población ni se interpretan como beneficios, prestación recibida, impacto o priorización. El único periodo disponible es 2026. No se cruza esta capa con ENDES 2025 porque los periodos no son compatibles. Se muestran conteo de proyectos, PIM y devengado por separado.

## Estado de aceptación
La capa está integrada en main y verificada en Pages. El run `46590121025` comparó byte por byte el portal y el snapshot MEF publicados con el código probado, y pasó el smoke Chromium contra la URL pública en desktop y mobile: activación, mapa de 25 departamentos, selector de indicador y descarga CSV. La aceptación local anterior pasó en `46587641652` y `46587642743`. El recibo solo pasa a `complete-deployed-and-live-verified` cuando acceptance, comparación exacta del snapshot y smoke público de GitHub Pages pasan.
