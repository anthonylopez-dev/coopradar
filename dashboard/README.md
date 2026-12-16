# Dashboard de Coop Radar

Proyecto de Power BI en formato PBIP: el modelo semántico en TMDL (`coopradar.SemanticModel/`) y el reporte en PBIR (`coopradar.Report/`), ambos como texto versionable. Lee los marts en Parquet que el pipeline publica cada mes en el [release `datos-latest`](https://github.com/anthonylopez-dev/coopradar/releases/tag/datos-latest).

## Abrir el proyecto

1. Abre `coopradar.pbip` con Power BI Desktop.
2. Actualiza los datos (Inicio → Actualizar). Power BI descarga unos 16 MB del release; la primera vez pregunta cómo conectarse al contenido web: elige "Anónimo".

El repositorio no guarda los datos, así que el proyecto abre vacío hasta que se actualiza.

Para usar los marts generados en tu equipo (`python -m coopradar todo`) en lugar de los publicados, cambia el parámetro `RutaMarts` (Transformar datos → Administrar parámetros) a la carpeta `data\marts\` de tu copia, terminada en barra invertida. Si empieza con `http`, el modelo lee de la web; si no, de esa carpeta.

## Páginas

| Página | Contenido |
|---|---|
| Resumen del sistema | Tarjetas de morosidad, solvencia, liquidez, ROA y eficiencia con su cambio frente al año anterior y su tendencia de 24 meses; morosidad del sistema y de cada segmento con los periodos de estrés sombreados; calendario de calor de la morosidad; cambio de cuatro indicadores entre 2019 y el último año completo; concentración del activo |
| Segmentos | Morosidad, cobertura, solvencia, liquidez, ROA y eficiencia, una línea por segmento y otra para el sistema |
| Crédito | Monto y operaciones de los últimos 12 meses, peso del consumo y del microcrédito; composición del crédito concedido por año; peso del microcrédito por segmento; monto por provincia |
| Riesgos | Entidades con 3 o más indicadores en rojo, puntaje CAMEL promedio y escenario severo de sensibilidad; porcentaje de entidades que empeoraron cada indicador en 12 meses; solvencia actual y estresada por segmento; distribución del puntaje CAMEL |
| Benchmarking de entidad | Ficha de la cooperativa elegida, su posición frente a sus pares en cada indicador y su morosidad y puntaje CAMEL frente a los del grupo |
| Tooltip (oculta) | El mes bajo el cursor en los gráficos de líneas, su evento y cuatro indicadores con su cambio frente al año anterior |

Todas las páginas tienen un filtro de fechas; Resumen y Crédito, también uno de segmento. Las tarjetas toman el último mes del rango elegido. En benchmarking los valores son del último mes que reportó la cooperativa dentro del rango, así que una entidad que salió del sistema muestra su situación antes de salir; sin una cooperativa elegida, la página lo pide.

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

## Diseño

- Paleta: fondo de tinta neutra (`#0e1217`) y paneles `#161b22`. Cada segmento tiene un color fijo en todo el reporte (segmento 1 `#00a888`, segmento 2 `#338ced`, segmento 3 `#e76624`, mutualistas en gris); el sistema va en el color del texto. Los tipos de crédito usan otra familia (consumo `#e24d8b`, microcrédito `#d28e05`, otros en gris), así que ningún color significa dos cosas. Las parejas de colores pasan las pruebas de daltonismo y de contraste sobre el panel.
- Los fondos de `fondos/` (1280 × 720) tienen el título de la página, las cajas de los filtros y los paneles con su título y su leyenda, con márgenes fijos; los visuales van encima, sin título propio.
- Las tarjetas, el calendario de calor, las pendientes, la sensibilidad, la ficha y la posición de la entidad y el tooltip son medidas DAX que devuelven un SVG y se muestran en un visual de imagen. Los números se escriben con coma decimal sin depender de la configuración regional.

## Regenerar

`python dashboard/generar_pbip.py` vuelve a escribir el tema, los fondos, el modelo y el reporte desde una sola definición (tablas, relaciones, medidas, páginas y visuales). Si se edita el reporte en Power BI Desktop y se guarda, Desktop pasa a ser la fuente de verdad y regenerar reemplaza esos cambios.
