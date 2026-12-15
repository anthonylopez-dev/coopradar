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

## Pendiente: persistencia de `data/raw` en GitHub Actions

GitHub borra las cachés que llevan 7 días sin usarse, así que con una ejecución mensual la caché de `data/raw` siempre estaría vacía. Se decide al cerrar la fase 2, con el volumen real de los archivos medido.
