# Recibo de ejecución · PHA-012 Accesibilidad geográfica

## Resultado de auditoría
Se consultó el manual rural oficial ENAPRES 2024 y no se identificó en ese documento una pregunta que permita construir minutos hasta la IPRESS más cercana. El hallazgo está limitado al manual consultado. La ficha ENAPRES 2025 lista encuesta, diccionario y archivos descargables, pero por sí sola no prueba variable, dominio o precisión para acceso sanitario.

MTC ofrece geometría de la red vial nacional y atributos. Sin red local transitable, población de origen, destinos sanitarios, modo y parámetros reproducibles no se puede inferir tiempo puerta-a-puerta. AccessMod queda como referencia metodológica, no como resultado de este proyecto.

## Cambios
- Se mantuvo desactivada la capa 02 y se hizo explícita la auditoría y su alcance en la sección Fuentes.
- Se actualizó la matriz de estado, README y método.
- Se creó el contrato PHA-012 con puertas de datos, método, validación y despliegue.

## Criterio para habilitar
Datos de origen poblacional y destinos geocodificados compatibles; red enrutable con cobertura local y supuestos declarados; cálculo reproducible con hash/corte; validación de rutas y sensibilidad; pruebas determinísticas, navegador desktop/móvil y verificación de Pages.

## Estado
Auditoría de fuentes terminada; capa funcional bloqueada. No se presentan valores de viaje estimados ni se usa una distancia recta como sustituto.
