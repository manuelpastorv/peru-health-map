# PHA-003 · Recibo de ejecución

- Runtime aplicado: Agent Runtime Spec 1.3, kernel y ciclo de tarea; versión de referencia citada por PHA-001/PHA-002.
- Pregunta real: ¿puede una persona explorar evidencia sanitaria mediante una sola interfaz geográfica y entender el alcance de cada capa?
- Checkpoint: `b3cb5d1652e12e6ab10ec0840f817068287e3478`.
- Rama de trabajo: `healthmap/north-star-map-visualization`.
- Cambios: contrato PHA-003; portada cartográfica, catálogo de capas con puertas de evidencia, búsqueda territorial, ficha contextual y estado explícito de series históricas/cruces.
- Regla de no invención: se conserva la capa histórica como ilustrativa; las ocho capas temáticas que requieren fuentes/metodologías adicionales, los cruces y los periodos históricos se mantienen desactivados. La simulación hipotética sigue disponible en el panel del mapa y no usa indicadores territoriales precargados.
- Riesgo: cambio reversible de interfaz pública; datos públicos, sin datos clínicos ni servicios pagados.
- Verificación local: sintaxis JavaScript válida; 11/11 pruebas Node (suite existente más nuevas pruebas del contrato) aprobadas. CI, navegador automatizado y revisión del sitio publicado: pendientes.
- No verificado: no se incorporan capas demográficas, tiempos de viaje, anemia, capacidad, medicamentos o inversión; no hay verificación sanitaria independiente ni evidencia de uso/impacto real.
- Punto de retorno: `b3cb5d1652e12e6ab10ec0840f817068287e3478`.
- Ejecución del runtime: se aplicó el Kernel y TaskContract 1.3 al flujo rama → pruebas → PR → publicación. No se ejecutó el paquete Python de referencia desde este entorno. Reglas del runtime no impuestas mecánicamente por el conector: gateway instrumentado, presupuesto durable, ledger de eventos, verificador independiente y aprobación ligada a cada publicación. Se emplean rama, CI, PR y checks externos como controles parciales.

