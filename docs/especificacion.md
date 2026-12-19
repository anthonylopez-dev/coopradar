# Coop Radar: especificación del proyecto

> Coop Radar: inteligencia financiera y de riesgos del sistema cooperativo ecuatoriano.
> Repositorio: `coopradar`. Paquete Python: `coopradar`.
> Documento maestro del proyecto: contexto, arquitectura, convenciones y plan de trabajo. El registro de decisiones está en `docs/decisiones.md`.

---

## 1. Resumen

Pipeline **ELT** automatizado que descarga cada mes los estados financieros y el volumen de crédito de las cooperativas de ahorro y crédito publicados por la **SEPS** (Superintendencia de Economía Popular y Solidaria), calcula sus indicadores financieros y de riesgo desde 2015 y los presenta en:

- un **dashboard de Power BI** de benchmarking y riesgos,
- un **informe técnico en Quarto**,
- un **caso de estudio interactivo** en el portafolio web del autor.

- **Tipo:** proyecto end-to-end de análisis de datos para portafolio profesional, orientado a puestos de analista de datos en el sector financiero, sobre todo en cooperativas.
- **Enfoque:** el sistema cooperativo en su conjunto, por segmento. **No** está dirigido a ninguna cooperativa en particular.

---

## 2. Contexto y problema

- Las cooperativas de ahorro y crédito y las mutualistas forman el **Sector Financiero Popular y Solidario (SFPS)**, controlado por la SEPS. En noviembre de 2023 el SFPS registraba 406 entidades.
- Entre noviembre de 2022 y noviembre de 2023, la morosidad del SFPS subió 2,9 puntos porcentuales.
- La SEPS publica bases mensuales públicas, pero **a nivel de cuenta contable** y en archivos pesados. Los boletines y el portal DATA SEPS muestran cortes y agregados, pero no existe una herramienta abierta y reproducible que calcule los indicadores desde las cuentas, compare cada entidad con sus pares en series largas y se actualice sola.

**Problema:** convertir millones de saldos contables en indicadores comparables y actualizados que expliquen cómo evoluciona la salud y el riesgo del sistema cooperativo, y qué distingue a las entidades con mejor desempeño.

---

## 3. Pregunta de negocio

> **¿Cómo ha evolucionado la salud financiera del sistema cooperativo ecuatoriano desde 2015, qué distingue a las cooperativas con mejor desempeño y cómo se ubica cada entidad frente a sus pares?**

| ID | Pregunta específica | Base SEPS | Salida |
|---|---|---|---|
| P1 | ¿Cómo evolucionaron morosidad, liquidez, solvencia, rentabilidad y eficiencia por segmento entre 2015 y hoy? | Estados financieros | Series de indicadores por segmento |
| P2 | ¿Qué efecto tuvieron los periodos de estrés (pandemia 2020–2021, alza de morosidad 2022–2023, crisis energética 2024)? | Estados financieros | Comparación antes y después por segmento |
| P3 | ¿Qué tan concentrado está el sistema y cómo ha cambiado esa concentración? | Estados financieros | Participación de las N mayores e índice HHI |
| P4 | ¿Cómo cambió la composición del crédito (consumo, microcrédito, vivienda, productivo) y se relaciona con la morosidad? | Volumen de crédito + estados financieros | Mezcla de cartera frente a morosidad |
| P5 | ¿Qué perfiles financieros existen entre las cooperativas y qué rasgos comparten las de mejor desempeño? | Estados financieros | Segmentación de entidades por perfil |
| P6 | ¿Dónde se ubica cada cooperativa frente a su grupo de pares en cada indicador? | Estados financieros | Benchmarking por percentiles |
| P7 | ¿Qué cooperativas muestran señales tempranas de deterioro y cuánto colchón patrimonial tiene cada segmento ante un alza de morosidad? | Estados financieros | Alertas tempranas, puntaje tipo CAMEL y escenarios de sensibilidad |

Pregunta adicional: diferencias por provincia en la colocación de crédito. La base de volumen de crédito trae provincia, cantón y parroquia de la operación; la de estados financieros no trae la ubicación de la entidad, así que los indicadores financieros no se desagregan por provincia.

---

## 4. Objetivos

**General:** construir un sistema de análisis automatizado y reproducible que mida la salud financiera y el riesgo de las cooperativas de ahorro y crédito del Ecuador desde 2015 y permita compararlas con sus pares.

**Específicos:**

1. Automatizar la descarga mensual de las bases de estados financieros y volumen de crédito de la SEPS, sin duplicar archivos ya procesados.
2. Diseñar un modelo dimensional en DuckDB con capas raw, staging y marts, documentado y con pruebas de calidad de datos.
3. Calcular desde las cuentas contables los indicadores de morosidad, cobertura, liquidez, solvencia, rentabilidad, eficiencia y crecimiento, y validarlos contra los boletines de la SEPS.
4. Responder las preguntas P1 a P6 con análisis estadístico: tendencias, comparación entre segmentos y periodos, concentración y segmentación por perfil.
5. Construir un módulo de gestión de riesgos con alertas tempranas, un puntaje tipo CAMEL y un análisis de sensibilidad de solvencia (P7).
6. Publicar un dashboard en Power BI con vistas de sistema, segmento, riesgos y benchmarking por entidad.
7. Documentar el proyecto en un informe técnico en Quarto y en un caso de estudio para el portafolio web, ambos alimentados por el pipeline.

---

## 5. Alcance

| Incluye | Queda fuera |
|---|---|
| Base mensual de estados financieros (SEPS) | Base de tarjetas de crédito (fase 2 del proyecto) |
| Base mensual de volumen de crédito (SEPS) | Comparación con la banca privada con datos de la Superintendencia de Bancos (fase 2 del proyecto) |
| Segmentos 1, 2, 3 y mutualistas | Segmentos 4 y 5 (no están en la base mensual de estados financieros) |
| Indicadores calculados desde cuentas contables | Patrimonio técnico oficial (requiere estructuras no públicas; se usa una aproximación) |
| Benchmarking anónimo por grupo de pares | Análisis o recomendaciones dirigidas a una cooperativa en particular |
| Análisis descriptivo, estadístico, segmentación y módulo de riesgos | Probabilidad de incumplimiento, cosechas y matrices de transición (requieren datos préstamo a préstamo no públicos) |
| Periodo: febrero de 2015 hasta el último mes publicado | — |

---

## 6. Fuentes de datos

