-- Regresión de la macro dividir: con expresiones compuestas, (6 - 2) / (4 - 2) debe dar 2, y un
-- denominador no positivo debe dar NULL.
select *
from (
    select
        {{ dividir('6 - 2', '4 - 2') }} as compuesta,
        {{ dividir('1', '2 - 2') }} as denominador_cero,
        {{ dividir('1', '1 - 2') }} as denominador_negativo
) as casos
where
    compuesta != 2
    or denominador_cero is not null
    or denominador_negativo is not null
