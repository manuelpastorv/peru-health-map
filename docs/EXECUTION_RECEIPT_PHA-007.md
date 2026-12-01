# Recibo de ejecución · PHA-007 Salud materna ENDES

## Objetivo y pregunta
Habilitar una capa materna departamental reproducible que permita ver cómo evolucionan la captación prenatal temprana, la continuidad de controles prenatales y el parto institucional. Pregunta real: ¿cómo cambian estos tres resultados publicados por ENDES entre 2021 y 2025 según departamento?

## Evidencia utilizada
- Publicador: Instituto Nacional de Estadística e Informática (INEI).
- Informe: [Indicadores de Resultados de los Programas Presupuestales · ENDES 2025](https://proyectos.inei.gob.pe/endes/2025/ppr/Informe_Indicadores_de_Resultados_de_los_Programas_Presupuestales_ENDES_2025.pdf).
- Catálogo y licencia: [ENDES 2025 · Plataforma Nacional de Datos Abiertos](https://www.datosabiertos.gob.pe/dataset/encuesta-demogr%C3%A1fica-y-de-salud-familiar-endes-2025-instituto-nacional-de-estad%C3%ADstica-e-5), que indica ODbL.
- Cuadros consultados: 27A (parto institucional; página impresa 100), 32A (primer control prenatal durante el primer trimestre; página impresa 109) y 33A (seis o más controles prenatales; página impresa 111).
- Se transcribieron las estimaciones oficiales por año 2021–2025, los IC95%, CV y casos sin ponderar para 2025. La tabla fuente define el universo como el último nacido vivo en los cinco años previos a cada encuesta.
- Los números están cargados en `data/salud_materna_endes.json` con código territorial, definición, número de cuadro, URL y metadatos de licencia. No se derivan valores interanuales ni precisión faltante.
- Extracción hecha desde las tablas del informe oficial en esta ejecución. No se almacenó una copia binaria del PDF; por eso no se reporta hash del PDF de origen.

## Geografía y límites
- 24 departamentos, Callao, Lima Metropolitana, departamento de Lima restante y total nacional para cada indicador.
- Lima Metropolitana y Lima resto son dominios ENDES disjuntos. No se suman, no se promedian y no se pintan sobre el único polígono departamental.
- La representación solo se activa después de comprobar al menos 25 códigos de departamento en la geometría censal referencial SERFOR 2024.
- No es un indicador de calidad clínica, disponibilidad de atención, desempeño de cada IPRESS ni acceso geográfico. No hay estimación por provincia, distrito o establecimiento.
- Las métricas corresponden a estimaciones muestrales, no a conteos administrativos de servicios. IC95%, CV y n sin ponderar se muestran solo en 2025.

## Implementación
- `contracts/PHA-007.json`: contrato de tarea, pregunta real, alcance, límites y condiciones verificables.
- `data/salud_materna_endes.json`: tres series ENDES.
- `health-engine.mjs`: validación de esquema, selección temporal y CSV con metadatos.
- `portal.mjs`, `index.html`, `portal.css`: selector de indicador/año, mapa, ficha, gráfico y exportación.
- `tests/health-engine.mjs`, `tests/map-contract.mjs`, `tests/browser-health.cjs`: datos, controles y flujo de navegador.

## Verificación completada
- CI determinístico: aprobado en el commit `abd7afd2379a8fab664f914cf84ef53beb2d0509`.
- Navegador local de aceptación: desktop y móvil; se corrigió la ausencia de selectores antes de aceptar la capa.
- GitHub Pages: los archivos publicados coinciden byte por byte con el repositorio.
- Smoke test sobre la URL pública: workflow `46581312075` aprobado. Chromium abrió el mapa en escritorio y móvil, cargó polígonos del servicio SERFOR real, activó las capas materna y anemia, cambió el periodo y descargó el CSV.
- El servicio de límites SERFOR es externo y puede fallar en el futuro; la capa se mantiene deshabilitada si los datos o la geometría no pasan validación.

## Riesgos y deuda
- La tabla oficial fue transcrita manualmente; no se guarda el PDF ni un archivo oficial de datos tabulares descargado. Para actualizarla debe repetirse la comparación cuadro por cuadro y revisar el PR.
- El portal de datos declara ODbL, pero no se embebieron microdatos individuales.
- Runtime aplicado: Agent Runtime Spec 1.3 como contrato por ola, rama aislada, cambios registrados, pruebas determinísticas y de navegador, bucles corregidos con evidencia nueva, verificación de publicación y recibo. El repositorio usa GitHub como gateway; no es una instancia instrumentada del runtime canónico. No hay eventos append-only, presupuesto durable ni verificador humano independiente.

## Punto de retorno
Base de PHA-007: `555f9d00309dad783507b30c920ac1feecb5148a` (main después de PHA-006). Ramas anteriores quedan preservadas.
