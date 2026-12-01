# Peru Health Map · Salud Abierta Perú

Mapa nacional para explorar evidencia sanitaria territorial en una sola experiencia, alojado en [GitHub Pages](https://manuelpastorv.github.io/peru-health-map/). Sin cuentas, backend, claves ni servicios de pago.

## Capas publicadas

- **Oferta registrada:** SUSALUD RENIPRESS, corte mensual validado con código IPRESS, territorio, categoría, estado y coordenadas publicadas. El registro no prueba que una IPRESS esté operativa ni que tenga citas, personal, servicios o capacidad disponible.
- **Personal reportado en consulta externa:** MINSA / REUNIS / HISMINSA, corte 3 de noviembre de 2026. Agregado por código IPRESS y profesión, cruzado con RENIPRESS. La fuente informa 230.067 filas y 474.649 reportes de profesionales en 9.426 códigos; 9.408 IPRESS se enlazan con RENIPRESS y 9.187 tienen coordenadas válidas. No es una medición de vacantes, dotación total, disponibilidad ni brecha frente a población. La descarga no declara licencia explícita.

Las capas de accesibilidad, capacidad, salud materno-infantil, anemia/desnutrición, medicamentos, vulnerabilidad e inversión se mantienen bloqueadas hasta contar con una fuente y método reproducibles en unidad y periodo compatibles. Tampoco se ofrece evolución histórica ni cruce de necesidades entre capas mientras esos datos no existan. Un año deshabilitado no cambia el mapa.

La simulación usa únicamente supuestos que ingresa la persona usuaria. No calcula resultados observados, acceso geográfico ni recomendaciones clínicas.

## Contratos y método

- [Contrato rector PHA-001](contracts/PHA-001.json)
- [Matriz honesta de cumplimiento del contrato rector](contracts/PRODUCT_STATUS.md)
- [Contrato de personal HISMINSA PHA-005](contracts/PHA-005.json)
- [Método, fuentes y límites](docs/METODO.md)
- [Recibos PHA-004](docs/EXECUTION_RECEIPT_PHA-004.md) y [PHA-005](docs/EXECUTION_RECEIPT_PHA-005.md)
- [Demo histórica de 152 registros](demo.html), rotulada como ilustrativa y separada del registro oficial.

## Reproducir

```sh
python3 -m http.server 8000
node --test tests/*.mjs
python3 -m unittest discover -s tests -p 'test_*.py'
```

El workflow de datos descarga RENIPRESS desde su catálogo y valida candidatos. Para HISMINSA, Chrome descargó el ZIP enlazado desde REUNIS; el runner de GitHub recibió HTTP 403 al intentar descargarlo directamente. `scripts/refresh_personnel.py --source-file ...` reproduce la agregación a partir de ese archivo; Actions valida la fecha, los hashes, el cruce y el corte guardado. La actualización HISMINSA requiere volver a descargar el archivo desde la página oficial y revisar un PR. RENIPRESS se atribuye según la licencia indicada por su catálogo; el ZIP de HISMINSA no declara licencia explícita. La licencia del código no se extiende a esas fuentes.
