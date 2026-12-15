-- dim_tiempo asigna un solo evento por mes, así que los eventos no pueden solaparse.
select
    a.evento,
    b.evento as evento_solapado
from {{ ref('eventos') }} as a
inner join {{ ref('eventos') }} as b
    on
        a.evento < b.evento
        and a.fecha_inicio <= b.fecha_fin
        and b.fecha_inicio <= a.fecha_fin