| Recurso | URL | Notas |
|---|---|---|
| Portal estadístico SEPS, página de estadísticas del SFPS | https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/ | Bases mensuales: estados financieros, volumen de crédito, tarjetas de crédito. Archivos en texto separado por tabulaciones |
| Diccionario de variables, estados financieros mensuales | https://estadisticas.seps.gob.ec/wp-content/uploads/2025/08/01.-Diccionario-de-variables_Estados-financieros_men-SFPS.pdf | Segmentos 1, 2, 3 y mutualistas, desde febrero de 2015. Saldo en USD por cuenta del Catálogo Único de Cuentas |
| Metodología de la operación estadística SFPS v2.0 | https://estadisticas.seps.gob.ec/wp-content/uploads/2025/08/Metodologia-operacion-estadistica-SFPS-V2.0.pdf | Variables, indicadores y calendario de publicación |
| Boletines "Actualidad y Cifras" (validación) | https://www.seps.gob.ec/ (sección de publicaciones) | Cifras agregadas de morosidad, liquidez, solvencia e intermediación para validar los cálculos |
| Portal interactivo DATA SEPS | https://data.seps.gob.ec/ | Referencia visual y de validación |

**Tareas obligatorias de la fase 2 (exploración), antes de escribir la ingesta definitiva:**

- Leer el diccionario de variables y la metodología y registrar en `docs/fuentes.md`: nombres reales de columnas, tipos, codificación (UTF-8 o Latin-1), separador decimal, formato de fecha, si los archivos vienen comprimidos (zip) y cómo se nombran.
- Descargar a mano una muestra (un mes de cada base) en `data/muestras/` y perfilarla: filas, entidades, cuentas, nulos y duplicados.
- Confirmar si existe información geográfica (provincia o cantón) en alguna base.
- Revisar el `robots.txt` del portal. La ingesta debe usar un `User-Agent` identificable, pausas entre descargas y reintentos con espera exponencial.
- Revisar el calendario de publicación de la SEPS para fijar el día del cron.

---

## 7. Arquitectura

Enfoque **ELT**: Python extrae, DuckDB carga sin cambios y dbt transforma en SQL dentro de la base.

```
Portal estadístico SEPS (TSV mensuales)
        │
        ▼
[Extract]  Python: requests + BeautifulSoup → detecta archivos nuevos, descarga, registra en manifiesto
        │
        ▼
[Load]     DuckDB, esquema raw → archivos cargados tal como llegan + columnas de metadatos
        │
        ▼
[Transform] dbt: staging → intermediate (mapeo de cuentas, indicadores, riesgos) → marts dimensionales
        │      + tests (unicidad, nulos, relaciones, cuadratura contable)
        ▼
Exportaciones
  ├── data/marts/*.parquet   → Power BI (conector Parquet)
  ├── exports/web/*.json     → gráficos del portafolio web
  ├── informe/ (Quarto)      → informe técnico HTML y PDF
  └── dbt docs               → linaje y diccionario de datos

Orquestación: Programador de tareas de Windows en el equipo del autor (el portal de la SEPS no acepta conexiones desde los servidores de GitHub); GitHub Actions corre la CI.
```

### Stack

| Capa | Herramienta | Uso |
|---|---|---|
| Entorno | Miniforge (`environment.yml`) + VS Code | Entorno reproducible en Windows |
| Extracción | Python: `requests`, `beautifulsoup4` | Detectar y descargar archivos nuevos |
| Procesamiento en Python | **Polars** | Lectura, perfilado y análisis |
| Almacenamiento | **DuckDB** + Parquet | Base SQL en un archivo para decenas de millones de filas |
| Transformación y calidad | **dbt-core** + `dbt-duckdb` | Staging, mapeo de cuentas, indicadores, marts, tests, documentación |
| Análisis | Polars, SciPy, statsmodels, scikit-learn | Tendencias, pruebas de hipótesis, concentración, segmentación |
| Dashboard | **Power BI Desktop** (Windows) | Sistema, segmentos, crédito, riesgos, benchmarking |
| Orquestación | **Programador de tareas de Windows** + `python -m coopradar mensual` | Ejecución mensual automática; GitHub Actions para la CI |
| Informe | **Quarto** | Informe técnico con gráficos generados desde los marts |
| Calidad de código | Git, `ruff`, `sqlfluff`, `pre-commit`, `pytest` | Repositorio limpio y consistente |

---

## 8. Estructura del repositorio

```
coopradar/
├── README.md                     # bilingüe (español / inglés)
├── LICENSE                       # MIT
├── environment.yml
├── .gitignore
├── .gitattributes
├── .pre-commit-config.yaml
├── .sqlfluff
├── .env.example
├── pyproject.toml                # paquete coopradar + config de ruff y pytest
├── src/
│   └── coopradar/
│       ├── __init__.py
│       ├── __main__.py           # CLI: python -m coopradar <comando>
│       ├── config.py             # rutas (pathlib) y parámetros desde .env
│       ├── extraccion.py         # scraping del portal y descarga
│       ├── manifiesto.py         # registro de archivos descargados y cargados
│       ├── carga.py              # carga a DuckDB esquema raw
│       ├── exportacion.py        # marts → Parquet y JSON web
│       ├── publicacion.py        # release datos-latest, exports/web y GitHub Pages
│       └── utils_log.py          # logging uniforme
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── packages.yml
│   ├── seeds/
│   │   ├── mapeo_cuentas.csv
│   │   ├── umbrales_alertas.csv
│   │   ├── escenarios_sensibilidad.csv
│   │   ├── eventos.csv
│   │   ├── homologacion_tipo_credito.csv
│   │   └── validacion_boletines.csv
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── macros/
│   └── tests/
├── analisis/                     # un .qmd por pregunta (P1 a P7) y comun.py (lectura, estilo, gráficos)
├── informe/                      # proyecto Quarto del informe técnico
├── dashboard/
│   ├── README.md
│   ├── generar_pbip.py           # genera el tema, los fondos, el modelo y el reporte
│   ├── coopradar.pbip            # proyecto de Power BI en formato texto (PBIP)
│   ├── coopradar.Report/
│   ├── coopradar.SemanticModel/
│   ├── tema_coopradar.json
│   ├── fondos/                   # fondos de página diseñados fuera de Power BI
│   └── capturas/
├── exports/
│   └── web/                      # JSON livianos para el portafolio (sí se versionan)
├── docs/
│   ├── especificacion.md         # este documento
│   ├── fuentes.md                # estructura real de las bases (fase 2)
│   ├── decisiones.md             # registro de decisiones (ADR breves)
│   ├── diccionario_indicadores.md
│   └── caso_estudio.md           # texto del caso de estudio para el portafolio
├── tests/                        # pytest para el código Python
├── scripts/
│   └── programar_tarea_mensual.ps1  # registra la tarea mensual en Windows
├── data/                         # NO se versiona
│   ├── raw/
│   ├── muestras/
│   ├── marts/
│   ├── resultados/               # cifras de cada análisis que cita el informe
│   ├── logs/
│   └── coopradar.duckdb
└── .github/
    └── workflows/
        ├── ci.yml                # pre-commit y pytest en cada pull request
```

