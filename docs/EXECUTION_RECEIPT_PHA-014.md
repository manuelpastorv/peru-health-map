# Recibo de ejecución · PHA-014 Navegación territorial

## Cambios
- Las selecciones de provincia y distrito en oferta y personal consultan de forma individual las capas 1 y 2 del servicio oficial SERFOR/INEI.
- El mapa dibuja el límite seleccionado solo si el UBIGEO del polígono coincide exactamente con los seis dígitos del registro seleccionado.
- Se agregó una nota visible que aclara que la geometría es censal referencial 2024 y no un límite legal.
- Si faltan polígonos o no coincide el código, el mapa avisa y no hace una asignación por nombre.

## Límites
La geometría no crea datos de anemia, atención materna, inversión o capacidad por distrito. ENDES y MEF se mantienen en su escala departamental.

## Aceptación
Pendiente de CI determinístico, navegador desktop/móvil y verificación de la página publicada.
