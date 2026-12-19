# Diccionario de indicadores

Fórmulas de los indicadores de `fct_indicadores_mensuales`. Las cuentas de cada rubro están en `dbt/seeds/mapeo_cuentas.csv` y salen de la ficha metodológica de indicadores financieros de la SEPS, versión 3.0 (julio de 2026): https://estadisticas.seps.gob.ec/wp-content/uploads/2026/07/Fichas-Metodologicas-de-Indicadores-Financieros_V3.0.pdf

Reglas comunes:

- Las razones se guardan como decimales (0,0791 es 7,91 %).
- Un indicador es NULL cuando su denominador es nulo, cero o negativo. La ficha de la SEPS pone cero en esos casos y también cuando el numerador es cero o negativo; aquí un numerador negativo se conserva (un ROA negativo es una pérdida).
- Los saldos vacíos de la base cuentan como cero al sumar un rubro.
- Para segmento y sistema se usa la razón de sumas: suma de numeradores sobre suma de denominadores, solo con las entidades que tienen denominador. Por eso cada indicador guarda también su numerador y su denominador.
- Validación: morosidad, cobertura, liquidez, ROA, ROE, eficiencia e intermediación por segmento coinciden con los boletines de la SEPS dentro de ±0,10 pp en 8 cortes, salvo dos diferencias explicadas por la fuente (ver la sección de validación de `informe/informe.qmd`). En el ROA y el ROE de un segmento con entidades que cambiaron de segmento durante el año puede haber diferencias de milésimas de punto, porque la SEPS promedia el activo y el patrimonio del segmento mes a mes. La solvencia aproximada, el crecimiento y la mezcla de cartera no tienen equivalente publicado.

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
| provisiones_cartera | −1499 | Valor absoluto de las provisiones para créditos incobrables |
| gastos_operacion | 45 | |
| margen_financiero_neto | 51 − 41 + 52 + 54 − 42 + 53 − 43 − 44 | Intereses, comisiones, servicios y utilidades financieras, menos sus costos y las provisiones |
| depositos_vista_plazo | 2101 + 2103 | |
| obligaciones_publico | 21 | |
| cartera_productivo | 1401, 1405, 1406 y sus equivalentes en cada bloque de 8 cuentas hasta 1472 | Comercial prioritario y ordinario y productivo antes de mayo de 2021; productivo después |
| cartera_consumo | 1402, 1407 y equivalentes | Consumo prioritario y ordinario antes de mayo de 2021 |
| cartera_inmobiliario | 1403 y equivalentes | |
| cartera_microcredito | 1404 y equivalentes | |
| cartera_vivienda_interes_social_publico | 1408 y equivalentes | |
| cartera_educativo | 1473 a 1489 impares | |

Las cuentas 1401 a 1472 van en bloques de 8, uno por estado (por vencer, refinanciada y reestructurada por vencer, que no devenga intereses en sus tres variantes, vencida en sus tres variantes); dentro de cada bloque, la posición indica el tipo de crédito. Las seis carteras por tipo suman la cartera bruta.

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

## ROE

Resultado anualizado / patrimonio promedio, como en la ficha de la SEPS (indicador 34):

- De enero a noviembre: (5 − 4) × 12 / mes, sobre el promedio del patrimonio desde diciembre del año anterior hasta el mes de corte. NULL si falta alguno de esos meses.
- En diciembre: (5 − 4) sobre el patrimonio de diciembre sin el resultado del año (3 − (5 − 4)), sin promedio.

Lectura: más alto es mejor.

## Cobertura de la cartera improductiva

Provisiones de cartera / cartera improductiva: |1499| / cartera improductiva, como la cobertura de la cartera problemática de la ficha (indicador 18).

Lectura: más alto es mejor; por encima de 1, las provisiones cubren toda la cartera improductiva.

## Eficiencia operativa