---

## 9. Entorno y configuración

### 9.1 `environment.yml`

```yaml
name: coopradar
channels:
  - conda-forge
dependencies:
  - python=3.12
  - pip
  - pip:
      - duckdb
      - polars
      - pyarrow
      - requests
      - beautifulsoup4
      - python-dotenv
      - dbt-core
      - dbt-duckdb
      - scipy
      - statsmodels
      - scikit-learn
      - plotly
      - matplotlib
      - jupyter
      - ruff
      - sqlfluff
      - pre-commit
      - pytest
      - -e .
```

Después de la primera instalación correcta, las versiones se fijan a mano en este mismo archivo (`duckdb==1.x.y`). No se usa `conda env export`: en Windows exporta paquetes que no existen en Linux y el entorno no se podría recrear en GitHub Actions. Quarto se instala aparte (instalador de Windows en local, acción oficial en CI).

### 9.2 `.gitattributes`

```gitattributes
* text=auto eol=lf
*.ps1 text eol=crlf
*.bat text eol=crlf
*.pbix binary
*.png binary
*.jpg binary
*.pdf binary
*.parquet binary
*.duckdb binary
```

### 9.3 `.gitignore`

```gitignore
# Datos
data/
*.duckdb
*.duckdb.wal
*.parquet

# dbt
dbt/target/
dbt/logs/
dbt/dbt_packages/
dbt/.user.yml

# Python
__pycache__/
*.pyc
.ipynb_checkpoints/
.pytest_cache/
.ruff_cache/
*.egg-info/

# Quarto
informe/_site/
informe/_freeze/
informe/.quarto/

# Entorno
.env
.vscode/settings.json

# Power BI (PBIP): configuración local y caché del modelo
**/.pbi/localSettings.json
**/.pbi/cache.abf
```

### 9.4 Comandos principales

```bash
conda env create -f environment.yml
conda activate coopradar
pre-commit install

python -m coopradar extraer        # descarga archivos nuevos y actualiza el manifiesto
python -m coopradar cargar         # carga archivos pendientes a DuckDB (raw)
cd dbt && dbt deps && dbt seed && dbt build && cd ..
python -m coopradar exportar       # marts → data/marts/*.parquet y exports/web/*.json
python -m coopradar todo           # extraer + cargar + dbt build + exportar
python -m coopradar publicar       # Parquet al release datos-latest y exports/web a main
python -m coopradar mensual        # todo + publicar, con log en data/logs (tarea programada)
python -m coopradar documentar     # informe (HTML y PDF) y dbt docs a GitHub Pages

cd dbt && dbt docs generate && dbt docs serve
quarto render analisis             # P1 a P7; guardan en data/resultados las cifras del informe
quarto render informe
```

### 9.5 `dbt/profiles.yml`

```yaml
coopradar:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: "{{ env_var('COOPRADAR_DB', '../data/coopradar.duckdb') }}"
      threads: 4
```

### 9.6 `.env.example`

```dotenv
COOPRADAR_DB=../data/coopradar.duckdb
COOPRADAR_DATA_DIR=data
SEPS_URL_ESTADISTICAS=https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/
HTTP_USER_AGENT=coopradar/0.1 (proyecto academico de analisis de datos)
HTTP_PAUSA_SEGUNDOS=2
```

### 9.7 `.pre-commit-config.yaml`

```yaml
# Tras crear el archivo ejecutar: pre-commit autoupdate
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        args: ["--maxkb=1024"]
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: ["--fix"]
      - id: ruff-format
  - repo: https://github.com/sqlfluff/sqlfluff
    rev: 3.2.5
    hooks:
      - id: sqlfluff-lint
        files: ^dbt/models/
```

### 9.8 `.sqlfluff`

```ini
[sqlfluff]
dialect = duckdb
templater = jinja
max_line_length = 120

[sqlfluff:templater:jinja]
apply_dbt_builtins = True

[sqlfluff:rules:capitalisation.keywords]
capitalisation_policy = lower
```

---

## 10. Extracción y carga (E + L)

### Extracción (`extraccion.py`)
- Leer la página del portal y obtener los enlaces de descarga de **estados financieros mensuales** y **volumen de crédito mensual**.
- Para cada enlace: base, año (`anteriores` para el archivo de 2015 a 2017), `download_id` y URL. Cada archivo es un zip anual que acumula los meses del año; el del año en curso se reemplaza cada mes y el del año anterior también puede cambiar.
- Descargar a `data/raw/<base>/<nombre_original>` solo lo que no esté en el manifiesto, o lo que haya cambiado (comparar `ETag`, `Last-Modified` y `Content-Length`).
- Respetar `HTTP_PAUSA_SEGUNDOS`, reintentos con espera exponencial y `User-Agent` desde `.env`.
- `data/raw` guarda solo los zips. La carga los descomprime en una carpeta temporal, incluidos los zips anidados del archivo de 2015 a 2017 de estados financieros, y la borra al terminar. El manifiesto registra el zip; `_archivo` en raw, el archivo de texto de donde sale cada fila.
- **Plan B:** si el portal bloquea la descarga automática, permitir colocar archivos a mano en `data/raw/<base>/manual/`. La carga los procesa igual.

### Manifiesto (`manifiesto.py`)
Tabla `raw.manifiesto_archivos` en DuckDB:

| Columna | Tipo | Descripción |
|---|---|---|
| base | VARCHAR | `estados_financieros` o `volumen_credito` |
| periodo | VARCHAR | Año del archivo, `anteriores` o `manual/<nombre>`; con `base` forma la clave |
| nombre_archivo | VARCHAR | Nombre original |
| url | VARCHAR | Origen |
| sha256 | VARCHAR | Hash del archivo |
| bytes | BIGINT | Tamaño |
| etag | VARCHAR | `ETag` que devolvió el portal |
| ultima_modificacion | TIMESTAMP | `Last-Modified` que devolvió el portal |
| descargado_en | TIMESTAMP | Fecha de descarga |
| cargado_en | TIMESTAMP | Nulo si aún no se cargó |
| filas_cargadas | BIGINT | Filas insertadas |
| estado | VARCHAR | `descargado`, `cargado` o `error` |

