-- Las mutualistas son 4 entidades: para percentiles y alertas cuentan con el segmento 1.
select
    segmento,
    grupo_pares,
    orden
from (
    values
        ('SEGMENTO 1', 'SEGMENTO 1', 1),
        ('SEGMENTO 1 MUTUALISTA', 'SEGMENTO 1', 2),
        ('SEGMENTO 2', 'SEGMENTO 2', 3),
        ('SEGMENTO 3', 'SEGMENTO 3', 4)
) as segmentos (segmento, grupo_pares, orden)
