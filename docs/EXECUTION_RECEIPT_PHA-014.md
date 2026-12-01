# Recibo de ejecución · PHA-014 Navegación territorial

## Cambios
- Las selecciones de provincia y distrito en oferta y personal consultan de forma individual las capas 1 y 2 del servicio oficial SERFOR/INEI.
- El mapa dibuja el límite seleccionado solo si el UBIGEO del polígono coincide exactamente con los seis dígitos del registro seleccionado.
- Se agregó una nota visible que aclara que la geometría es censal referencial 2024 y no un límite legal.
- Si faltan polígonos o no coincide el código, el mapa avisa y no hace una asignación por nombre.

## Límites
La geometría no crea datos de anemia, atención materna, inversión o capacidad por distrito. ENDES y MEF se mantienen en su escala departamental.

## Aceptación
- PR #31 integrada en main: `2f3a61361a1e438e4abd17ce6d34a17afbc7e452`.
- CI determinístico y navegador local desktop/móvil: run `46594507866`, success.
- Verificación de archivos publicados exactos y smoke del mapa público desktop/móvil: run `46594507821`, success.
- El smoke publicado ejercitó el servicio SERFOR/INEI desde GitHub Pages con una selección real de territorio.
- Estado: **aceptado y verificado en producción**.
