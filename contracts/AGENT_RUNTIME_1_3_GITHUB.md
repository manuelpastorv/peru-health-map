# Agent Runtime 1.3 · flujo GitHub de Peru Health Map

Este protocolo rige toda ola implementada con Agent Runtime 1.3 en este repositorio.

## Regla de revisión

Un pull request es la unidad de trabajo y revisión. GitHub necesita una rama fuente para cada PR; por eso no se crean ramas de trabajo huérfanas. La rama solo se crea junto con la apertura del PR y desde su primer cambio queda vinculada a ese PR.

## Ciclo de una ola

1. Antes de escribir, revisar PR abiertos, ramas existentes y contratos en curso. Si ya existe un PR para la ola, continuar en su rama.
2. Si no existe PR, crear una única rama para la ola y abrir el PR inmediatamente, en borrador si la implementación aún no supera sus gates.
3. Mantener adquisición, correcciones, pruebas, código, evidencia y recibo de cierre de la misma ola dentro de esa rama y PR. No crear ramas por cada intento, tarea auxiliar, workflow o ajuste.
4. Separar una ola solo si hay una dependencia independiente que pueda revisarse y fusionarse sin bloquear ni mezclar la principal; registrar la razón en el PR padre.
5. No reconsultar fuentes al corregir lectores o auditores. Conservar el artifact, registrar hashes y repetir únicamente el procesamiento offline.
6. Mantener el PR en borrador hasta que contrato, CI, aceptación de navegador y verificación de GitHub Pages pasen. Luego marcarlo listo; fusionar según la política de revisión del repositorio.
7. Tras la fusión, verificar el commit publicado en GitHub Pages y cerrar el contrato con evidencia enlazada en el PR. La rama asociada deja de ser una superficie de trabajo; no abrir una rama nueva para el recibo.

## Gates contra trabajo perdido y ruido

- Un cambio sin PR asociado no se considera trabajo iniciado.
- No usar commits sucesivos en una rama sin PR cuando el cambio ya puede describirse como una ola.
- Los reintentos deben ser idempotentes y nombrados por el contrato; una corrección de parser no vuelve a descargar la fuente.
- Antes de un nuevo cambio, comprobar que no haya otro PR de la misma capacidad en curso.
- El resumen del PR debe mostrar contrato, resultado verificable, límites, riesgos y pasos de despliegue.
- Los branches históricos se limpian solo después de confirmar que el PR está fusionado o que el contenido fue preservado en otro PR; nunca se borran por coincidencia de nombre.

## Aplicación a PHA-038

PHA-038 se dejó acumular en una rama sin PR durante la auditoría y varias correcciones. Ese flujo fue un error operativo. El PR #79 se abrió en cuanto la auditoría quedó reproducible; toda la integración de la capa y su aceptación continúa en ese mismo PR y rama.