### Carga (`carga.py`)
- Cargar cada archivo pendiente a `raw.estados_financieros` o `raw.volumen_credito` **sin transformar valores**. Todas las columnas como `VARCHAR`; el tipado se hace en staging.
- Añadir columnas de metadatos: `_archivo`, `_sha256`, `_cargado_en`.
- Idempotencia: si un archivo ya cargado se vuelve a procesar, se borran sus filas (por `_sha256`) y se reinsertan, dentro de una transacción. En la misma transacción se borran las filas de versiones reemplazadas, cuyo `_sha256` ya no está en el manifiesto.
- El formato cambia entre años (ver `docs/fuentes.md`): separador `;` o tabulación, con o sin BOM, con o sin comillas, y nombres de columna distintos. Por cada archivo se detectan separador, BOM y comillas, se normalizan los nombres de columna (mayúsculas, sin tildes, espacios ni signos) y se lee con DuckDB (`read_csv` con `all_varchar=true`). Los valores no se tocan: staging interpreta los formatos de fecha y de decimal.

### Tests de Python (`tests/`)
- Parseo de la página con un HTML de ejemplo guardado en `tests/fixtures/`.
- Idempotencia de la carga: cargar dos veces el mismo archivo produce las mismas filas.
- Detección de archivos nuevos contra el manifiesto.

---

## 11. Modelo de datos (T, con dbt)

### Convenciones
- Prefijos: `stg_` (staging), `int_` (intermediate), `dim_` y `fct_` (marts), `agg_` (agregados de marts).
- Staging: un modelo por base, tipado, nombres limpios, `fecha_corte` como fecha de fin de mes y montos como `DECIMAL(18,2)`.
- Materialización: staging como `view`, intermediate y marts como `table`. `fct_saldos_mensuales` puede ser `incremental` si el rendimiento lo exige (consultar antes).

### Seeds
| Seed | Contenido |
|---|---|
| `mapeo_cuentas.csv` | `codigo_cuenta, rubro, signo, vigente_desde, vigente_hasta, nota` — asigna cuentas del catálogo a rubros (activo, cartera_bruta, cartera_improductiva, provisiones, fondos_disponibles, depositos_vista, depositos_plazo, patrimonio, ingresos, gastos, gastos_operacion, margen_financiero, etc.) |
| `umbrales_alertas.csv` | `indicador, direccion_riesgo, percentil_amarillo, percentil_rojo` |
| `escenarios_sensibilidad.csv` | `escenario, aumento_morosidad_pp, severidad_perdida` |
| `eventos.csv` | `evento, fecha_inicio, fecha_fin, descripcion` (pandemia, alza de morosidad, crisis energética) |
| `homologacion_tipo_credito.csv` | `tipo_credito, categoria, nota` — categoría estable (consumo, microcredito, productivo, inmobiliario, vivienda_interes_social_publico, educativo) para cada tipo de crédito publicado antes y después de la segmentación de mayo de 2021 |

### Modelos

**Staging**
- `stg_seps__estados_financieros` — grano: entidad × fecha_corte × cuenta.
- `stg_seps__volumen_credito` — grano: mes × segmento × columnas descriptivas (tipo de crédito, actividad económica, geografía, rangos, sexo, tipo de persona). La base no publica la entidad y trae filas repetidas en esas columnas, así que staging suma sujetos, operaciones y monto. Excluye los segmentos 4 y 5. Se materializa como tabla (no vista) porque agrega unos 10 millones de filas.

**Intermediate**
- `int_entidad_segmento_historial` — segmento de cada entidad por mes, colapsado en rangos `valido_desde`/`valido_hasta` (historial tipo SCD 2 derivado de los datos).
- `int_saldos_por_rubro` — entidad × mes × rubro, aplicando `mapeo_cuentas` según vigencia y signo.
- `int_indicadores_entidad_mes` — todos los indicadores de la sección 12 por entidad y mes.
- `int_percentiles_pares` — percentil (`percent_rank`, de 0 a 1 en orden ascendente del valor) de cada indicador dentro de su grupo de pares y mes, en formato largo (entidad × mes × indicador). El grupo de pares es el segmento; las mutualistas (`SEGMENTO 1 MUTUALISTA`, 4 entidades) cuentan con el segmento 1. La dirección del riesgo se aplica en las alertas.

**Marts**
- `dim_entidad` (RUC como clave, razón social, estado activo o inactivo, primer y último mes reportado)
- `dim_entidad_segmento` (historial SCD 2)
- `dim_tiempo` (fecha_corte, anio, mes, trimestre, nombre_mes, es_cierre_anio, evento; un evento por mes, desde `eventos.csv`)
- `dim_cuenta` (código, descripción, nivel, primer y último mes; el rubro está en `mapeo_cuentas.csv`, porque una cuenta puede pertenecer a varios rubros)
- `dim_segmento` (segmento y grupo de pares)
- `dim_tipo_credito` (tipo publicado y categoría homologada)
- `dim_geografia` (cantón y provincia, desde volumen de crédito; la parroquia solo existe desde 2021 y queda en staging)
- `fct_saldos_mensuales` (entidad × mes × cuenta; tabla completa, no incremental, porque la base se reconstruye en cada ejecución)
- `fct_indicadores_mensuales` (entidad × mes, una columna por indicador con su numerador y su denominador para la razón de sumas; incluye la mezcla de cartera por tipo de crédito calculada con las cuentas 14)
- `fct_volumen_credito` (mes × segmento × tipo de operación × estado de la operación × tipo de crédito × cantón; sin entidad)
- `fct_concentracion` (mes × ámbito, donde ámbito es cada segmento o el sistema: HHI y participación de las 5 y 10 mayores, sobre activo y cartera bruta)
- `fct_alertas_riesgo` (entidad × mes × indicador: valor, percentil, semáforo, deterioro a 6 y 12 meses)
- `fct_puntaje_camel` (entidad × mes: componentes y puntaje compuesto)
- `fct_sensibilidad_solvencia` (segmento × mes × escenario)
- `agg_indicadores_segmento_mes` y `agg_indicadores_sistema_mes`

