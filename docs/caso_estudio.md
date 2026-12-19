# Coop Radar: caso de estudio

Un pipeline que convierte 33 millones de saldos contables públicos en indicadores de salud financiera y riesgo de las cooperativas de ahorro y crédito del Ecuador, validados contra las cifras oficiales y actualizados cada mes.

[Repositorio](https://github.com/anthonylopez-dev/coopradar) · [Informe técnico](https://anthonylopez-dev.github.io/coopradar/) · [Documentación de dbt](https://anthonylopez-dev.github.io/coopradar/dbt/) · [Dashboard](https://github.com/anthonylopez-dev/coopradar/tree/main/dashboard)

Stack: Python (requests, Polars), DuckDB, dbt, SciPy, statsmodels, scikit-learn, Quarto, Power BI y GitHub Actions.

## El problema

En el Ecuador, las cooperativas de ahorro y crédito están bajo control de la Superintendencia de Economía Popular y Solidaria (SEPS). Entre noviembre de 2022 y noviembre de 2023 la morosidad del sector subió 2,9 puntos porcentuales, y la pregunta obvia era si se trataba de un mal año o de un deterioro más largo.

La SEPS publica los datos para responderla, pero no listos para usar. Cada mes sube el saldo de cada cuenta contable de cada cooperativa, en archivos de texto que acumulan decenas de millones de filas. Sus boletines traen los indicadores ya calculados, aunque solo para algunos cortes y por segmento. No había una forma abierta de calcular los indicadores desde las cuentas, comparar a cada entidad con sus pares a lo largo de diez años y mantener todo al día sin trabajo manual.

La pregunta que guió el proyecto: ¿cómo ha evolucionado la salud financiera del sistema cooperativo desde 2015, qué distingue a las cooperativas con mejor desempeño y dónde se ubica cada una frente a sus pares?

## Los datos

Usé dos bases públicas de la SEPS. La de estados financieros trae el saldo mensual de cada cuenta para las cooperativas de los segmentos 1, 2 y 3 y las mutualistas: 32 959 477 filas entre febrero de 2015 y octubre de 2026, con 242 entidades. La de volumen de crédito trae el crédito concedido por tipo, segmento y cantón (10 291 641 filas), pero no dice qué entidad lo concedió.

Los datos llegaron con varios problemas. La SEPS publica un archivo comprimido por año y cambia el formato casi cada año: separador, comillas, BOM, nombres de columna, formato de fecha y separador decimal. En mayo de 2021 cambió la segmentación del crédito y con ella las cuentas de cartera. En enero de 2023 la morosidad del sistema salta de 4,0 % a 6,0 % en un mes, y al revisar las cuentas resultó ser una reclasificación de cartera y no un deterioro real. Además, la morosidad baja casi todos los diciembres por castigos de cartera y vuelve a subir en enero.

## Arquitectura

El pipeline sigue un esquema ELT. Python revisa el portal de la SEPS, descarga solo los archivos nuevos o modificados (compara `ETag`, `Last-Modified` y tamaño) y los carga sin transformar a DuckDB, con un manifiesto de lo descargado. dbt hace el resto dentro de la base, en tres capas: staging tipa y limpia, intermediate asigna cada cuenta contable a un rubro y calcula los indicadores, y los marts dejan dimensiones, hechos y el módulo de riesgos listos para consumir.

Los marts se exportan a Parquet para Power BI y se publican cada mes en un release del repositorio. También salen JSON con agregados para la web, un informe técnico en Quarto y la documentación de dbt en GitHub Pages. Un comando (`python -m coopradar todo`) reconstruye todo desde cero en unos 5 minutos.

## Decisiones clave

### Cargar sin transformar y tipar después

Como el formato cambia entre años, la carga detecta separador, BOM y comillas de cada archivo, unifica los nombres de columna y guarda todos los valores como texto. La conversión de fechas y decimales queda en dbt, donde se puede probar. Si la SEPS cambia el formato otra vez, el cambio queda en un solo lugar.

### Guardar numerador y denominador de cada indicador

La morosidad de un segmento no es el promedio de las morosidades de sus cooperativas. Es la cartera improductiva de todas dividida por la cartera bruta de todas. Por eso cada indicador se guarda con sus dos partes, y cualquier agregado (segmento, sistema, un filtro del dashboard) se calcula como razón de sumas. Las medidas de Power BI hacen lo mismo, así que el dashboard da las mismas cifras que el informe.

### Validar contra las cifras oficiales

Un test de dbt compara 224 valores publicados en 8 boletines de la SEPS (morosidad, cobertura, liquidez, ROA, ROE, eficiencia e intermediación por segmento) con los calculados, con una tolerancia de ±0,10 puntos porcentuales. 205 coinciden a menos de 0,001 pp y 217 quedan dentro de la tolerancia. Los otros 7 vienen de dos cortes en que la base y el boletín difieren en una entidad, y quedaron documentados como excepciones. Otro test comprueba la identidad contable de cada entidad y mes, con una regla distinta para diciembre, cuando el resultado ya se cerró en el patrimonio.

### Seguir la ficha metodológica de la SEPS aunque complique el código

La SEPS calcula el ROA de diciembre sobre el activo de diciembre y el del resto del año sobre el activo promedio. Usé la misma regla para que las cifras fueran comparables con los boletines.

### Comparar con pares y no con umbrales fijos

Las diferencias entre segmentos son grandes, así que las alertas y el puntaje tipo CAMEL se calculan por percentil dentro del grupo de pares de cada mes. El puntaje es analítico y lo presento siempre así, no como una calificación oficial.

### Mover la ejecución mensual a un equipo local

El plan era correr el pipeline en GitHub Actions, pero el portal de la SEPS no acepta conexiones desde los servidores de GitHub. Ahora corre con el Programador de tareas de Windows en un equipo en Ecuador, y GitHub Actions quedó para la integración continua.

### Generar el dashboard como código

El proyecto de Power BI está en formato PBIP, que es texto. Un script de Python escribe el modelo, las medidas y las seis páginas a partir de una sola definición, y valida cada archivo contra los esquemas oficiales de Microsoft. Al revisarlo en Power BI Desktop aparecieron cuatro visuales que decían algo distinto de su título, entre ellos una tarjeta que contaba dos veces a cada entidad. Los arreglos se hicieron en el generador.

## Hallazgos

- Entre 2019 y 2025 la morosidad promedio del sistema pasó de 4,2 % a 8,2 %, el ROA cayó de 1,33 % a 0,41 % y la solvencia aproximada bajó de 14,7 % a 12,0 %. Los gastos de operación pasaron de equivaler al 78 % del margen financiero neto a igualarlo.
- La liquidez subió de 20,4 % a 37,5 %, el máximo de la serie: las cooperativas guardan más efectivo mientras ganan menos.
- La hipótesis de que el sistema se estaba concentrando resultó falsa. El HHI sobre activo nunca superó 424, baja desde 2019 y las grandes no crecieron más rápido que las pequeñas.
- Tampoco se cumplió que el alza de morosidad de 2023 fuera peor en los segmentos pequeños. El segmento 2 tuvo el alza menor.
- Las cooperativas con más microcrédito tienen más morosidad, pero también más margen de intereses.
- El puntaje tipo CAMEL anticipa salidas del sistema: un año antes de dejar de reportar, las entidades que salieron estaban en el percentil 96 de riesgo de su grupo de pares.
- En el escenario severo (la morosidad sube 5 puntos y esa cartera se pierde) ninguna cooperativa queda con patrimonio negativo, pero el 55 % cae por debajo del percentil 10 histórico de solvencia de su segmento.

## Riesgos y cómo los manejé

- Cambios de formato en los archivos: detección de formato por archivo y validación al cargar, con un plan B para colocar archivos a mano.
- Cambios en el catálogo de cuentas: el mapeo de cuentas a rubros tiene fechas de vigencia y se probó con abril de 2021, el último mes de las cuentas que desaparecieron.
- Cooperativas que cambian de segmento: un historial de segmento por tramos, para que cada entidad se compare con sus pares de ese mes.
- Sesgo de supervivencia: las entidades que dejaron de reportar se conservan y se marcan como inactivas. Sin ellas no se habría visto que el puntaje anticipa salidas.
- Bloqueo del portal a descargas automáticas: ocurrió con los servidores de GitHub y se resolvió moviendo la ejecución a un equipo local.
- Publicar datos por error: el repositorio no versiona datos crudos, bases ni Parquet, y un hook bloquea archivos grandes. La web muestra solo agregados por segmento.

## Limitaciones

- La solvencia es una aproximación. La oficial usa patrimonio técnico y activos ponderados por riesgo, que no son públicos.
- Sin datos préstamo a préstamo no hay probabilidades de incumplimiento, cosechas ni matrices de transición.
- El volumen de crédito no identifica a la entidad y queda entre 0,1 % y 6 % por debajo de los boletines de 2026, según el segmento y el mes.
- La reclasificación de enero de 2023 impide medir con precisión cuánto subió la morosidad ese año.
- Los segmentos 4 y 5 no están en la base mensual de estados financieros.
- Las regresiones y correlaciones describen asociaciones, no efectos causales.