Gastos de operación / margen financiero neto: 45 / (51 − 41 + 52 + 54 − 42 + 53 − 43 − 44), el grado de absorción del margen financiero neto de la ficha (indicador 32). La ficha calcula el indicador también con margen negativo; aquí es NULL, como cualquier razón con denominador no positivo.

Lectura: más bajo es mejor; por encima de 1, los gastos de operación consumen todo el margen.

## Intermediación financiera

Cartera bruta / (depósitos a la vista + depósitos a plazo): (14 − 1499) / (2101 + 2103), como en la ficha (indicador 36).

Lectura: cuánto de lo captado se presta.

## Crecimiento interanual

(Saldo del mes − saldo del mismo mes del año anterior) / saldo del mismo mes del año anterior, para el activo (1), la cartera bruta (14 − 1499) y los depósitos (21, obligaciones con el público). NULL si la entidad no reportó doce meses antes. Para segmento y sistema, la razón de sumas da el crecimiento del agregado de las entidades presentes en los dos meses.

## Mezcla de cartera

Cartera de cada tipo / cartera bruta, para productivo, consumo, inmobiliario, microcrédito, vivienda de interés social y público y educativo. Las categorías son las mismas de `homologacion_tipo_credito.csv` en volumen de crédito.

## Concentración

`fct_concentracion`, por mes y por ámbito (cada segmento y el sistema), sobre activo y sobre cartera bruta:

- Índice de Herfindahl-Hirschman: suma de las participaciones de cada entidad, en porcentaje, al cuadrado (de 0 a 10 000).
- Participación de las 5 y de las 10 entidades mayores: su saldo sumado sobre el total.

## Módulo de riesgos

### Alertas tempranas (`fct_alertas_riesgo`)

Para cada entidad, mes e indicador de `umbrales_alertas.csv`, el percentil de riesgo es el percentil dentro del grupo de pares si un valor alto es riesgoso, y 1 − percentil si lo es un valor bajo. El semáforo es rojo desde el percentil de riesgo 0,90, amarillo desde 0,75 y verde por debajo.

| Indicador | Riesgoso si es |
|---|---|
| morosidad, mezcla_microcredito, mezcla_consumo, intermediacion, eficiencia | alto |
| cobertura, liquidez, solvencia, roa, roe | bajo |

`deterioro_6m` y `deterioro_12m` son el cambio del indicador frente a 6 y 12 meses antes, con signo positivo cuando el cambio va en la dirección del riesgo.

### Puntaje tipo CAMEL (`fct_puntaje_camel`)

Indicador analítico, no una calificación oficial. Cada indicador se puntúa de 1 (mejor) a 5 (peor) según el quintil de su percentil de riesgo dentro del grupo de pares: 1 + ⌊percentil de riesgo × 5⌋, con tope en 5.

- C: solvencia.
- A: promedio de los puntos de morosidad y cobertura.
- M: eficiencia.
- E: ROA.
- L: liquidez.

El puntaje compuesto es el promedio ponderado de los cinco componentes con los pesos de `var('pesos_camel')` (iguales por defecto), y es NULL si falta alguno. La alerta compuesta es el número de indicadores en rojo de la entidad en el mes (`indicadores_en_rojo`).

### Sensibilidad de la solvencia (`fct_sensibilidad_solvencia`)

Para cada entidad y escenario de `escenarios_sensibilidad.csv` (alzas de la morosidad de 1 a 8 puntos; `moderado` es +2 y `severo` es +5): pérdida = cartera bruta × aumento de morosidad × severidad; patrimonio estresado = patrimonio − pérdida; solvencia estresada = patrimonio estresado / (activo − pérdida). El patrimonio es el numerador de la solvencia aproximada (incluye el resultado del año no cerrado). Por segmento y mes se suman los componentes y se cuentan las entidades con patrimonio estresado negativo y las que quedan por debajo del percentil 10 histórico de la solvencia de su segmento (todas las entidades y meses del segmento).
