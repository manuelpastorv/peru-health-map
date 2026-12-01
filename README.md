# Salud Abierta Perú

Una plataforma pública, independiente y estática de inteligencia sanitaria, alojada en [GitHub Pages](https://manuelpastorv.github.io/peru-health-map/). Sin cuentas, servidores permanentes ni claves de IA.

**Estado de la primera entrega:** el navegador ciudadano, evidencia contextual, atlas del registro y laboratorio de escenarios son independientes del estado de descarga de RENIPRESS. El archivo oficial no ha sido verificado todavía; el portal declara esa ausencia y no sustituye el registro con la muestra de 152 entradas. No se ha medido acceso efectivo.

- [Contrato PHA-001](docs/CONTRATO_SALUD_ABIERTA.md) / [TaskContract](contracts/PHA-001.json)
- [Método, datos y límites](docs/METODO.md)
- [Demo histórica](demo.html) (ilustrativa, no usar para decisiones)
- [ServiceFlow](tools/serviceflow/index.html), [Budget Lab](tools/budget-lab/index.html), [Crédito Claro](tools/credito-claro/index.html)

## Reproducir

```sh
python3 -m http.server 8000
node --test tests/*.mjs
python3 -m unittest discover -s tests -p 'test_*.py'
```

Para preparar una actualización oficial: ejecutar `python3 scripts/refresh_registry.py --discover --output data/registry.json` o indicar con `--url` el enlace HTTPS directo del CSV publicado en el catálogo SUSALUD. Revisar el manifest, conteos, licencia, esquema, fecha y cambios frente al último corte antes de integrar el archivo por PR. El workflow de adquisición genera un artefacto candidato, no publica un dato no verificado. Si falla, permanece el último corte aceptado.

La licencia del código no reemplaza las licencias de las fuentes. RENIPRESS: Open Data Commons Attribution, según el catálogo oficial. 