### Tests de datos
- `unique` + `not_null` en las claves de todos los marts (`dbt_utils.unique_combination_of_columns` para claves compuestas).
- `relationships` entre hechos y dimensiones.
- `accepted_values` para segmento y semáforo.
- Rangos válidos: morosidad entre 0 y 1, saldos de activo no negativos.
- **Cuadratura contable por entidad y mes** (test genérico en `tests/` o `macros/`), con tolerancia de 1 USD. De enero a noviembre: **activo + gastos = pasivo + patrimonio + ingresos** (1 + 4 = 2 + 3 + 5). En diciembre el resultado ya está cerrado en el patrimonio: **activo = pasivo + patrimonio** (1 = 2 + 3). Verificada con datos de 2015 a 2018, 2025 y 2026 (`docs/fuentes.md`).
- **Validación contra boletines:** test que compara los indicadores de `agg_indicadores_segmento_mes` con el total de cada segmento publicado en los boletines financieros mensuales de la SEPS (`validacion_boletines.csv`), con una tolerancia de ±0,10 pp (variable `tolerancia_validacion` de `dbt_project.yml`). Las diferencias conocidas llevan una explicación en la columna `excepcion` y el test no las exige.

`packages.yml`:

```yaml
packages:
  - package: dbt-labs/dbt_utils
    version: [">=1.0.0", "<2.0.0"]
```

---

## 12. Indicadores

Se calculan por entidad y mes. **Para segmento y sistema se usa la razón de sumas** (suma de numeradores / suma de denominadores), nunca el promedio de razones.

| Indicador | Fórmula conceptual | Lectura | Cuentas de referencia (a validar) |
|---|---|---|---|
| Morosidad de cartera | Cartera improductiva / cartera bruta | Más alto = peor | (1425 a 1472, 1479 a 1489 impares) / (14 − 1499) |
| Cobertura de cartera improductiva | Provisiones / cartera improductiva | Más alto = mejor | \|1499\| / cartera improductiva |
| Liquidez | Fondos disponibles / depósitos de corto plazo | Más alto = más holgura | 11 / (2101 + 2102 + 210305 + 210310) |
| Solvencia aproximada | (Patrimonio + resultado del año no cerrado) / activo total | Más alto = más colchón | (3 + 5 − 4) / 1 de enero a noviembre; 3 / 1 en diciembre |
| ROA | Resultado anualizado / activo promedio | Más alto = mejor | (5 − 4) × 12 / mes sobre el activo promedio; en diciembre, sobre el activo de diciembre |
| ROE | Resultado anualizado / patrimonio promedio | Más alto = mejor | (5 − 4) × 12 / mes sobre el patrimonio promedio; en diciembre, sobre 3 − (5 − 4) |
| Eficiencia operativa | Gastos de operación / margen financiero neto | Más bajo = mejor | 45 / (51 − 41 + 52 + 54 − 42 + 53 − 43 − 44) |
| Intermediación | Cartera bruta / (depósitos a la vista + a plazo) | Cuánto de lo captado se presta | 14 / (2101 + 2103) |
| Crecimiento interanual | Variación frente al mismo mes del año anterior | Dinamismo | 1, 14 − 1499 (cartera bruta), 21 |
| Mezcla de cartera | Cartera de cada tipo / cartera bruta | Composición | 1401 a 1489 por tipo de crédito |
| Concentración (HHI) | Σ (participación × 100)² | Más alto = más concentrado | Activo y cartera bruta por entidad; también participación de las 5 y 10 mayores |

**Reglas de cálculo:**
- Ingresos y gastos son acumulados del año. Resultado anualizado = resultado acumulado × 12 / número de mes.
- Promedios: saldo promedio = media de los saldos mensuales desde diciembre del año anterior hasta el mes de corte. Si falta alguno de esos meses, el indicador es `NULL`, como en la ficha de la SEPS.
- ROA en diciembre: resultado del año sobre el activo de diciembre, sin promedio, como en la ficha de la SEPS.
- División con denominador nulo, cero o negativo → `NULL`, nunca cero.
- Los códigos exactos se fijan en `mapeo_cuentas.csv` contra el Catálogo Único de Cuentas vigente y la ficha metodológica de indicadores de la SEPS.
- Cada fórmula se documenta en `docs/diccionario_indicadores.md` y en las descripciones de dbt.

---

## 13. Módulo de gestión de riesgos

| Riesgo | Indicadores |
|---|---|
| Crédito | Morosidad, cobertura, mezcla de cartera (consumo y microcrédito) |
| Liquidez | Liquidez, intermediación |
| Solvencia | Patrimonio / activo |
| Concentración | HHI, participación de las mayores |
| Rentabilidad y eficiencia | ROA, ROE, eficiencia operativa |

1. **Alertas tempranas** (`fct_alertas_riesgo`)
   - Semáforo por entidad, mes e indicador según su percentil de riesgo dentro de su grupo de pares (segmento × mes; las mutualistas con el segmento 1). En la dirección de riesgo, para morosidad un valor alto es riesgoso; para liquidez y solvencia, un valor bajo.
   - Propuesta inicial en `umbrales_alertas.csv`: amarillo desde el percentil 75 de riesgo y rojo desde el 90.
   - Deterioro: cambio del indicador frente a 6 y 12 meses antes.
   - Alerta compuesta de la entidad: número de indicadores en rojo.
2. **Puntaje tipo CAMEL** (`fct_puntaje_camel`)
   - Componentes: **C** patrimonio/activo · **A** morosidad y cobertura · **M** eficiencia operativa · **E** ROA · **L** liquidez.
   - Cada componente se puntúa de 1 (mejor) a 5 (peor) por quintil dentro de su grupo de pares y mes. Puntaje compuesto = promedio simple (pesos iguales al inicio, configurables).
   - Es un indicador analítico, **no** una calificación oficial; así debe decirse en el dashboard y en el informe.
3. **Sensibilidad de solvencia** (`fct_sensibilidad_solvencia`)
   - Escenarios en `escenarios_sensibilidad.csv`: la morosidad sube 2 y 5 puntos porcentuales y esa cartera se pierde (severidad inicial del 100 %).
   - Pérdida = cartera bruta × aumento de morosidad × severidad. Patrimonio estresado = patrimonio − pérdida. Solvencia estresada = patrimonio estresado / (activo − pérdida).
   - Salida por segmento y mes, más el número de entidades con patrimonio estresado negativo o por debajo del percentil 10 histórico de su segmento.

