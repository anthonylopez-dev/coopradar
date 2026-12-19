# Registro de decisiones

Cada entrada anota la fecha, el contexto, la opción elegida y las alternativas descartadas. Las decisiones de la especificación original están resumidas en la sección 22 de `docs/especificacion.md`.

## 2026-12-14. Versión mínima antes de ampliar

Contexto: el plan original avanza fase por fase sobre todo el alcance. El mayor riesgo del proyecto es el mapeo de cuentas contables a indicadores, y con ese orden no se pondría a prueba hasta la fase 5.

Decisión: después de la fase 2 se recorren las fases 3 a 5 solo con estados financieros y cuatro indicadores (morosidad, solvencia, liquidez y ROA), validados contra un boletín de la SEPS y con un mart exportado. Después se amplía.

Descartado: completar cada fase con todo el alcance antes de pasar a la siguiente.

## 2026-12-14. Configuración por etapas

Contexto: la fase 2 puede cambiar nombres de columnas, codificación y formatos, y con ellos partes de la configuración.

Decisión: la fase 1 deja solo lo necesario para empezar (repositorio, entorno, paquete, CLI, pre-commit y CI). `.sqlfluff`, `.env.example` y la configuración de dbt se crean en las fases que los usan.

## 2026-12-14. Power BI en formato PBIP

Contexto: un `.pbix` es un binario de decenas de MB que Git no puede comparar entre versiones y que choca con el límite de 1 MB del hook `check-added-large-files`.

Decisión: el dashboard se guarda como proyecto PBIP (modelo en TMDL y reporte en JSON).

Descartado: versionar el `.pbix`, o guardarlo con Git LFS.

## 2026-12-14. Versiones fijadas en `environment.yml`

Contexto: `conda env export` en Windows incluye paquetes exclusivos de Windows (`vc`, `vs2015_runtime`, `pywin32`), y GitHub Actions corre en Linux.

Decisión: tras la primera instalación correcta, las versiones se fijan a mano en `environment.yml`.

Descartado: `environment.lock.yml` exportado en Windows; `conda-lock` multiplataforma, que sería una dependencia más para un solo archivo.

## 2026-12-14. CI en cada pull request

Contexto: cada fase se integra con un pull request.

Decisión: `.github/workflows/ci.yml` corre pre-commit y pytest en cada pull request y en cada push a `main`. Instala solo el paquete y las herramientas de prueba, no el entorno conda completo.

## 2026-12-14. Repositorio público con licencia MIT

Decisión: el repositorio `coopradar` es público desde el primer commit, con licencia MIT para el código. Los datos de la SEPS no se versionan ni se redistribuyen.

## 2026-12-14. Tolerancia provisional de validación

Contexto: la versión mínima ya se valida contra un boletín, antes de la fase 5.

Decisión: ±0,25 puntos porcentuales absolutos para las razones del sistema y por segmento. Se revisa en la fase 5 con al menos seis cortes.

## 2026-12-14. La web muestra solo agregados

Decisión: los JSON del portafolio web contienen solo agregados por segmento. El detalle por entidad, incluidas las alertas y el puntaje CAMEL, queda en el dashboard.

## 2026-12-15. Carga de archivos anuales con formatos distintos

Contexto: la SEPS publica un zip por año que acumula los meses, no un archivo por mes. El formato cambia entre años: separador `;` o tabulación, con o sin BOM y comillas, nombres de columna distintos, fecha y decimal en dos formatos cada uno. El archivo de 2015 a 2017 de estados financieros trae zips anidados.

Decisión: la extracción trabaja por archivo anual y detecta cambios con `ETag`, `Last-Modified` y tamaño, que se guardan en el manifiesto. La carga detecta el formato de cada archivo, normaliza los nombres de columna y deja los valores como texto; staging interpreta fechas y decimales.

Descartado: convertir los archivos a un formato único antes de cargarlos, porque raw dejaría de reflejar lo que publica la SEPS.

## 2026-12-15. Mezcla de cartera desde estados financieros

Contexto: la base de volumen de crédito no trae RUC ni razón social; solo identifica el segmento.

Decisión: `fct_volumen_credito` queda por mes, segmento, tipo de crédito y geografía. La mezcla de cartera por entidad que necesitan P4 y H2 se calcula con las cuentas 14 de estados financieros, que separan la cartera por tipo de crédito.

## 2026-12-15. Análisis por provincia solo para el crédito

Contexto: volumen de crédito trae provincia, cantón y parroquia de cada operación. Estados financieros no trae la ubicación de la entidad.

Decisión: la pregunta por provincia se responde para la colocación de crédito, y `dim_geografia` sale de volumen de crédito.

Descartado por ahora: ubicar cada entidad con el catastro de la SEPS para desagregar indicadores financieros por provincia.

## 2026-12-15. Cuadratura contable según el mes

Contexto: con datos de 2015 a 2018, 2025 y 2026, la identidad 1 + 4 = 2 + 3 + 5 se cumple de enero a noviembre, pero no en diciembre, cuando el resultado del año ya está cerrado en el patrimonio.

Decisión: el test de cuadratura usa 1 + 4 = 2 + 3 + 5 de enero a noviembre y 1 = 2 + 3 en diciembre, con tolerancia de 1 USD.

## 2026-12-15. Mutualistas en el grupo de pares del segmento 1

Contexto: las mutualistas vienen como `SEGMENTO 1 MUTUALISTA` y son 4 entidades, pocas para que un percentil dentro de su propio grupo diga algo.

Decisión: para percentiles, alertas y puntaje CAMEL cuentan con el segmento 1. En los agregados por segmento siguen apareciendo por separado.

Descartado: un grupo propio de 4 entidades; excluirlas del benchmarking.

## 2026-12-15. Pipeline mensual el día 22

Contexto: la base de estados financieros de un mes se publica hacia el día 15 del mes siguiente (la de diciembre, el 21 de enero). La de volumen de crédito sale el último día del mes siguiente.

Decisión: el flujo mensual corre el día 22. Trae el mes anterior de estados financieros y deja volumen de crédito con dos meses de rezago.

Descartado: dos ejecuciones al mes (días 22 y 3); una sola ejecución el día 3, que retrasa también estados financieros.

