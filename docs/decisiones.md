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
