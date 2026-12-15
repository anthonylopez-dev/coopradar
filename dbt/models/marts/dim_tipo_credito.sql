select
    tipo_credito,
    categoria
from {{ ref('homologacion_tipo_credito') }}