## 2026-12-15. Descarga completa en cada ejecución mensual

Contexto: GitHub borra las cachés que llevan 7 días sin usarse, así que con una ejecución mensual la caché de `data/raw` siempre estaría vacía. Todo el histórico pesa unos 664 MB comprimidos en 20 zips.

Decisión: cada ejecución descarga todo el histórico del portal y reconstruye la base desde cero. No se guarda estado entre ejecuciones.

Descartado: guardar los zips en un release de GitHub y bajar del portal solo los que cambiaron, porque añade código y estado para ahorrar una descarga mensual de menos de 1 GB.

## 2026-12-15. Descompresión temporal al cargar

Contexto: los zips de estados financieros pesan 286 MB y descomprimidos ocupan unos 4,4 GB. Con volumen de crédito serían cerca de 10 GB, y el runner de GitHub Actions tiene unos 14 GB libres.

Decisión: `data/raw` guarda solo los zips. `cargar` descomprime cada uno en una carpeta temporal, lo carga a DuckDB y la borra.

Descartado: descomprimir junto al zip y conservar los archivos de texto.

## 2026-12-15. Manifiesto por base y periodo

Contexto: cada base se publica como un archivo por año, y la SEPS vuelve a subir el del año en curso cada mes, a veces con otro nombre.

Decisión: la clave del manifiesto es `base` y `periodo` (el año, `anteriores` o `manual/<nombre>`). Una versión nueva reemplaza la fila del manifiesto, y al cargarla se borran de raw las filas cuyo `_sha256` ya no está en el manifiesto.

Descartado: usar el nombre del archivo como clave, porque un archivo renombrado dejaría en raw las filas de su versión anterior.

## 2026-12-15. `COOPRADAR_DB` relativa a `dbt/`

Contexto: `dbt/profiles.yml` lee `COOPRADAR_DB` desde la carpeta `dbt/`, y el valor por defecto de `.env.example` es `../data/coopradar.duckdb`.

Decisión: `config.py` interpreta una ruta relativa en `COOPRADAR_DB` desde `dbt/`, de modo que Python y dbt abren la misma base con la misma variable. `COOPRADAR_DATA_DIR` sigue siendo relativa a la raíz del repositorio.

## 2026-12-15. ROA como en la ficha de la SEPS

Contexto: la especificación define el ROA como resultado anualizado sobre activo promedio. La ficha metodológica de la SEPS (v3.0) hace lo mismo de enero a noviembre, pero en diciembre divide el resultado del año por el activo de diciembre, y deja el indicador vacío si falta algún mes del promedio.

Decisión: se sigue la ficha, para poder validar contra los boletines. El ROA es NULL de enero a noviembre de 2015 (no hay diciembre de 2014) y en los meses en que una entidad nueva no tiene completo el periodo desde diciembre anterior.

Descartado: activo promedio también en diciembre, que deja una serie homogénea pero no cuadra con los boletines.

## 2026-12-15. Solvencia aproximada con el resultado del año

Contexto: la especificación define la solvencia aproximada como patrimonio / activo (3 / 1). De enero a noviembre la cuenta 3 no incluye el resultado del año, que se cierra en el patrimonio en diciembre, así que 3 / 1 salta cada diciembre. La solvencia oficial usa patrimonio técnico, que no es público.

Decisión: (3 + 5 − 4) / 1 de enero a noviembre y 3 / 1 en diciembre, sin anualizar.

Descartado: 3 / 1 literal; el FK de la ficha, que además resta otros ingresos y cambió de fórmula en marzo de 2025.

## 2026-12-15. División con denominador no positivo

Decisión: un indicador es NULL cuando el denominador es nulo, cero o negativo. Un numerador negativo se conserva.

Descartado: la regla de la ficha de la SEPS, que pone cero cuando el numerador o el denominador no son positivos y confunde "sin dato" con "cero".

## 2026-12-15. Indicadores con numerador y denominador

Contexto: segmento y sistema se calculan como razón de sumas, y Power BI también necesitará agregar por grupos arbitrarios.

Decisión: `fct_indicadores_mensuales` guarda, junto a cada indicador, su numerador y su denominador. Los agregados suman ambos solo para las entidades que tienen denominador.

## 2026-12-15. `mapeo_cuentas.csv` desde la ficha y los datos

Decisión: los códigos salen de la sintaxis de la ficha metodológica v3.0, y cada uno se comprobó contra la base cargada (existe, tiene la descripción esperada y el signo esperado). Las cuentas de la segmentación del crédito anterior a mayo de 2021 llevan `vigente_hasta = 2021-04-30`. Un test de dbt exige que cada código del mapeo exista en `dim_cuenta`.

## 2026-12-15. Esquemas de DuckDB sin prefijo

Decisión: los modelos se crean en los esquemas `staging`, `intermediate`, `marts` y `seeds`, junto a `raw`, con una macro `generate_schema_name` que quita el prefijo del target que dbt añade por defecto. La clave de `dim_entidad` es el RUC.

## 2026-12-15. Validación por segmento con tolerancia de ±0,10 pp

Contexto: la tolerancia provisional era ±0,25 pp sobre el sistema. Los boletines de la SEPS publican totales por segmento, no del sistema. En 8 cortes y 4 segmentos, 88 de los 96 valores de morosidad, liquidez y ROA difieren en menos de 0,001 pp, y fuera de una excepción explicada la mayor diferencia es 0,015 pp.

Decisión: el test compara `agg_indicadores_segmento_mes` con el total de cada segmento y falla por encima de ±0,10 pp, una tolerancia más estricta que detecta antes un error de mapeo. Las diferencias explicadas por la fuente (segmento 2 en diciembre de 2021, por una entidad que falta en la base) se registran en la columna `excepcion` de la seed y el test no las exige.

Descartado: ±0,25 pp sobre el sistema, que habría escondido la diferencia de 0,42 pp de diciembre de 2021.

## 2026-12-15. ROA por segmento sumando entidades

Contexto: la SEPS calcula el ROA de un segmento con el activo total del segmento promediado mes a mes, según la composición de cada mes. Cuando una entidad cambia de segmento durante el año, su activo queda repartido entre los dos segmentos y su resultado se cuenta en el segmento final.

