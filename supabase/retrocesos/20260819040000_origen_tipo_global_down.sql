begin;

alter table quantumcore.memorias_globales
  drop constraint if exists memorias_globales_origen_tipo_check;

alter table quantumcore.memorias_globales
  add constraint memorias_globales_origen_tipo_check
  check (origen_tipo in ('trabajo', 'commit', 'entrega'));

commit;
