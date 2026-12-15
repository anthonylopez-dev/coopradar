# Diccionario de indicadores

Fórmulas de los indicadores de `fct_indicadores_mensuales`. Las cuentas de cada rubro están en `dbt/seeds/mapeo_cuentas.csv` y salen de la ficha metodológica de indicadores financieros de la SEPS, versión 3.0 (julio de 2026): https://estadisticas.seps.gob.ec/wp-content/uploads/2026/07/Fichas-Metodologicas-de-Indicadores-Financieros_V3.0.pdf

Reglas comunes:

- Las razones se guardan como decimales (0,0791 es 7,91 %).
- Un indicador es NULL cuando su denominador es nulo, cero o negativo. La ficha de la SEPS pone cero en esos casos y también cuando el numerador es cero o negativo; aquí un numerador negativo se conserva (un ROA negativo es una pérdida).
- Los saldos vacíos de la base cuentan como cero al sumar un rubro.
- Para segmento y sistema se usa la razón de sumas: suma de numeradores sobre suma de denominadores, solo con las entidades que tienen denominador. Por eso cada indicador guarda también su numerador y su denominador.
- Validación: la morosidad, la liquidez y el ROA por segmento coinciden con los boletines de la SEPS dentro de ±0,10 pp en 8 cortes (ver la sección de validación de `informe/informe.qmd`). En el ROA de un segmento con entidades que cambiaron de segmento durante el año puede haber diferencias de milésimas de punto, porque la SEPS promedia el activo del segmento mes a mes.

## Rubros

| Rubro | Cuentas | Nota |
|---|---|---|
| activo | 1 | |
| patrimonio | 3 | |
| ingresos | 5 | Acumulado del año |
| gastos | 4 | Acumulado del año |
| cartera_bruta | 14 − 1499 | 1499 (provisiones) viene con signo negativo, así que se suma su valor absoluto |
| cartera_improductiva | 1425 a 1472, 1479, 1481, 1483, 1485, 1487 y 1489 | Cartera que no devenga intereses y vencida, de todos los tipos de crédito. 18 de estas cuentas existen solo hasta abril de 2021 |
| fondos_disponibles | 11 | |
| depositos_corto_plazo | 2101, 2102, 210305 y 210310 | Depósitos a la vista, operaciones de reporto y depósitos a plazo de 1 a 90 días |

## Morosidad de cartera

Cartera improductiva / cartera bruta.

Sigue la ficha de la SEPS (indicador 5, "Morosidad de cartera total"). La ficha separa el cálculo hasta abril de 2021 del posterior porque cambia la segmentación del crédito, pero las dos versiones suman las mismas cuentas de cartera improductiva que existan en cada fecha, así que un solo conjunto de cuentas sirve para todo el periodo.

Lectura: más alto es peor.

## Solvencia aproximada

(Patrimonio + resultado del año no cerrado) / activo.

- De enero a noviembre el numerador es 3 + 5 − 4, porque el resultado del año todavía no está en la cuenta 3.
- En diciembre el numerador es 3, porque el resultado ya se cerró dentro del patrimonio.

El resultado no se anualiza: es patrimonio contable a la fecha de corte. No es la solvencia oficial de la SEPS, que usa patrimonio técnico constituido sobre activos ponderados por riesgo y necesita información que no es pública. Tampoco es el FK de la ficha (indicador 55), que además resta otros ingresos.

Lectura: más alto es más colchón.

## Liquidez

Fondos disponibles / depósitos de corto plazo.

Sigue la ficha de la SEPS (indicador 52, "Fondos disponibles sobre total de depósitos a corto plazo"): 11 / (2101 + 2102 + 210305 + 210310).

Lectura: más alto es más holgura.

## ROA

Resultado anualizado / activo promedio, como en la ficha de la SEPS (indicador 35):

- De enero a noviembre: (5 − 4) × 12 / mes, sobre el promedio del activo desde diciembre del año anterior hasta el mes de corte. Si falta alguno de esos meses (todo 2015 hasta noviembre, o una entidad que empieza a reportar a mitad de año) el ROA es NULL.
- En diciembre: (5 − 4) sobre el activo de diciembre, sin promedio. En diciembre, 5 − 4 es igual a 3603 + 3604 (utilidad o pérdida del ejercicio), que es lo que usa la ficha.

Lectura: más alto es mejor.