Decisión: se mantiene la razón de sumas por entidad (cada entidad aporta su resultado y su propio activo promedio al segmento del mes de corte). La diferencia con el boletín es de 0,001 a 0,006 pp en octubre de 2026.

## 2026-12-15. `exportar` y `todo`

Decisión: `exportar` copia cada tabla del esquema `marts` a `data/marts/<tabla>.parquet` con compresión zstd. Los JSON para la web se agregan en la fase 10. `todo` ejecuta extraer, cargar, `dbt deps`, `dbt seed`, `dbt build` y exportar; llama a dbt como ejecutable del entorno con `--project-dir` y `--profiles-dir`, así que funciona desde cualquier carpeta.

## 2026-12-15. Informe solo en HTML por ahora

Contexto: Quarto no está instalado y el PDF necesita además una distribución de LaTeX.

Decisión: `informe/` es un proyecto Quarto con un solo documento, `informe.qmd`, sin código ejecutable (las cifras se escriben a partir de los resultados validados). Se renderiza a HTML; el PDF se agrega en la fase 9, junto con los gráficos generados desde los marts.

## 2026-12-15. Grano de `fct_volumen_credito`

Contexto: volumen de crédito trae, además de los créditos de la cartera 14, diferimientos por la emergencia sanitaria de 2020, reprogramaciones, cartera adquirida de entidades liquidadas y aplicaciones de resoluciones, cada una como original o novada. Trae también diez columnas descriptivas más (actividad económica, sexo, edad, instrucción, rangos de monto y plazo, destino, tipo de persona).

Decisión: el grano es mes × segmento × tipo de operación × estado de la operación × tipo de crédito × cantón (401 110 filas). Para medir crédito nuevo se filtra la cartera 14. Las demás columnas quedan en `stg_seps__volumen_credito`; si un análisis las necesita, se agrega un hecho aparte.

Descartado: dejar solo la cartera 14, que pierde los diferimientos de 2020 (útiles para H5); un hecho con todas las columnas, cerca de 10 millones de filas para Power BI.

## 2026-12-15. Geografía a nivel de cantón

Contexto: el código DPA identifica el cantón en todos los años, pero la parroquia solo desde 2021 (antes trae 4 dígitos, y en 2015 y 2016 sin el cero inicial).

Decisión: `dim_geografia` y `fct_volumen_credito` van a nivel de cantón, con el cero inicial restituido. El código `-99` de 2015 y 2016 ("NO DEFINIDO") pasa a `0000`. La parroquia queda en staging.

Descartado: grano de parroquia desde 2021, que mezcla dos niveles en la misma serie.

## 2026-12-15. Homologación de tipos de crédito

Contexto: la segmentación del crédito cambió en mayo de 2021, y en 2015 y 2016 "Vivienda" y "Microcrédito" todavía no tenían los nombres actuales.

Decisión: la seed `homologacion_tipo_credito.csv` asigna cada tipo publicado a una categoría estable. "Comercial prioritario" y "comercial ordinario" pasan a productivo, "consumo prioritario" y "ordinario" a consumo, y "Vivienda" (2015 y 2016) a inmobiliario. Un test exige que cada tipo de la base esté en la seed.

## 2026-12-15. Segmentos 4 y 5 fuera de volumen de crédito

Contexto: la base de volumen de crédito trae filas del segmento 5 en 2023 y 2024, aunque el alcance es segmentos 1, 2, 3 y mutualistas.

Decisión: staging excluye los segmentos 4 y 5. Un test de relaciones contra `dim_segmento` hace fallar el build si aparece cualquier otro valor.

## 2026-12-15. Staging de volumen de crédito como tabla

Contexto: la especificación materializa staging como vista. `stg_seps__volumen_credito` agrega unos 10 millones de filas, y como vista cada modelo y test repetía la agregación (60 a 140 segundos por test).

Decisión: ese modelo se materializa como tabla. El build completo pasó de más de 3 minutos a 1 minuto. Un test compara las operaciones y montos de raw, staging y `fct_volumen_credito`.

## 2026-12-15. Volumen de crédito por debajo de sus boletines

Contexto: comparada con los boletines de volumen de crédito de enero a octubre de 2026, la base descargable queda por debajo en todos los segmentos. El boletín del segmento 1 incluye además a la CONAFIPS y a la Caja Central FINANCOOP, que la base no trae.

Decisión: se usa la base tal como se publica y la diferencia se documenta en `docs/fuentes.md` y en el informe. Sin el identificador de entidad no se puede reconstruir el faltante, que se reparte entre todas las actividades y no altera la composición por tipo de crédito o provincia. No hay test contra estos boletines; el test de cuadre con raw garantiza que el pipeline no pierde filas.

## 2026-12-15. ROE como en la ficha de la SEPS

Contexto: igual que con el ROA, la ficha calcula el ROE de enero a noviembre sobre el patrimonio promedio y en diciembre sobre el patrimonio de diciembre sin el resultado del año.

Decisión: se sigue la ficha, con NULL si falta un mes del promedio. El ROE por segmento coincide con los boletines dentro de 0,035 pp.

## 2026-12-15. Eficiencia con margen financiero no positivo

Contexto: la ficha calcula el grado de absorción también cuando el margen financiero neto es negativo, lo que da razones negativas sin lectura clara.

Decisión: se mantiene la regla general: NULL si el denominador es nulo, cero o negativo. No afecta a los agregados por segmento, cuyo margen es positivo.

## 2026-12-15. Crecimiento como variación sobre el año anterior

Decisión: el crecimiento interanual se guarda con numerador = saldo actual − saldo de hace doce meses y denominador = saldo de hace doce meses, para que la razón de sumas de segmento y sistema sea el crecimiento del agregado de las entidades presentes en los dos meses. La cartera se mide bruta (14 − 1499) y los depósitos con la cuenta 21.

## 2026-12-15. Mezcla de cartera por posición en la cuenta 14

Contexto: las cuentas 1401 a 1472 van en bloques de 8 por estado, y dentro de cada bloque la posición indica el tipo de crédito (ficha metodológica, indicadores 5 a 17).

