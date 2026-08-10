begin;

set local search_path = quantumcore, api_quantumcore, public, extensions, pg_catalog;

drop function if exists api_quantumcore.buscar_memoria_semantica(
  vector,
  integer,
  double precision
);
drop function if exists api_quantumcore.buscar_memoria_textual(text, integer);

drop view if exists api_quantumcore.trazabilidad_memoria;
drop view if exists api_quantumcore.decisiones_globales;
drop view if exists api_quantumcore.memorias_globales;
drop view if exists api_quantumcore.resumenes_departamento;
drop view if exists api_quantumcore.sesiones;

drop table if exists quantumcore.decisiones_globales;
drop table if exists quantumcore.memorias_globales;
drop table if exists quantumcore.resumenes_departamento;
drop table if exists quantumcore.sesiones;

drop function if exists quantumcore.impedir_mutacion_memoria();
drop function if exists quantumcore.validar_decision_global();
drop function if exists quantumcore.validar_memoria_global();
drop function if exists quantumcore.validar_resumen_departamento();
drop function if exists quantumcore.es_decision_actual(uuid);
drop function if exists quantumcore.es_memoria_actual(uuid);
drop function if exists quantumcore.es_resumen_actual(uuid);
drop function if exists quantumcore.es_validador_confianza(uuid, uuid, text);
drop function if exists quantumcore.puede_leer_contenido(uuid, text, boolean);
drop function if exists quantumcore.es_agente_activo();
drop function if exists quantumcore.rango_confianza(text);

alter table quantumcore.repositorios
  drop constraint if exists repositorios_id_departamento_unique;

commit;
