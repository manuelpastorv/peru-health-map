# Recibo de ejecución · PHA-015 Auditoría de vulnerabilidad distrital

## Resultado

Se descargó el anexo estadístico de INEI “Mapa de Pobreza Monetaria Provincial y Distrital 2018” mediante el runner aislado de GitHub Actions. El archivo tuvo 553.923 bytes y SHA-256 \`fcc465d75abe7f7e20107d67fc3a947d606e2176d0c00fecb02ceafcca913f00\`.

Se inspeccionó el esquema del Anexo 1 y se consultó el servicio cartográfico IDEP. El anexo contiene UBIGEO, población proyectada 2020, intervalo de confianza 95%, grupo robusto y ubicación de pobreza. Para 1.873 UBIGEO coincidentes exactos no se encontraron diferencias en población proyectada, límites inferior/superior del intervalo y grupo robusto.

## Puertas que no pasaron

- El anexo entregó 1.873 códigos de distrito; el servicio informa 1.874 polígonos y aporta un código sin par en el anexo: \`150906\`.
- Los conteos de clase del servicio (117/597/718/299/143) no coinciden con los conteos publicados por INEI (116/597/715/299/143).
- No se verificó que \`promedio\` sea una estimación puntual oficial.
- No se identificó una licencia explícita que permita redistribuir los valores dentro del sitio.

**Decisión:** no integrar ni activar la capa. No se calcula el punto medio de intervalos ni se aproxima por nombre. La pobreza 2018 no se presentaría como dato actual, sanitario ni individual.

## Runtime y aceptación

- Pruebas del inspector y aceptación CI: run \`46596435968\`, success.
- Descarga, hash y cruce reproducible: run \`46596427429\`, success.
- Adquisiciones disparadas: \`46595610833\`, \`46595876789\`, \`46596406813\`, \`46596427429\`. La última se activó accidentalmente al editar la lista de artefactos del workflow; esto excedió el máximo de tres intentos de PHA-015. El desvío queda registrado y no se repetirá la unidad.
- Los archivos descargados son artefactos temporales de CI; no se añadieron al sitio ni al repositorio como datos publicados.

## Fuentes

- [Publicación INEI y anexo](https://www.gob.pe/institucion/inei/informes-publicaciones/3204872-mapa-de-pobreza-provincial-y-distrital-2018)
- [Metodología INEI](https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Libro.pdf)
- [Servicio cartográfico IDEP](https://www.idep.gob.pe/geoportal/rest/services/INSTITUCIONALES/MAPA_POBREZA/MapServer/0)
- Reporte reproducible: workflow \`health-data.yml\`, PHA-015 acquisition run \`46596427429\` (artifact ID \`15460704487\`).

## Estado

\`source-audit-complete-layer-blocked\`.