Decisión: cada cuenta se asigna en `mapeo_cuentas.csv` a una de las seis categorías de `homologacion_tipo_credito.csv`. Un test exige que las seis carteras sumen la cartera bruta de cada entidad y mes, con la excepción conocida de febrero de 2015.

## 2026-12-15. `fct_concentracion` por ámbito

Decisión: una fila por mes y ámbito, donde el ámbito es cada segmento (las mutualistas por separado) o `SISTEMA`. HHI y participación de las 5 y 10 mayores, sobre activo y sobre cartera bruta. La participación de las mayores se calcula como su saldo sumado sobre el total, no como suma de participaciones, para evitar errores de punto flotante.

## 2026-12-15. Validación de los nuevos indicadores

Decisión: `validacion_boletines.csv` suma cobertura, ROE, eficiencia e intermediación (224 valores en total). El segmento 3 de abril de 2021 queda como excepción en cobertura e intermediación: la base tiene una entidad más que el boletín, y en razones mayores a 1 esa entidad pesa más de 0,10 pp.

## 2026-12-15. Lista de indicadores en una macro

Decisión: la macro `indicadores()` lista los indicadores de `fct_indicadores_mensuales`. El hecho y los agregados recorren esa lista, así que un indicador nuevo se agrega en `int_indicadores_entidad_mes` y en la macro, y los agregados lo incluyen solos.

## 2026-12-15. Fechas de los eventos

Contexto: la especificación nombra tres periodos de estrés (pandemia 2020–2021, alza de morosidad 2022–2023, crisis energética 2024) sin fechas exactas, y `dim_tiempo` asigna un solo evento por mes.

Decisión: `eventos.csv` usa, sin solapamientos:

- pandemia: del 16 de marzo de 2020 (estado de excepción) a diciembre de 2021; los diferimientos de cuotas aparecen en volumen de crédito de marzo a agosto de 2020.
- alza_morosidad: de diciembre de 2022 a diciembre de 2023, cuando la morosidad del sistema pasa de 4 % a 7 %.
- crisis_energetica: de abril a diciembre de 2024, por los racionamientos de energía eléctrica.

Un test impide que los eventos se solapen. Las fechas se pueden ajustar en la fase 6 si el análisis de P2 lo pide.

## 2026-12-15. Percentiles de pares en formato largo

Decisión: `int_percentiles_pares` tiene una fila por entidad, mes e indicador, con el valor, el `percent_rank` ascendente dentro del grupo de pares y mes, y el número de pares. La dirección del riesgo (alto o bajo es peor) se aplica en `fct_alertas_riesgo` con `umbrales_alertas.csv`. El modelo lee `dim_segmento` para el grupo de pares.

## 2026-12-15. `fct_saldos_mensuales` como tabla completa

Contexto: la especificación permite materializar `fct_saldos_mensuales` como incremental si el rendimiento lo exige.

Decisión: tabla completa. La base DuckDB se reconstruye desde cero en cada ejecución, así que un modelo incremental no ahorraría nada. Se construye en unos 30 segundos y su Parquet pesa 39 MB.

## 2026-12-15. Historial de segmento por tramos

Decisión: `int_entidad_segmento_historial` agrupa los meses consecutivos que una entidad reportó en el mismo segmento; un mes sin reporte no corta el tramo si la entidad vuelve en el mismo segmento. `valido_hasta` es el último mes reportado del tramo y `dim_entidad_segmento.es_actual` marca el tramo que llega al último corte. Un test exige que cada mes reportado caiga en un solo tramo con el mismo segmento.

## 2026-12-15. Indicadores con alerta y su dirección de riesgo

Contexto: la especificación agrupa los indicadores de riesgo por tipo (crédito, liquidez, solvencia, concentración, rentabilidad y eficiencia) e incluye la mezcla de cartera de consumo y microcrédito.

Decisión: `umbrales_alertas.csv` incluye morosidad, mezcla de microcrédito y de consumo, intermediación y eficiencia como riesgosos cuando son altos, y cobertura, liquidez, solvencia, ROA y ROE cuando son bajos. La concentración (HHI) es del sistema o del segmento, no de la entidad, y no tiene semáforo. El crecimiento no lleva alerta porque su lectura de riesgo depende del contexto.

## 2026-12-15. Puntaje CAMEL por quintil de riesgo

Decisión: cada indicador se puntúa con 1 + ⌊percentil de riesgo × 5⌋ (tope 5) dentro del grupo de pares y mes. El componente A es el promedio de morosidad y cobertura. El compuesto usa los pesos de `var('pesos_camel')`, iguales por defecto, y es NULL si falta un componente (por ejemplo, el ROA de 2015 hasta noviembre).

## 2026-12-15. Sensibilidad por segmento con umbral histórico del segmento

Decisión: `fct_sensibilidad_solvencia` estresa cada entidad y agrega por segmento (las mutualistas por separado). El percentil 10 histórico se calcula sobre la solvencia aproximada de todas las entidades y meses del segmento. Escenarios iniciales: la morosidad sube 2 y 5 puntos con severidad del 100 %.

## 2026-12-15. Paréntesis en la macro `dividir`

Contexto: la macro no ponía paréntesis a sus argumentos, así que con una expresión compuesta como `patrimonio - perdida` dividía con la precedencia equivocada. Los indicadores no estaban afectados (siempre se le pasaban columnas o sumas), pero el conteo de entidades bajo el percentil 10 de la sensibilidad daba cero.

Decisión: la macro envuelve numerador y denominador entre paréntesis, y un test de regresión comprueba la precedencia y el NULL con denominador no positivo.

## 2026-12-15. Quiebre de enero de 2023 y estacionalidad de diciembre

Contexto: la morosidad del sistema salta 2 puntos entre diciembre de 2022 y enero de 2023 por una reclasificación de cartera por vencer a cartera que no devenga intereses, y baja casi todos los diciembres.

Decisión: el análisis trata enero de 2023 como quiebre estructural de la serie de morosidad y compara meses iguales entre años (o promedios anuales) para no confundir la estacionalidad de diciembre con una tendencia. Ver `docs/fuentes.md`.

## 2026-12-15. Quarto instalado con winget

