# Coop Radar

[Español](#español) · [English](#english)

![Recorrido por el dashboard de Power BI](dashboard/capturas/recorrido.gif)

## Español

Coop Radar descarga cada mes los estados financieros y el volumen de crédito que publica la Superintendencia de Economía Popular y Solidaria (SEPS) y calcula, desde las cuentas contables, los indicadores de morosidad, liquidez, solvencia, rentabilidad y eficiencia de las cooperativas de ahorro y crédito del Ecuador desde 2015. Con esos indicadores compara cada entidad con su grupo de pares y marca señales tempranas de deterioro.

- [Informe técnico](https://anthonylopez-dev.github.io/coopradar/) ([PDF](https://anthonylopez-dev.github.io/coopradar/informe.pdf))
- [Documentación de dbt](https://anthonylopez-dev.github.io/coopradar/dbt/): modelos, columnas, tests y linaje
- [Dashboard de Power BI](dashboard/): proyecto PBIP y [capturas](dashboard/capturas/)
- [Marts en Parquet](https://github.com/anthonylopez-dev/coopradar/releases/tag/datos-latest), actualizados cada mes
- [Caso de estudio](docs/caso_estudio.md): problema, decisiones clave y hallazgos

### El problema

La SEPS publica el saldo de cada cuenta contable de cada cooperativa, mes a mes, en archivos de texto que suman decenas de millones de filas. Sus boletines muestran cortes ya calculados, pero no hay una herramienta abierta que calcule los indicadores desde las cuentas, compare a cada entidad con sus pares en series largas y se actualice sola. La pregunta del proyecto es cómo ha evolucionado la salud financiera del sistema cooperativo desde 2015, qué distingue a las cooperativas con mejor desempeño y dónde se ubica cada entidad frente a sus pares.

### Hallazgos

Con datos de febrero de 2015 a octubre de 2026 (242 entidades de los segmentos 1, 2 y 3 y mutualistas):

- Entre 2019 y 2025 la morosidad promedio del sistema pasó de 4,2 % a 8,2 %, el ROA de 1,33 % a 0,41 % y la solvencia aproximada de 14,7 % a 12,0 %. Los gastos de operación ya igualan al margen financiero neto.
- La liquidez subió de 20,4 % a 37,5 %, el máximo de la serie.
- El sistema es poco concentrado (HHI sobre activo entre 333 y 424) y la concentración baja desde 2019.
- Más microcrédito se asocia con más morosidad y también con más margen de intereses.
- Un año antes de salir del sistema, las entidades que dejaron de reportar estaban en el percentil 96 de riesgo de sus pares según el puntaje tipo CAMEL.
- Si la morosidad subiera 5 puntos y esa cartera se perdiera, ninguna entidad quedaría con patrimonio negativo, pero el 55 % caería por debajo del percentil 10 histórico de solvencia de su segmento.

Los indicadores por segmento reproducen los boletines de la SEPS: 217 de 224 valores comparados quedan a menos de 0,10 puntos porcentuales y los demás tienen una explicación en la fuente.

### Arquitectura

```mermaid
flowchart LR
    portal[Portal estadístico SEPS<br>zips anuales] -->|Python: extraer| raw[(DuckDB<br>raw + manifiesto)]
    raw -->|dbt| stg[staging] --> int[intermediate<br>mapeo de cuentas, indicadores, percentiles] --> marts[marts<br>dimensiones, hechos, riesgos]
    marts -->|exportar| parquet[Parquet<br>release datos-latest] --> pbi[Power BI]
    marts --> web[JSON agregados<br>exports/web]
    marts --> informe[Informe Quarto<br>y dbt docs en Pages]
```

Python descarga del portal solo los archivos nuevos o modificados y los carga sin cambios a DuckDB. dbt tipa los datos, asigna cada cuenta del Catálogo Único de Cuentas a un rubro, calcula 17 indicadores por entidad y mes con su numerador y denominador, y construye los marts del módulo de riesgos: alertas frente a los pares, un puntaje analítico tipo CAMEL y escenarios de sensibilidad de la solvencia. Sus tests comprueban la cuadratura contable de cada entidad y mes y comparan los indicadores con los boletines de la SEPS.

El pipeline corre el día 22 de cada mes con el Programador de tareas de Windows, en un equipo en Ecuador, porque el portal de la SEPS no acepta conexiones desde los servidores de GitHub. GitHub Actions corre pre-commit y pytest en cada pull request.

### Stack

Python 3.12 (requests, BeautifulSoup, Polars), DuckDB, dbt-core con dbt-duckdb, SciPy, statsmodels y scikit-learn, matplotlib, Quarto, Power BI Desktop (PBIP), ruff, sqlfluff, pre-commit y pytest.

### Cómo ejecutarlo

Requiere [Miniforge](https://github.com/conda-forge/miniforge), y para el informe [Quarto](https://quarto.org) con TinyTeX (`quarto install tinytex`). El portal de la SEPS tiene que ser accesible desde el equipo.

```bash
conda env create -f environment.yml
conda activate coopradar
pre-commit install

python -m coopradar todo         # descarga, carga, dbt build y exportación (unos 5 minutos)
python -m coopradar publicar     # Parquet al release datos-latest y exports/web a main
python -m coopradar documentar   # informe y dbt docs a GitHub Pages
python -m coopradar --help       # todos los comandos
```

Para correr cada paso por separado: `extraer`, `cargar`, `cd dbt && dbt build`, `exportar` y `quarto render analisis` antes de `quarto render informe`. El dashboard se abre con `dashboard/coopradar.pbip` en Power BI Desktop: al actualizar, descarga los marts del release `datos-latest`, sin correr el pipeline (detalles en [dashboard/README.md](dashboard/README.md)). Para registrar la ejecución mensual en Windows: `scripts/programar_tarea_mensual.ps1`.

### Estructura

| Carpeta | Contenido |
|---|---|
| `src/coopradar/` | Extracción, carga, exportación y publicación |
| `dbt/` | Modelos, seeds (mapeo de cuentas, umbrales, escenarios, validación) y tests |
| `analisis/` | Un análisis en Quarto por pregunta (P1 a P7) |
| `informe/` | Informe técnico |
| `dashboard/` | Proyecto PBIP, su generador, tema, fondos y capturas |
| `exports/web/` | JSON agregados para el caso de estudio web |
| `docs/` | Especificación, fuentes, decisiones, diccionario de indicadores y caso de estudio |

### Limitaciones

- La solvencia es una aproximación: la oficial usa patrimonio técnico, que no se publica.
- Sin datos préstamo a préstamo no hay probabilidades de incumplimiento, cosechas ni matrices de transición.
- El volumen de crédito no identifica a la entidad y queda por debajo de los boletines de 2026.
- En enero de 2023 una reclasificación de cartera produce un quiebre en la serie de morosidad.
- Los segmentos 4 y 5 no están en la base mensual de estados financieros.

### Datos y licencia

Los datos son públicos y los publica la SEPS en su [portal estadístico](https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/). Este repositorio no los redistribuye: el pipeline los descarga en cada ejecución. Las cifras se usan tal como las reportan las entidades, sin auditarlas.

El puntaje tipo CAMEL que calcula el proyecto es un indicador analítico. No es una calificación oficial de la SEPS ni de ninguna otra autoridad.

El código se publica con la licencia MIT. Ver [LICENSE](LICENSE).

## English

Coop Radar downloads the monthly financial statements and credit volume data published by Ecuador's Superintendency of Popular and Solidarity Economy (SEPS). From the accounting balances it computes delinquency, liquidity, solvency, profitability and efficiency ratios for the country's credit unions since 2015, benchmarks each one against its peer group and flags early signs of deterioration.

- [Technical report](https://anthonylopez-dev.github.io/coopradar/) ([PDF](https://anthonylopez-dev.github.io/coopradar/informe.pdf)), in Spanish
- [dbt documentation](https://anthonylopez-dev.github.io/coopradar/dbt/): models, columns, tests and lineage
- [Power BI dashboard](dashboard/): PBIP project and [screenshots](dashboard/capturas/)
- [Marts as Parquet](https://github.com/anthonylopez-dev/coopradar/releases/tag/datos-latest), refreshed every month
- [Case study](docs/caso_estudio.md), in Spanish

### Findings

With data from February 2015 to October 2026 (242 credit unions in segments 1, 2 and 3, plus mutual associations):

- Between 2019 and 2025, average delinquency rose from 4.2% to 8.2%, ROA fell from 1.33% to 0.41% and approximate solvency fell from 14.7% to 12.0%. Operating expenses now equal the net financial margin.
- Liquidity rose from 20.4% to 37.5%, the highest in the series.
- The system has low concentration (HHI on assets between 333 and 424), and concentration has been falling since 2019.
- A larger share of microcredit goes with higher delinquency and also with a higher interest margin.
- One year before they stopped reporting, the credit unions that left the system were at the 96th risk percentile among their peers on the CAMEL-style score.
- If delinquency rose 5 points and that portfolio were lost, no credit union would end up with negative equity, but 55% would fall below the 10th historical percentile of solvency in their segment.

Segment-level ratios match the SEPS bulletins: 217 of 224 published values are within 0.10 percentage points, and the source explains the rest.

### How it works

Python downloads only new or changed files from the SEPS portal and loads them unchanged into DuckDB. dbt types the data, maps each account in the national chart of accounts to a line item, computes 17 ratios per credit union and month (keeping numerators and denominators so segment totals are ratios of sums) and builds the risk marts: peer-relative alerts, an analytical CAMEL-style score and solvency stress scenarios. Its tests check that each balance sheet adds up and compare the ratios with the published bulletins.

The pipeline runs on the 22nd of each month through Windows Task Scheduler on a machine in Ecuador, because the SEPS portal refuses connections from GitHub's servers. GitHub Actions runs pre-commit and pytest on every pull request.

Stack: Python 3.12 (requests, BeautifulSoup, Polars), DuckDB, dbt-core with dbt-duckdb, SciPy, statsmodels, scikit-learn, matplotlib, Quarto and Power BI Desktop (PBIP).

### Running it

```bash
conda env create -f environment.yml
conda activate coopradar
python -m coopradar todo         # download, load, dbt build and export (about 5 minutes)
python -m coopradar documentar   # render the report and dbt docs and publish them to GitHub Pages
```

The report needs Quarto with TinyTeX, and the SEPS portal must be reachable from the machine.

### Data and license

The data is public and comes from the SEPS [statistics portal](https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/). This repository does not redistribute it; the pipeline downloads it on every run. The CAMEL-style score is an analytical indicator, not an official rating.

The code is released under the MIT license.