**Límite:** cosechas, matrices de transición y probabilidad de incumplimiento requieren datos préstamo a préstamo, que no son públicos.

---

## 14. Hipótesis

| ID | Hipótesis | Pregunta | Contraste |
|---|---|---|---|
| H1 | El alza de morosidad de 2022–2023 fue mayor en los segmentos 2 y 3 que en el 1 | P1, P2 | Diferencia de variaciones por segmento; Mann-Whitney o Kruskal-Wallis entre entidades |
| H2 | Las cooperativas con más peso de microcrédito tienen mayor morosidad, pero también mayor margen | P4 | Correlación de Spearman y regresión con controles por segmento; el peso de microcrédito sale de las cuentas 14 de estados financieros, porque volumen de crédito no identifica a la entidad |
| H3 | La concentración del sistema aumentó: las grandes crecieron más rápido | P3 | Tendencia del HHI; crecimiento por cuartil de tamaño |
| H4 | Las entidades más eficientes tienen mayor ROA y mayor solvencia | P5 | Correlaciones por entidad; comparación entre perfiles (clusters) |
| H5 | Los diferimientos de 2020–2021 mantuvieron baja la morosidad y luego hubo un rebote | P2 | Series antes, durante y después; prueba de cambio estructural |

Cada hipótesis se acepta o se rechaza con evidencia; ambos resultados son válidos y se reportan igual.

---

## 15. Análisis

- Carpeta `analisis/`: un archivo por pregunta (`p1_evolucion.qmd`, …, `p7_riesgos.qmd`), que lee los marts desde DuckDB o Parquet con Polars.
- Segmentación (P5): K-means o clustering jerárquico sobre indicadores estandarizados del último año. Elegir k con silueta y codo, y describir los perfiles con nombres interpretables.
- Todo gráfico del análisis se genera con código (Plotly o matplotlib), con la misma paleta del dashboard.

---

## 16. Dashboard (Power BI)

**Fuente de datos:** los Parquet de los marts con el conector Parquet de Power BI. El parámetro `RutaMarts` apunta por defecto al release `datos-latest` (cualquiera abre el proyecto y actualiza) y puede apuntar a la carpeta local `data/marts/`.

**Páginas:**
1. **Resumen del sistema:** KPIs principales, tendencias y eventos marcados.
2. **Segmentos:** comparación de indicadores entre segmentos.
3. **Crédito:** composición por tipo de crédito y relación con la morosidad.
4. **Riesgos:** mapa de alertas, distribución del puntaje CAMEL y escenarios de sensibilidad.
5. **Benchmarking de entidad:** selector de cooperativa; posición en percentiles frente a sus pares.
6. Página oculta de tooltips.

**Diseño:**
- Tema propio en `dashboard/tema_coopradar.json` (paleta, tipografía, estilos por defecto), alineado con la identidad visual del autor (verde esmeralda sobre fondo oscuro).
- Fondos de página diseñados fuera de Power BI (Figma o PowerPoint) y exportados a `dashboard/fondos/`. Los visuales van encima con fondo transparente.
- Paleta corta: un color principal, un acento y grises. Sin bordes ni cuadrículas innecesarias. Una pregunta por página.
- KPIs arriba, tendencias al centro y detalle abajo. Medidas DAX con SVG para sparklines y semáforos donde aporten.
- Lienzo de 1280 × 720 y cuadrícula de márgenes consistente.
- Medidas DAX en una tabla `_Medidas`, agrupadas en carpetas.

**Entrega:** el proyecto en formato PBIP versionado en el repositorio, capturas en `dashboard/capturas/` y un video corto de recorrido (un GIF animado, que GitHub muestra en el README).

---

## 17. Orquestación (Programador de tareas de Windows)

El portal estadístico de la SEPS no acepta conexiones desde los servidores de GitHub Actions: desde un runner de Ubuntu, `estadisticas.seps.gob.ec` y `www.gob.ec` agotan el tiempo de conexión por los puertos 443 y 80, y desde un equipo en Ecuador responden. Por eso el pipeline mensual corre en el equipo del autor y GitHub Actions queda para la CI.

`scripts/programar_tarea_mensual.ps1` registra en el Programador de tareas de Windows la ejecución de `python -m coopradar mensual` el día 22 de cada mes a las 08:17 (hora de Ecuador, 13:17 UTC). Si el equipo está apagado ese día, la tarea corre apenas vuelva a estar disponible; requiere red y tiene un límite de 2 horas. El día 22 ya está publicada la base de estados financieros del mes anterior (sale hacia el día 15, y la de diciembre el 21 de enero); volumen de crédito, que sale a fin de mes, queda con dos meses de rezago.

`mensual` ejecuta, con log en `data/logs/`:

1. `todo`: extrae solo los archivos nuevos o modificados (el manifiesto y `data/raw` se conservan en el equipo), carga, corre `dbt deps`, `dbt seed` y `dbt build`, y exporta Parquet y JSON. Busca `dbt` junto al Python del entorno, porque la tarea no activa el entorno conda.
2. `publicar`: sube los Parquet al release `datos-latest` (lo crea si no existe) y, si `exports/web` cambió, lo versiona en `main` con un commit propio. Solo actúa en la rama `main` y sin otros cambios sin confirmar, para no mezclarse con trabajo en curso.

Notas:
- Si un test de dbt falla, `mensual` se detiene antes de publicar y deja el error en el log.
- El pipeline se puede reconstruir desde cero en cualquier equipo con acceso al portal (sección 9.4).

---

## 18. Exportaciones para la web

`exportacion.py` genera en `exports/web/` archivos JSON livianos (agregados, sin datos por cuenta ni por entidad). Las listas llevan un registro por línea, con fechas ISO y razones con seis decimales; el formato puede ajustarse en la fase 10, cuando se diseñe la web:

| Archivo | Contenido |
|---|---|
| `indicadores_sistema.json` | Serie mensual de los indicadores del sistema |
| `indicadores_segmento.json` | Series por segmento |
| `concentracion.json` | HHI y participación de las mayores por mes |
| `credito_composicion.json` | Mezcla de crédito por tipo y mes |
| `riesgos_resumen.json` | Número de entidades por semáforo y segmento, escenarios de sensibilidad |
| `metadatos.json` | Fecha de última actualización, primer y último mes de datos, versión del pipeline, filas de estados financieros y de volumen de crédito, y número de entidades |

Por defecto, la web muestra **solo agregados por segmento**; el detalle por entidad queda en el dashboard. Cambiar esto requiere aprobación.

---