Decisión: Quarto 1.11.9 se instaló con `winget install Posit.Quarto` (instalador MSI oficial, en todo el equipo; la instalación por usuario no está disponible). Los análisis se renderizan con `QUARTO_PYTHON` apuntando al Python del entorno `coopradar`. El informe se renderiza a HTML sin errores.

## 2026-12-15. Paleta de los gráficos

Contexto: la especificación pide la misma paleta en el análisis y en el dashboard, con el verde esmeralda como color principal.

Decisión: esmeralda `#00876c`, naranja `#d65a1f` y azul `#257de0` para los segmentos 1, 2 y 3, y gris `#8a8a8a` para las mutualistas. El trío pasa todas las pruebas de separación para daltonismo (todas las parejas) y de contraste 3:1 sobre fondo blanco. Con cuatro colores ninguna combinación pasa todas las parejas, así que las mutualistas van en gris y siempre con su nombre. El semáforo usa la paleta de estado fija (verde, amarillo, rojo), siempre con etiqueta. Las líneas se rotulan al final en lugar de usar leyenda.

## 2026-12-15. Convenciones del análisis

Decisión:

- Los análisis leen los marts en Parquet (`data/marts/`) con Polars, convirtiendo los `DECIMAL` a `Float64` para que las razones no se trunquen.
- Las comparaciones entre años usan promedios anuales (razón de sumas de los meses del año) o meses iguales, por la estacionalidad de diciembre; enero de 2023 se trata como quiebre de la serie de morosidad.
- Las cifras del texto se calculan en línea (`{python}`) y los veredictos de las hipótesis se escriben según el resultado de cada prueba, para que sigan siendo correctos cuando los datos se actualicen.
- P5 usa K-means sobre nueve rasgos estandarizados y recortados a ±3 desviaciones; el número de perfiles es el de mejor silueta entre 3 y 6, y el nombre de cada perfil sale de sus dos rasgos más alejados del promedio.
- H5 se contrasta con una regresión de la morosidad mensual del sistema (tendencia, pandemia, después de la pandemia, quiebre de 2023 y diciembre) con errores estándar HAC.

## 2026-12-15. Dashboard generado como código

Contexto: el dashboard va en formato PBIP. El modelo (TMDL) y el reporte (PBIR) son texto, así que se pueden generar y revisar como código.

Decisión: `dashboard/generar_pbip.py` escribe el tema, los fondos, el modelo semántico y el reporte desde una sola definición de tablas, relaciones, medidas, páginas y visuales. Las columnas del modelo se leen del esquema de los Parquet exportados, y los identificadores (`lineageTag`, nombres de relaciones) son UUID deterministas, así que regenerar sin cambios produce archivos idénticos. Una vez que el reporte se edite en Power BI Desktop, Desktop pasa a ser la fuente de verdad.

Versiones de esquema: PBIR 4.0 (`definition.pbir`), versión de definición 2.0.0, `report` 3.0.0, `page` 2.0.0 y `visualContainer` 2.0.0, compatibles con Power BI Desktop 2.159 (octubre de 2026). El reporte declara solo el tema propio, sin tema base, para no depender de los archivos de temas de Desktop.

Validación: cada JSON se valida contra el esquema oficial que declara (repositorio público `microsoft/json-schemas`) y un chequeo propio confirma que cada tabla, columna y medida usada por un visual existe en el TMDL. El TMDL no tiene validador disponible fuera de Desktop.

## 2026-12-15. Alcance del modelo de Power BI

Decisión: el modelo carga las dimensiones y los hechos que usan las páginas. No carga `fct_saldos_mensuales` (33 millones de filas sin uso en el dashboard), `dim_cuenta`, `dim_entidad_segmento` ni los agregados de dbt: las medidas recalculan segmento y sistema con razón de sumas a partir de los numeradores y denominadores de `fct_indicadores_mensuales`, que dan las mismas cifras validadas. Las tarjetas usan medidas "(último mes)" que toman el último mes del rango de fechas filtrado.

## 2026-12-15. Paleta del dashboard

Contexto: el dashboard va sobre fondo oscuro, y la paleta de los análisis está validada sobre blanco.

Decisión: los mismos tres tonos, aclarados (`#1fb58f`, `#e8743b`, `#4a9af0`), que pasan todas las pruebas de daltonismo y contraste sobre el panel `#15201e`; gris `#9c9c9c` para las mutualistas y la paleta de estado fija para el semáforo.

## 2026-12-15. Formato inicial de los JSON web

Contexto: la fase 8 pide que el flujo mensual actualice `exports/web`, y el formato de esos JSON estaba previsto para la fase 10.

Decisión: `exportar` escribe ya los seis archivos de la sección 18 con un formato simple: listas de registros (uno por línea, para que el historial de Git muestre qué cambió cada mes), fechas ISO, razones con seis decimales y solo agregados por segmento o sistema. `metadatos.json` lleva la versión del pipeline, el primer y el último mes de datos y la fecha de actualización. En la fase 10 el formato se puede ajustar a lo que necesite la web.

## 2026-12-15. Flujo mensual

Decisión: `pipeline_mensual.yml` sigue la sección 17, sin la caché de `data/raw` (se descarga todo cada mes), con `concurrency` para no solapar ejecuciones, un límite de 90 minutos y un `git pull --rebase` antes de subir el commit de `exports/web`, por si `main` cambió durante la ejecución.

## 2026-12-15. Pipeline mensual en el equipo del autor

Contexto: la primera ejecución de `pipeline_mensual.yml` en GitHub Actions falló al conectarse con el portal. Un flujo de diagnóstico confirmó que `estadisticas.seps.gob.ec`, `data.seps.gob.ec` y `www.gob.ec` agotan el tiempo de conexión desde los runners de GitHub por los puertos 443 y 80, mientras que desde un equipo en Ecuador responden. Es el riesgo "el portal bloquea descargas automáticas" de la especificación.

Decisión: el pipeline corre en el equipo del autor con el Programador de tareas de Windows (`scripts/programar_tarea_mensual.ps1`), el día 22 a las 08:17 y apenas el equipo esté disponible si estaba apagado. El comando `mensual` ejecuta `todo` y `publicar` y deja un log en `data/logs/`. `publicar` sube los Parquet al release `datos-latest` y versiona `exports/web` en `main`, solo si la rama es `main` y no hay otros cambios sin confirmar. Se elimina `pipeline_mensual.yml`; GitHub Actions queda para la CI. `data/raw` y la base DuckDB se conservan en el equipo, así que cada mes solo se descarga lo nuevo o modificado.

