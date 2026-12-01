# Recibo de ejecución · PHA-027

**Estado:** completo y publicado.  
**Repositorio:** `manuelpastorv/peru-health-map` · rama `main`  
**Commit publicado:** [`5654e49`](https://github.com/manuelpastorv/peru-health-map/commit/5654e4970a475370648808480d365f8ebc5bc6a2)  
**Sitio:** [Peru Health Map](https://manuelpastorv.github.io/peru-health-map/)

## Resultado

- El catálogo selector contiene 1.892 UBIGEO distritales, nombres de departamento/provincia/distrito y coteja exactamente el conjunto de códigos INEI usado en la auditoría.
- Los selectores no dependen de registros RENIPRESS; se puede elegir un distrito sin IPRESS coincidente.
- Las capas de oferta y personal consultan el polígono censal referencial por UBIGEO exacto. La geometría no se distribuye en el repositorio y no se describe como límite legal.
- Un resultado vacío dice que no hay registros coincidentes en el corte consultado; no infiere ausencia de atención.
- La carga de MEF deja de añadir departamentos al selector: la vista inicial permanece en Perú completo y los selectores territoriales son la única fuente del ámbito seleccionado.

## Evidencia

| Comprobación | Resultado |
|---|---|
| Cotejo de catálogo SERFOR/INEI | 1.892 códigos únicos; cero duplicados, faltantes o diferencias. [Run de auditoría](https://github.com/manuelpastorv/peru-health-map/actions/runs/46648379656) · artifact `15488102531` |
| Acceptance determinista y Playwright | Pasó en desktop y móvil. [Run](https://github.com/manuelpastorv/peru-health-map/actions/runs/46654010617) |
| Publicación GitHub Pages | Pasó para el commit `5654e49`. [Run](https://github.com/manuelpastorv/peru-health-map/actions/runs/46654007328) |
| Smoke sobre la página pública | Pasó en desktop y móvil; verificó capas ENDES/MEF, selectores territoriales, geometría, exportaciones y fuentes. [Run](https://github.com/manuelpastorv/peru-health-map/actions/runs/46654010693) |

## Límites que se conservan

El catálogo acredita códigos y nombres y permite navegar el mapa. No añade población, prevalencia distrital, disponibilidad efectiva de servicios, minutos de viaje ni una declaración de cobertura sanitaria. ENDES y MEF conservan sus escalas y metodologías documentadas.

La conciliación se ejecutó desde Actions con INEI y SERFOR porque esos endpoints no se pudieron consultar de manera reproducible desde el equipo local. El artefacto conserva el resumen/hash de la adquisición, no una copia de las geometrías.
