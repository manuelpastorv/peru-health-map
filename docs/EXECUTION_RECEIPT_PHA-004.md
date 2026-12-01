# PHA-004 · Recibo de ejecución

- Runtime aplicado: Agent Runtime Spec 1.3, Kernel y TaskContract.
- Pregunta real: ¿puede la capa de oferta dejar la muestra ilustrativa y mostrar el último corte oficial que supera controles transparentes?
- Checkpoint inicial: `3ae6d22d7143cc535effb4b82761d47e1bce179e`.
- Implementación: rama `health-intelligence/pha-004-registry`, integrada a `main` por PR #9.
- Fuente revisada en Chrome: catálogo oficial RENIPRESS de SUSALUD, corte 30-11-2026, CSV de 20.025.579 bytes; archivo descargado e inspeccionado.
- Validación del origen: 36.388 filas; 20 sin nombre oficial publicado; 1 fila con número de campos incorrecto puesta en cuarentena; 23.189 con coordenadas dentro del rango Perú; cobertura de 25 departamentos.
- Cambio: se preservan registros territorialmente identificables sin nombre, con etiqueta explícita. Coordenadas no válidas o ausentes permanecen nulas.
- CI del PR #9: workflow `Salud Abierta acceptance`, run `46569543511`; jobs determinístico y navegador completados con éxito contra el conjunto oficial.
- Publicación: commit `a1f57c7a1530e908908d682dc12b2031018594d8`; Pages build `46569742523` y verificación externa del portal `46569743415`, ambos completados con éxito.
- La verificación confirmó que el portal y su JavaScript exacto están servidos desde la URL de producción.
- Límite: esta fase integra únicamente oferta sanitaria registrada. El registro no demuestra operación actual, servicios, capacidad ni acceso. Las capas de personal, accesibilidad, capacidad, salud materna, anemia, medicamentos, vulnerabilidad e inversión siguen desactivadas hasta contar con fuente descargable, metodología y unidad geográfica reproducibles.
- El ciclo aplicado fue contrato/checkpoint → rama aislada → adquisición → validación determinística y de navegador → PR → publicación → verificación de Pages. No se ejecutó el paquete Python de referencia del Runtime; GitHub Actions proporcionó la orquestación y evidencia de CI.