Descartado: un runner propio de GitHub Actions en el equipo (GitHub lo desaconseja en repositorios públicos, porque un pull request externo podría ejecutar código en él, y una ejecución con el equipo apagado se pierde); descargar en el equipo y procesar en la nube (obliga a redistribuir los archivos crudos de la SEPS, lo que se descartó al empezar).

## 2026-12-15. Revisión del dashboard en Power BI Desktop

Contexto: al abrir el PBIP en Power BI Desktop 2.159, el modelo cargó sin errores y las seis páginas se dibujaron, pero cuatro visuales decían algo distinto de su título.

Decisiones, todas en `dashboard/generar_pbip.py`, que sigue siendo la fuente de verdad (el reporte no se guardó desde Desktop):

- La tarjeta de entidades bajo el percentil 10 histórico sumaba los dos escenarios de sensibilidad y contaba dos veces a cada entidad (182 de 206). Ahora muestra solo el escenario severo (114, el 55 % que reporta el análisis).
- La distribución del puntaje CAMEL contaba entidad-mes de todo el rango y ahora cuenta las entidades del último mes.
- La matriz de semáforos usa una medida por color, en el orden verde, amarillo y rojo, sin totales. Con el semáforo como columna, el orden era alfabético.
- En benchmarking, valor, percentil y semáforo quedan en blanco si no hay una sola cooperativa elegida (antes mostraban un promedio de percentiles de 0,50) y toman el último mes que reportó la entidad dentro del rango. Así, una cooperativa que salió del sistema muestra sus indicadores antes de salir en vez de una página vacía.
- La composición del crédito tiene seis categorías y el tema solo cuatro colores de serie, así que microcrédito y productivo salían en gris. Cada categoría lleva ahora un color fijo: consumo, microcrédito y productivo con los tres colores de serie y las demás en grises.
- Las provincias se ordenan por monto, y los percentiles de benchmarking de mayor a menor riesgo.
- Los gráficos de líneas usan la página oculta como tooltip. En PBIR eso requiere `pageBinding` de tipo `Tooltip` en la página y `visualTooltip` con tipo `Canvas` en cada visual. Con `ReportPage` como tipo, Desktop ignora la página.
- Filtros y leyendas usan nombres legibles (Periodo, Segmento, Cooperativa, Tipo de crédito) mediante `displayName` en el visual, sin renombrar columnas del modelo.

Video: el equipo no tiene ffmpeg ni otro codificador de video, y agregar uno solo para esto sería una dependencia nueva. El recorrido se grabó como fotogramas de la ventana de Power BI y se armó con Pillow en un GIF de 960 px y 36 s (0,4 MB), que cabe bajo el límite de 1 MB del hook y GitHub muestra en el README. Si hace falta un MP4 para otra plataforma, se puede convertir el GIF.

## 2026-12-15. Informe completo y sitio en GitHub Pages

Contexto: la fase 9 pide el informe en HTML y PDF, con gráficos generados desde los marts, y los dbt docs publicados en GitHub Pages.

Decisiones:

- El informe sigue la estructura de la sección 19. Sus gráficos se generan con matplotlib y las funciones de `analisis/comun.py` (lectura de marts, paleta y estilo), así que se ven igual que en los análisis. En el PDF las figuras van como vectores. Las cifras del texto son las de octubre de 2026 y se revisan a mano cuando se actualiza el informe.
- El diccionario de datos del anexo sale de las descripciones de `dbt/models/marts/_marts.yml` y del número de filas de cada Parquet, y las consultas clave se leen de los archivos del repositorio. Así el anexo no se desactualiza cuando cambia un modelo.
- El sitio de GitHub Pages se publica desde la rama `gh-pages`: el informe en la raíz, su PDF en `informe.pdf` y los dbt docs (`dbt docs generate --static`, un solo HTML) en `dbt/`. Cada publicación reemplaza la rama con un único commit, para que las versiones anteriores del HTML (unos 6 MB entre los dos) no se acumulen en el historial.
- `python -m coopradar documentar` compila y publica el sitio. Solo corre en `main` y se ejecuta a mano: el informe tiene cifras escritas en el texto, así que regenerarlo cada mes dentro de `mensual` mezclaría gráficos nuevos con un texto de otro mes.

Descartado: publicar Pages con GitHub Actions (necesita los datos, y el portal de la SEPS no acepta conexiones desde los servidores de GitHub); versionar el sitio compilado en `main` (cada actualización sumaría varios MB al historial).

## 2026-12-15. Caso de estudio antes del portafolio

Contexto: la fase 10 pide los JSON finales para la web y el texto del caso de estudio, pero el portafolio web todavía no existe.

Decisión: el texto del caso de estudio queda en `docs/caso_estudio.md`, listo para adaptarlo al portafolio. Los JSON de `exports/web` mantienen el formato inicial de la fase 8, que el pipeline actualiza cada mes, y se ajustan cuando se diseñe la web y se sepa qué gráficos van a usar.

Descartado: rediseñar ahora los JSON para una web hipotética, porque el formato depende de la librería de gráficos y del diseño que se elijan.

## 2026-12-15. RUC como clave de `dim_entidad` y rubro fuera de `dim_cuenta`

Contexto: la sección 11 pedía una clave subrogada en `dim_entidad` y una columna `rubro` en `dim_cuenta`.

Decisión: `dim_entidad` usa el RUC como clave. Es estable, lo traen todas las filas de la SEPS y los hechos ya lo usan, así que una clave subrogada sería una columna más que traducir en cada join. `dim_cuenta` no tiene `rubro` porque una cuenta puede pertenecer a varios rubros (56 de las 103 cuentas del mapeo; la 14, por ejemplo, entra en la cartera bruta y en la intermediación). La relación entre cuentas y rubros, con su signo y su vigencia, queda en `mapeo_cuentas.csv`.

Descartado: una columna `rubro` con un solo valor por cuenta, que perdería información; una tabla puente cuenta-rubro como mart, que repetiría la seed sin uso en el dashboard ni en los análisis.