## 19. Documentación

**Informe técnico (`informe/`, Quarto, HTML y PDF):**
1. Resumen ejecutivo
2. Contexto y planteamiento del problema
3. Objetivos y preguntas
4. Datos: fuentes, periodo, volumen, calidad
5. Metodología: arquitectura ELT, modelado, mapeo de cuentas, indicadores, módulo de riesgos, técnicas estadísticas
6. Resultados (P1 a P7), con gráficos generados desde los marts
7. Discusión: contraste de hipótesis H1 a H5
8. Recomendaciones
9. Limitaciones y trabajo futuro
10. Anexos: diccionario de datos, consultas clave, validación contra boletines

**README bilingüe:** problema, diagrama de arquitectura, stack, cómo ejecutar, hallazgos principales, limitaciones y enlaces (dashboard, informe, dbt docs, caso de estudio).

**`docs/decisiones.md`:** registro breve de cada decisión técnica (fecha, contexto, opción elegida, alternativas descartadas).

---

## 20. Riesgos del proyecto

| Riesgo | Efecto | Mitigación |
|---|---|---|
| Cambian formato, nombre o ubicación de los archivos | Falla la extracción | Validar esquema al cargar, fallar con mensaje claro, plan B manual |
| Cambios en el Catálogo Único de Cuentas | Indicadores mal calculados | `mapeo_cuentas.csv` con fechas de vigencia |
| Entidades que cambian de segmento | Pares mal definidos | Historial de segmento tipo SCD 2 |
| Fusiones, liquidaciones, entidades nuevas | Sesgo de supervivencia | Conservar entidades inactivas y marcar su estado |
| Volumen alto de datos | Lentitud | DuckDB, Parquet, filtrar temprano solo las cuentas necesarias |
| Sin datos geográficos | No se responde la pregunta por provincia | Confirmar en la fase 2; cruzar con el catastro de entidades de la SEPS si existe |
| Publicación limitada de Power BI en la web | No se puede embeber gratis | Proyecto PBIP, capturas, video y gráficos propios en la web |
| El portal bloquea descargas automáticas | La ejecución mensual falla | Ocurrió con los servidores de GitHub: el pipeline corre en un equipo en Ecuador (sección 17). Plan B manual en `data/raw/<base>/manual/` |
| Archivos grandes subidos por error a Git | Historial pesado y difícil de limpiar | `.gitignore`, hook `check-added-large-files` |

**Supuesto:** los datos de la SEPS son la fuente oficial y se usan tal como se reportan; el proyecto no audita la información de las entidades.

---

## 21. Plan por fases

Cada fase termina cuando se cumplen sus criterios. Marcar las casillas al cerrar.

Orden de trabajo: después de la fase 2 se construye primero una versión mínima de punta a punta, recorriendo las fases 3 a 5 solo con la base de estados financieros y cuatro indicadores (morosidad, solvencia, liquidez y ROA), validados contra un boletín y con un mart exportado. Así los problemas del mapeo de cuentas aparecen antes de construir el resto. Luego se amplía a volumen de crédito, los demás indicadores y marts, y se sigue con las fases 6 a 10.

### Fase 1 — Configuración
- [x] Repositorio con la estructura base de la sección 8 (las carpetas de cada fase se crean cuando esa fase las necesita)
- [x] `environment.yml`, `.gitignore`, `.gitattributes`, `.pre-commit-config.yaml`, `pyproject.toml`, `LICENSE`
- [x] `.github/workflows/ci.yml` con pre-commit y pytest en cada pull request
- [x] `python -m coopradar --help` funciona en Windows
- [x] `pre-commit run --all-files` pasa

`.sqlfluff` y `.env.example` se crean en las fases que los usan (4 y 3).

### Fase 2 — Exploración de fuentes
- [x] Diccionario de variables y metodología leídos
- [x] Muestra de cada base descargada y perfilada
- [x] `docs/fuentes.md` con estructura real, codificación, formatos, geografía y calendario de publicación
- [x] Identidad contable exacta verificada con datos reales
- [x] Ajustes a este documento propuestos y aprobados

### Fase 3 — Extracción y carga
- [x] Extracción detecta y descarga solo archivos nuevos
- [x] Manifiesto en DuckDB
- [x] Carga idempotente a `raw`
- [x] Tests de pytest pasan
- [x] Histórico completo desde febrero de 2015 cargado

En la versión mínima la fase 3 cubre solo estados financieros. Volumen de crédito se añade en la ampliación: una entrada en `extraccion.BASES` y sus columnas en `carga.COLUMNAS`, con alias para los nombres que cambian entre años (`CODIG DPA`, encabezados sin espacios).

### Fase 4 — Modelado con dbt
- [x] Staging de ambas bases
- [x] `mapeo_cuentas.csv` con fuentes documentadas
- [x] Intermediate y marts de la sección 11
- [x] Tests de datos, incluida la cuadratura, pasan

Versión mínima (diciembre de 2026): staging de estados financieros, `mapeo_cuentas.csv` para morosidad, solvencia, liquidez y ROA, `int_entidad_mes`, `int_saldos_por_rubro`, `int_indicadores_entidad_mes`, `dim_entidad`, `dim_segmento`, `dim_cuenta`, `fct_indicadores_mensuales` y los dos agregados, con 42 tests de datos (incluida la cuadratura) que pasan. Ampliación (diciembre de 2026): volumen de crédito, los indicadores restantes, `fct_concentracion`, `int_entidad_segmento_historial`, `dim_entidad_segmento`, `dim_tiempo`, `int_percentiles_pares` y `fct_saldos_mensuales`; 131 nodos de `dbt build` pasan. Los marts del módulo de riesgos (`fct_alertas_riesgo`, `fct_puntaje_camel`, `fct_sensibilidad_solvencia`) se construyen en la fase 6.

### Fase 5 — Validación
- [x] Tolerancia de validación acordada
- [x] `validacion_boletines.csv` con cifras publicadas por la SEPS (al menos 6 cortes distintos)
- [x] Indicadores del sistema dentro de la tolerancia; diferencias explicadas en el informe

Versión mínima (diciembre de 2026): morosidad, liquidez y ROA por segmento en 8 cortes (96 valores), dentro de ±0,10 pp salvo una excepción explicada; la solvencia aproximada no tiene equivalente publicado. En la ampliación se agregan los demás indicadores a la seed.

