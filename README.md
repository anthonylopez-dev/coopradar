# Coop Radar

[Español](#español) · [English](#english)

## Español

Coop Radar descarga cada mes los estados financieros y el volumen de crédito que publica la Superintendencia de Economía Popular y Solidaria (SEPS) y calcula, desde las cuentas contables, los indicadores de morosidad, liquidez, solvencia, rentabilidad y eficiencia de las cooperativas de ahorro y crédito del Ecuador desde 2015. Con esos indicadores compara cada entidad con su grupo de pares y marca señales tempranas de deterioro.

El proyecto está en construcción. La especificación completa y el plan por fases están en [docs/especificacion.md](docs/especificacion.md), y las decisiones técnicas en [docs/decisiones.md](docs/decisiones.md).

### Datos

Los datos son públicos y los publica la SEPS en su [portal estadístico](https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/). Este repositorio no los redistribuye: el pipeline los descarga en cada ejecución. Las cifras se usan tal como las reportan las entidades, sin auditarlas.

El puntaje tipo CAMEL que calcula el proyecto es un indicador analítico. No es una calificación oficial de la SEPS ni de ninguna otra autoridad.

### Licencia

El código se publica con la licencia MIT. Ver [LICENSE](LICENSE).

## English

Coop Radar downloads the monthly financial statements and credit volume data published by Ecuador's Superintendency of Popular and Solidarity Economy (SEPS). From the accounting balances it computes delinquency, liquidity, solvency, profitability and efficiency ratios for the country's credit unions since 2015, benchmarks each one against its peer group and flags early signs of deterioration.

The project is a work in progress. The full specification and phase plan (in Spanish) are in [docs/especificacion.md](docs/especificacion.md).

The data is public and comes from the SEPS [statistics portal](https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/). This repository does not redistribute it; the pipeline downloads it on every run. The CAMEL-style score is an analytical indicator, not an official rating.

The code is released under the MIT license.