## 2026-12-15. Cifras del informe desde los análisis

Contexto: las cifras del texto del informe estaban escritas a mano, así que envejecían con cada mes nuevo. Al revisarlas, el rango del HHI ("entre 355 y 421") ya no coincidía con la serie (333 a 424).

Decisión: cada análisis de `analisis/` guarda sus cifras clave en `data/resultados/pN.json` (no se versiona) y el informe las lee, junto con conteos que toma de la base y los marts. Las frases que dependen del resultado de una prueba (aceptar o rechazar una hipótesis, si el puntaje anticipa salidas) se escriben según ese resultado. El último año completo se calcula (`ultimo_anio_completo()`) en lugar de fijar 2025. `documentar` compila primero los análisis y después el informe. Los hechos históricos que no cambian con los meses nuevos (formatos de 2015 a 2023, el quiebre de enero de 2023, las diferencias explicadas de la validación) siguen escritos en el texto. Los gráficos que comparten el informe y los análisis están en `analisis/comun.py`.

Descartado: recalcular las cifras dentro del informe, que duplicaría los análisis y podría dar resultados distintos a los suyos.

## 2026-12-15. Orden de columnas en los análisis

Contexto: al guardar los resultados de P2, dos compilaciones dieron H1 con signos opuestos. El código renombraba por posición las columnas de un `pivot` sobre la fecha, y ese orden depende del orden de las filas, que un `join` de Polars no garantiza: noviembre de 2022 y noviembre de 2023 podían quedar intercambiados, y con ellos el veredicto.

Decisión: P2 une los dos cortes por nombre de columna, y P4 y P5 toman el segmento de cada entidad con `sort_by("fecha_corte").last()` en lugar de `last()` sin orden. Dos compilaciones seguidas de los análisis dan ahora resultados idénticos. El informe publicado antes de este cambio tenía el veredicto correcto (H1 rechazada).

## 2026-12-15. Rediseño del dashboard

Contexto: en el dashboard un mismo color significaba cosas distintas según la página (el verde era el segmento 1, el consumo y la serie del sistema), los filtros eran las cajas por defecto, había paneles con mucho espacio vacío y la tabla de semáforos daba casi el mismo conteo en cada indicador, porque el semáforo deja por construcción cerca del 10 % de cada grupo en rojo.

Decisiones, todas en `dashboard/generar_pbip.py`:

- Paleta nueva, validada con el script de dataviz sobre el color del panel: un color fijo por segmento en todo el reporte (verde agua, azul y naranja; mutualistas en gris con su nombre), el sistema en el color del texto y los tipos de crédito en otra familia (magenta, amarillo y gris). Fondo de tinta neutra en lugar del verde oscuro.
- Los títulos, subtítulos, leyendas y etiquetas de los filtros se dibujan en la imagen de fondo con márgenes fijos. Los visuales no llevan título ni la barra de iconos.
- Tarjetas, calendario de calor, pendientes 2019 frente al último año completo, sensibilidad por segmento, ficha y posición de la entidad, y el tooltip son medidas DAX que devuelven un SVG en un visual de imagen. En una tabla, el SVG quedaba con barras de desplazamiento y la fila de encabezado tapaba los títulos; el visual de imagen, con la medida como URL y sin relleno, lo muestra a tamaño exacto.
- Las líneas por segmento usan una medida por segmento (y una para el sistema) para fijar el color y el grosor de cada serie. Los periodos de estrés son columnas en un eje oculto del mismo gráfico.
- En Riesgos, la tabla de semáforos y la matriz de componentes CAMEL (que promedia casi 3 en todo, por la misma razón) se reemplazan por el porcentaje de entidades de cada grupo de pares que empeoraron cada indicador en 12 meses, que sí cambia entre grupos e indicadores.

Revisión: el reporte se abrió en Power BI Desktop 2.159, los datos se cargaron con un comando de actualización por el motor local y cada medida SVG se ejecutó con consultas DAX; las páginas se capturaron con la ventana de Desktop.

Descartado: visuales personalizados (Deneb) y un mapa por provincia, que agregan dependencias; la tarjeta nueva de Power BI para los KPI, que no permite dibujar el cambio y la tendencia con la misma precisión.

## 2026-12-15. El dashboard lee los marts del release

Contexto: el PBIP no guarda los datos (el caché de Power BI no se versiona), así que quien clonaba el repositorio tenía que correr el pipeline completo, que necesita acceso al portal de la SEPS, o descargar los Parquet a mano y cambiar la ruta.

Decisión: el parámetro `RutaMarts` apunta por defecto a `https://github.com/anthonylopez-dev/coopradar/releases/download/datos-latest/`, donde el pipeline mensual publica los Parquet. Cada consulta lee de la web si el parámetro empieza con `http` y de la carpeta local si no. La descarga pasa por `Binary.Buffer` porque `Parquet.Document` no lee un flujo. Abrir el proyecto y actualizar basta para ver el último mes publicado (unos 16 MB, acceso anónimo).

Descartado: versionar el caché de Power BI (`cache.abf`), que metería datos en el repositorio y cambiaría cada mes.

## 2026-12-15. Rediseño del informe web

Contexto: el HTML del informe usaba el tema por defecto de Quarto, con casi todo en prosa, las cifras clave dentro de párrafos largos y tablas sin estilo. No compartía nada con la identidad del dashboard, y los segmentos 2 y 3 tenían los colores cruzados entre ambos (en el informe el 2 era naranja y el 3 azul).

Decisiones:

