# PHA-004 · Recibo de ejecución

- Runtime aplicado: Agent Runtime Spec 1.3, Kernel y TaskContract.
- Pregunta real: ¿puede la capa de oferta dejar la muestra ilustrativa y mostrar el último corte oficial que supera controles transparentes?
- Checkpoint: `3ae6d22d7143cc535effb4b82761d47e1bce179e`.
- Rama: `health-intelligence/pha-004-registry`.
- Fuente revisada en Chrome: catálogo oficial RENIPRESS de SUSALUD, corte 30-11-2026, CSV de 20.025.579 bytes; archivo descargado a la máquina de trabajo para inspección del esquema y validación.
- Hallazgo: 36.388 filas de origen; 20 sin nombre oficial publicado; 1 con número de campos incorrecto; 23.189 con coordenadas dentro del rango Perú; cobertura de 25 departamentos.
- Cambio: el validador preserva registros sin nombre con etiqueta explícita y cuenta esas etiquetas. Las coordenadas no válidas permanecen nulas. El workflow descargará un candidato y lo subirá en una rama aislada.
- Estado inicial del recibo: la publicación de datos, CI, PR y Pages quedan pendientes hasta que el workflow finalice.
- Límite de esta fase: integra la oferta sanitaria. Los otros indicadores del North Star requieren fuentes y unidades compatibles; no se activan con capturas no reproducibles de tableros.
- No se ejecutó el paquete Python de referencia del Runtime; se siguió el ciclo Kernel/TaskContract → rama → pruebas → CI → PR → verificación.
