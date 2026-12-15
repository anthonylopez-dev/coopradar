-- Sensibilidad de la solvencia por segmento, mes y escenario. En cada entidad, la morosidad sube
-- aumento_morosidad_pp puntos y esa cartera se pierde con la severidad del escenario:
-- pérdida = cartera bruta × aumento × severidad; patrimonio estresado = patrimonio − pérdida;
-- solvencia estresada = patrimonio estresado / (activo − pérdida). El patrimonio incluye el
-- resultado del año no cerrado, como la solvencia aproximada.
with entidades as (
    select
        indicadores.ruc,
        indicadores.fecha_corte,
        entidad_mes.segmento,
        indicadores.activo,
        indicadores.cartera_bruta,
        indicadores.solvencia_numerador as patrimonio,
        indicadores.solvencia
    from {{ ref('int_indicadores_entidad_mes') }} as indicadores
    inner join {{ ref('int_entidad_mes') }} as entidad_mes
        on
            indicadores.ruc = entidad_mes.ruc
            and indicadores.fecha_corte = entidad_mes.fecha_corte
),

-- Percentil 10 de la solvencia de las entidades de cada segmento en todo el histórico.
umbral_historico as (
    select
        segmento,
        quantile_cont(solvencia, 0.10) as solvencia_p10_historico
    from entidades
    group by segmento
),

estresadas as (
    select
        entidades.ruc,
        entidades.fecha_corte,
        entidades.segmento,
        entidades.activo,
        entidades.patrimonio,
        escenarios.escenario,
        umbral_historico.solvencia_p10_historico,
        entidades.cartera_bruta * escenarios.aumento_morosidad_pp / 100
        * escenarios.severidad_perdida as perdida
    from entidades
    cross join {{ ref('escenarios_sensibilidad') }} as escenarios
    inner join umbral_historico on entidades.segmento = umbral_historico.segmento
)

select
    fecha_corte,
    segmento,
    escenario,
    any_value(solvencia_p10_historico) as solvencia_p10_historico,
    count(*) as entidades,
    sum(activo) as activo,
    sum(patrimonio) as patrimonio,
    sum(perdida) as perdida,
    {{ dividir('sum(patrimonio)', 'sum(activo)') }} as solvencia,
    {{ dividir('sum(patrimonio - perdida)', 'sum(activo - perdida)') }} as solvencia_estresada,
    count(*) filter (where patrimonio - perdida < 0) as entidades_patrimonio_negativo,
    count(*) filter (
        where {{ dividir('patrimonio - perdida', 'activo - perdida') }} < solvencia_p10_historico
    ) as entidades_bajo_p10_historico
from estresadas
group by fecha_corte, segmento, escenario