- Tema propio (`informe/estilo.scss` y `informe/oscuro.scss`) con modo oscuro predeterminado, sobre el mismo fondo tinta del dashboard, y modo claro a un clic. Los gráficos se dibujan dos veces (`en_dos_modos` en `analisis/comun.py`, con `renderings: [light, dark]` en la celda) y la página muestra la versión del modo activo; el PDF usa la clara.
- Una sola familia tipográfica, Geist, y Geist Mono para rutas y código, también en los gráficos. Los archivos (licencia OFL) están en `informe/fuentes/`: el CSS con el subconjunto latino en base64 para que el HTML siga siendo un solo archivo, y los TTF para matplotlib.
- Sin color de acento: los enlaces van en el color del texto, subrayados. El único color de la página es el de los datos.
- Columna de lectura de 700 px; figuras de hasta 860 px. Barra superior fija con los enlaces al repositorio, el dashboard, los dbt docs y el PDF, y el botón de modo. Minimapa lateral en lugar del índice (índice plegable en pantallas estrechas), cifras clave del resumen en tarjetas, citas destacadas calculadas desde los datos y franja de metadatos con el periodo.
- Los segmentos usan en el informe y en los análisis el mismo orden de colores que el dashboard (verde, azul y naranja). Los gráficos que usan colores de segmento para otra cosa (concentración, mezcla de crédito, sensibilidad) los conservan.
- `pct()` separa la cifra del signo con `&nbsp;`, para que "8,2 %" no quede partido entre dos líneas. El carácter U+00A0 no sirve: Quarto lo escribe como `\xa0` literal.
- La numeración de secciones queda sin punto final ("1 Resumen ejecutivo"), como en ISO 2145.

Descartado: un tema de Bootstrap de la galería de Quarto, que no resuelve la jerarquía; gráficos interactivos con Plotly, que obligarían a mantener una versión estática para el PDF; fondo transparente en los gráficos, porque el texto de los ejes no se lee igual en los dos modos.

## 2026-12-16. Diseño del PDF del informe

Contexto: el PDF usaba la plantilla de LaTeX de Quarto sin cambios. El texto iba en Latin Modern y los títulos en otra sans, mientras los gráficos ya usaban Geist. El índice compartía la primera página con el título y se desbordaba a la segunda, los gráficos fijos en su lugar (`fig-pos: H`) dejaban medias páginas vacías y los enlaces iban en azul.

Decisiones:

- El PDF sigue en LaTeX y toma la identidad de la web en el modo claro. El estilo está en `informe/pdf.tex`, y lo que LaTeX no resuelve solo (separadores y encabezados de tabla) en el filtro `informe/pdf.lua`. La web no cambia.
- Geist en todo el documento y Geist Mono en el código, con `lualatex` y `fontspec` sobre los TTF de `informe/fuentes/`. Se agrega `GeistMono-400.ttf` (OFL), porque Geist Mono solo estaba en el CSS como woff2, que LaTeX no lee. Geist no tiene cursiva: la cursiva es la redonda inclinada.
- Portada propia sin número de página: título en mayúsculas, subtítulo y la misma franja de metadatos de la web (autor, publicado, periodo y alcance), con la nota sobre el origen de las cifras. El índice va en su propia página, numerada en romanos, y el resumen empieza en la página 1. La portada y el índice se escriben en el cuerpo con una celda de Python, porque la fecha y el periodo se calculan.
- Títulos con el número en gris y sin punto final, con menos espacio que el predeterminado de KOMA. El español de babel agrega ese punto y pone cuadrados en las listas; `pdf.tex` restaura el formato al abrir el documento.
- Tarjetas de cifras clave en el resumen, cita destacada con una raya a la izquierda, separadores de tres puntos, encabezados de tabla en mayúsculas pequeñas grises, pies de figura en gris, enlaces sin color y una cabecera con la marca y la sección actual.
- Los gráficos se acomodan arriba o abajo de la página (`fig-pos: htbp`), y las páginas de solo figuras empiezan arriba.

Descartado: pasar el PDF a Typst, que da más control del diseño pero obliga a rehacer la configuración y revisar de nuevo tablas, anexos y referencias; imprimir la web a PDF desde el navegador, que no numera las páginas del índice y haría depender `documentar` de Edge.

## 2026-12-18. JSON finales para la web

Contexto: el portafolio web lee los JSON de `exports/web` cada vez que se compila, y con eso los gráficos y las fechas del último corte se actualizan solos. Tres cifras del caso de estudio seguían escritas a mano en la web: los saldos de estados financieros (32 959 477), las filas de volumen de crédito (10 291 641) y las entidades (242). Las dos primeras crecen cada mes.

Decisión: `metadatos.json` suma tres campos. `filas_estados_financieros` cuenta las filas de `fct_saldos_mensuales` y `entidades`, las de `dim_entidad`. `filas_volumen_credito` cuenta las de `raw.volumen_credito`, tal como llegan de la SEPS: `fct_volumen_credito` ya está agregada y el caso de estudio habla de filas descargadas. Los demás JSON conservan el formato de la fase 8, porque la web usa la serie del sistema y la sensibilidad del último mes sin cambios.

Descartado: exportar el resultado de la validación contra los boletines (217 de 224). Solo cambia cuando se agregan boletines a `validacion_boletines.csv`, y calcularlo fuera de dbt duplicaría la tolerancia que hoy está en `dbt_project.yml`.

## 2026-12-19. Escenarios de 1 a 8 puntos para la prueba de estrés de la web

Contexto: la prueba de estrés del caso de estudio en la web tenía dos botones, uno por escenario del seed (`moderado`, +2 pp, y `severo`, +5 pp). Un deslizador deja ver cómo cae la solvencia punto a punto, pero necesita un escenario por cada valor.

Decisión: `escenarios_sensibilidad.csv` pasa a tener ocho escenarios, de 1 a 8 puntos de alza de la morosidad, todos con severidad del 100 %. Los de 2 y 5 puntos conservan los nombres `moderado` y `severo`, porque el informe, el análisis de riesgos y el dashboard los filtran por nombre; los nuevos se llaman `alza_Npp`. `riesgos_resumen.json` suma `aumento_morosidad_pp` a cada fila de sensibilidad, leído del seed al exportar, para que la web no dependa de los nombres. Un test de dbt impide repetir el aumento. La tabla del análisis de riesgos sigue mostrando solo los dos escenarios de referencia. `riesgos_resumen.json` pasa de 0,36 a 1,3 MB; la web lo lee solo al compilarse.

Descartado: renombrar todos los escenarios por su aumento (`alza_2pp`, `alza_5pp`), que obligaba a cambiar el informe, el análisis y las medidas del dashboard sin mejorar el resultado; agregar la columna del aumento a `fct_sensibilidad_solvencia`, que cambia el esquema del mart para algo que solo necesita la exportación.