### Fase 6 — Análisis y módulo de riesgos
- [x] P1 a P7 respondidas con evidencia
- [x] H1 a H5 contrastadas
- [x] `fct_alertas_riesgo`, `fct_puntaje_camel` y `fct_sensibilidad_solvencia` construidos y probados

### Fase 7 — Dashboard
- [x] Tema JSON y fondos de página
- [x] Cinco páginas y tooltips
- [x] Capturas y video

El proyecto PBIP completo (modelo TMDL, medidas, seis páginas y sus visuales) lo genera `dashboard/generar_pbip.py` y valida contra los esquemas oficiales de PBIR. Se revisó en Power BI Desktop 2.159 el 15 de diciembre de 2026: carga sin errores, y las correcciones de esa revisión están en el generador, que sigue siendo la fuente de verdad. Las capturas de las cinco páginas y del tooltip, y el recorrido animado (`recorrido.gif`, 36 s), están en `dashboard/capturas/`. En el cierre del proyecto se rediseñó (paleta con un color fijo por segmento, títulos y filtros en el fondo, tarjetas y gráficos propios como medidas SVG, matriz de deterioro en Riesgos); el detalle está en `docs/decisiones.md`.

### Fase 8 — Orquestación
- [x] Flujo mensual corre de punta a punta (`python -m coopradar mensual`)
- [x] Marts publicados en el release `datos-latest`
- [x] JSON web actualizados automáticamente

Primera ejecución completa el 15 de diciembre de 2026: 4 min 48 s con el entorno sin activar, 154 nodos de dbt, 16 Parquet (54 MB) en `datos-latest` y el commit de `exports/web` en `main`. Falta registrar la tarea con `scripts/programar_tarea_mensual.ps1` en el equipo que la va a correr.

### Fase 9 — Documentación
- [x] Informe Quarto completo (HTML y PDF)
- [x] README bilingüe
- [x] dbt docs publicados en GitHub Pages

El sitio de GitHub Pages (rama `gh-pages`) tiene el informe en la raíz, su PDF en `informe.pdf` y los dbt docs en `dbt/`. Lo regenera y publica `python -m coopradar documentar`, que se corre a mano desde `main` cuando cambian el informe o los modelos.

El HTML del informe tiene tema propio: modo oscuro predeterminado sobre el fondo del dashboard y modo claro a un clic, tipografía Geist (también en los gráficos), barra fija con los enlaces del proyecto, minimapa de secciones y cifras clave en tarjetas. El PDF sigue en LaTeX con la misma identidad en el modo claro: Geist, portada con la franja de metadatos, índice en su propia página y cifras clave en tarjetas. El detalle está en `docs/decisiones.md`.

### Fase 10 — Caso de estudio
- [x] JSON finales para la web
- [x] Texto del caso de estudio (problema, datos, arquitectura, decisiones clave, hallazgos, riesgos, limitaciones)
- [x] Escenarios de sensibilidad de 1 a 8 puntos para el deslizador de la prueba de estrés de la web

El texto está en `docs/caso_estudio.md`. El portafolio web (anthonylopez-dev.github.io) lee los JSON de `exports/web` al compilarse; de la fase 8 solo cambió `metadatos.json`, que ahora incluye el volumen de datos que cita el caso de estudio.

---

## 22. Decisiones

| Decisión | Elección | Estado |
|---|---|---|
| Tipo de pipeline | ELT: Python extrae, DuckDB carga, dbt transforma | Tomada |
| Herramienta de dashboard | Power BI con diseño propio (tema JSON y fondos) | Tomada |
| Sistema operativo de desarrollo | Windows; CI en Linux | Tomada |
| Alcance de datos | Estados financieros y volumen de crédito, segmentos 1–3 y mutualistas, desde 2015 | Tomada |
| Orquestación | Programador de tareas de Windows en el equipo del autor (el portal bloquea a GitHub Actions); CI en GitHub Actions | Tomada (cambiada en la fase 8) |
| Procesamiento en Python | Polars | Tomada |
| Enfoque | Sistema completo, sin dirigirse a una cooperativa | Tomada |
| Gestión de riesgos | Alertas tempranas, puntaje tipo CAMEL y sensibilidad de solvencia | Tomada |
| Web | Solo agregados por segmento | Tomada |
| Nombre del proyecto | Coop Radar (repositorio y paquete `coopradar`) | Tomada |
| Orden de construcción | Versión mínima de estados financieros (4 indicadores) antes de ampliar | Tomada |
| Formato del dashboard | PBIP (texto versionable) en lugar de `.pbix` | Tomada |
| Fijación de versiones | A mano en `environment.yml`, sin archivo lock | Tomada |
| Repositorio | Público en GitHub, licencia MIT, una rama y un PR por fase | Tomada |
| Tolerancia de validación frente a boletines | ±0,10 pp absolutos por segmento, con excepciones documentadas | Tomada |
| Día del cron mensual | Día 22 de cada mes | Tomada |
| Persistencia de `data/raw` entre ejecuciones mensuales | Se conserva en el equipo que corre el pipeline; solo se descarga lo nuevo o modificado | Tomada (cambiada en la fase 8) |
| Carga de archivos con formatos distintos | Detección de formato por archivo y nombres de columna normalizados; valores intactos en raw | Tomada |
| Mezcla de cartera por entidad | Cuentas 14 de estados financieros (volumen de crédito no identifica a la entidad) | Tomada |
| Análisis por provincia | Solo para la colocación de crédito, con la geografía de volumen de crédito | Tomada |
| Grupo de pares de las mutualistas | Con el segmento 1 | Tomada |
| Diseño del informe web | Tema propio con modo oscuro predeterminado, Geist y la paleta de segmentos del dashboard | Tomada |
| Diseño del PDF del informe | LaTeX con estilo propio (Geist, portada, índice aparte); Typst descartado | Tomada |

---

## 23. Convenciones

- **Commits:** Conventional Commits en español (`feat: extraccion de estados financieros`, `fix: ...`, `docs: ...`, `test: ...`, `datos: ...`).
- **Ramas:** `main` estable; ramas `fase-N-descripcion` por fase, integradas con pull request.
- **Python:** tipado con anotaciones, funciones pequeñas, logging en lugar de `print`, configuración solo desde `config.py`.
- **SQL:** palabras clave en minúscula, CTEs con nombres descriptivos, un modelo por archivo, descripción y tests en un `.yml` por carpeta.
- **Fechas:** `fecha_corte` siempre como el último día del mes.
- **Montos:** USD con dos decimales; razones como decimales entre 0 y 1 (el formato porcentual se aplica en la presentación).
