# PHA-001 · Registro de ejecución

- Runtime original: Agent Runtime Spec 1.3, blob a82a7e613a8d91406a553bee2b6a763cd05a61b5.
- Checkpoint de retorno: bf23550097bf848261466fe7aa9e928b0ca9c953.
- Rama aislada: health-intelligence/runtime-1.3.
- Contrato antes de cambios: c80186fd3f7e7e222c7580c0bb07e4c9044fe310.
- Implementación portal: 1b5280990c2fb9533a85a5c34e53ed1f1903d218.
- Fuente oficial verificada a nivel de catálogo: RENIPRESS, SUSALUD, corte anunciado noviembre 2026, licencia ODC Attribution. Descarga no verificada: HTTP 403 en lectura web y DNS no disponible en entorno local; ningún registro de muestra se presenta como dato real. El pipeline prepara candidatos y exige revisión antes de publicación.
- Contexto histórico: cifras OCDE 2025, enlaces explícitos por indicador.
- Gates: CI determinista y navegador definidos; resultados solo se aceptan en ejecución externa. La revisión sanitaria, cobertura real, denominadores, tiempos de viaje, capacidad operativa, presupuesto y disponibilidad de citas siguen pendientes. La publicación y comprobación HTTP de Pages requieren evidencia externa, no se declaran completadas por este documento.
- Reglas solo guía: no se ejecutó el runtime Python de referencia ni existe un gateway instrumentado por este spec; no hay verificador humano independiente ni medición de presupuesto durable. Git y CI proporcionan checkpoints y comprobaciones separadas del constructor. No se afirma conformidad 48/48.

## Iteración 1
[Run 46561588240](https://github.com/manuelpastorv/peru-health-map/actions/runs/46561588240): determinístico SUCCESS (sintaxis, Node y Python); navegador FAILURE antes de ejecutar tests, por Ubuntu 26.04 incompatible con Playwright 1.52.0. Corrección: fijar Ubuntu 24.04, separar fixture de estado no disponible del snapshot real y validar redirecciones antes de acceder a un host. Nueva ejecución requerida.

## Iteración 2
[Run 46561721102](https://github.com/manuelpastorv/peru-health-map/actions/runs/46561721102), commit ec352f7a87c01a85057405b16425058d5de29fb1: ambos jobs SUCCESS; 10/10 Node + 7/7 Python, navegador Chromium en escritorio y móvil, navegación, simulación, exportación, fallback y atlas con fixture interceptado. Se agrega un intento de adquisición independiente en la rama y una comprobación HTTP post-merge de GitHub Pages; la evidencia de ese intento y publicación se mantiene en Actions/PR. No se cambia el contrato ni se declara disponible el registro hasta validar el archivo real.

## Iteración 3 — adquisición real
[Run 46561927573](https://github.com/manuelpastorv/peru-health-map/actions/runs/46561927573) accedió al CSV oficial desde GitHub Actions, pero rechazó el esquema por ausencia de alias exactos para lat/lng. No se publicó. Se añade diagnóstico de nombres de columnas exclusivamente, reconocimiento de ejes explícitamente nombrados sin adivinar X/Y y prueba de regresión. Si el candidato supera el gate, el workflow lo guarda en una rama aislada de candidato, sin tocar main. La promoción requiere evidencia posterior.

## Iteración 4 — esquema confirmado
[Run 46562145915](https://github.com/manuelpastorv/peru-health-map/actions/runs/46562145915) descargó el corte y registró cabeceras reales: INSTITUCION, COD_IPRESS, NOMBRE, CLASIFICACION, TIPO_ESTABLECIMIENTO, DEPARTAMENTO, PROVINCIA, DISTRITO, UBIGEO, DIRECCION, ... CATEGORIA, TELEFONO, HORARIO, INICIO_ACTIVIDAD, ESTADO, NORTE, ESTE, ... . No encontró LATITUD/LONGITUD; el gate rechazó. Se admiten NORTE y ESTE como ejes geográficos únicamente cuando ambos valores tienen rangos de grados válidos para Perú; no se asume proyección UTM ni se altera signo. Se prueba una pareja válida y otra proyectada que debe permanecer sin geocodificar. Tercer intento de adquisición desde runner, con evidencia nueva.
