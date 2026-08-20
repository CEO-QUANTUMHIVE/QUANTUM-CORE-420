-- Alinear `memorias_globales.origen_tipo` con `resumenes_departamento`.
--
-- `armar_memoria_global` copia el `origen_tipo` del resumen origen a la
-- memoria general. La general sólo admitía ('trabajo','commit','entrega')
-- mientras el departamento admite seis ('trabajo','commit','entrega','sesion',
-- 'documento','evento'). Un resumen promovido con origen 'documento' o 'evento'
-- reventaba el CHECK de la general al consolidar. Se alinean los dos: la
-- general acepta ahora los mismos seis orígenes.

begin;

alter table quantumcore.memorias_globales
  drop constraint if exists memorias_globales_origen_tipo_check;

alter table quantumcore.memorias_globales
  add constraint memorias_globales_origen_tipo_check
  check (origen_tipo in ('trabajo', 'commit', 'entrega', 'sesion', 'documento', 'evento'));

commit;
