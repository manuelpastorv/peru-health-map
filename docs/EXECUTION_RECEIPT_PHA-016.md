# Recibo de ejecución · PHA-016

## Resultado

La capa de seguro de salud censal no está integrada ni habilitada. No se descargaron conteos ni se publicaron valores.

El portal oficial INEI anuncia una tabla interactiva de tipo de seguro de salud con selección distrital y descarga Excel. La ruta API del cuadro no quedó identificada en la unidad PHA-016.

## Intentos y evidencia

- Primer intento estático: el portal declaró una base de documento distinta de la ruta visible; la descarga de un bundle relativo devolvió 404.
- Segundo intento estático: se respetó la base oficial y se identificó la configuración base de la API en un bundle público, sin capturar consulta ni resultados.
- Tercer intento: run [46598990316](https://github.com/manuelpastorv/peru-health-map/actions/runs/46598990316) falló en el shell antes de ejecutar Chromium porque no existía la carpeta `candidate/`. El log termina en la redirección de salida; el navegador no visitó el portal.
- El máximo de tres intentos por unidad de Agent Runtime 1.3 está agotado; no se vuelve a ejecutar esta unidad.

## Corrección preventiva

Se añadió `mkdir -p candidate` antes de la redirección del artefacto para que una futura adquisición independiente no falle por ruta local.

## Decisión

PHA-016 queda bloqueada por fuente no adquirida. El indicador de seguro de salud no se presenta como capa; una cobertura censal tampoco probaría acceso efectivo, atención disponible ni calidad.
