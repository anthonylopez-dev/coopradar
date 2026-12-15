# Dashboard de Coop Radar

Proyecto de Power BI en formato PBIP: el modelo semántico en TMDL (`coopradar.SemanticModel/`) y el reporte en PBIR (`coopradar.Report/`), ambos como texto versionable. Lee los marts que exporta `python -m coopradar exportar` a `data/marts/*.parquet`.

## Abrir el proyecto

1. Ejecuta el pipeline para tener los Parquet al día: `python -m coopradar todo`.
2. Abre `coopradar.pbip` con Power BI Desktop.
3. Si el repositorio no está en `C:\Proyectos\Cooperativa`, cambia el parámetro `RutaMarts` (Transformar datos → Administrar parámetros) a la carpeta `data\marts\` de tu copia, terminada en barra invertida.
4. Actualiza los datos (Inicio → Actualizar).

## Páginas

| Página | Contenido |
|---|---|
| Resumen del sistema | Tarjetas de morosidad, solvencia, liquidez, ROA y entidades en el último mes del rango; series del sistema |
| Segmentos | Morosidad, solvencia, liquidez y ROA por segmento |
| Crédito | Composición del crédito concedido por año y tipo, monto por provincia, peso del microcrédito en la cartera |
| Riesgos | Entidades con 3 o más indicadores en rojo, puntaje CAMEL promedio y su distribución, entidades bajo el P10 histórico en el escenario severo, matriz de semáforos por indicador, solvencia estresada por escenario |
| Benchmarking de entidad | Selector de cooperativa; percentil de riesgo de cada indicador frente a su grupo de pares y su morosidad frente a la del grupo |
| Tooltip (oculta) | Morosidad, solvencia, liquidez y ROA del punto bajo el cursor en los gráficos de líneas |

Todas las páginas tienen un filtro de fechas. Las tarjetas y las medidas "(último mes)" toman el último mes del rango elegido. En benchmarking los valores son del último mes que reportó la cooperativa dentro del rango, así que una entidad que salió del sistema muestra su situación antes de salir; sin una cooperativa elegida, la página queda en blanco.

## Capturas

![Recorrido por el dashboard](capturas/recorrido.gif)

| | |
|---|---|
| ![Resumen del sistema](capturas/01_resumen.png) | ![Segmentos](capturas/02_segmentos.png) |
| ![Crédito](capturas/03_credito.png) | ![Riesgos](capturas/04_riesgos.png) |
| ![Benchmarking de entidad](capturas/05_benchmarking.png) | ![Tooltip en Segmentos](capturas/06_tooltip.png) |

Datos a octubre de 2026.

## Modelo

- Tablas: `dim_tiempo` (marcada como tabla de fechas), `dim_entidad`, `dim_segmento`, `dim_tipo_credito`, `dim_geografia` y los hechos `fct_indicadores_mensuales`, `fct_volumen_credito`, `fct_concentracion`, `fct_alertas_riesgo`, `fct_puntaje_camel` y `fct_sensibilidad_solvencia`. `fct_saldos_mensuales` (33 millones de filas) y los agregados de dbt no se cargan: los indicadores de segmento y sistema se recalculan con razón de sumas.
- Medidas en `_Medidas`, por carpetas. Cada indicador es la suma de su numerador sobre la suma de su denominador, solo con las entidades que tienen denominador, así que cualquier corte del dashboard reproduce los agregados validados contra los boletines de la SEPS.
- El puntaje tipo CAMEL es un indicador analítico, no una calificación oficial.

## Tema y fondos

`tema_coopradar.json` define la paleta (verde esmeralda `#1fb58f`, naranja `#e8743b` y azul `#4a9af0` para las series, validados para daltonismo y contraste sobre el fondo oscuro), la tipografía Segoe UI y los visuales sin fondo propio. Los fondos de `fondos/` tienen el título de cada página y los paneles donde van los visuales, en un lienzo de 1280 × 720.

## Regenerar

`python dashboard/generar_pbip.py` vuelve a escribir el tema, los fondos, el modelo y el reporte desde una sola definición (tablas, relaciones, medidas, páginas y visuales). Úsalo solo para la estructura: si ya editaste el reporte en Power BI Desktop, regenerar reemplaza esos cambios.
