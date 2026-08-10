-- Retroceso de la Fase 4 — GitHub App y coordinación Git
-- Elimina cron, vista, funciones, tablas y columnas en orden inverso.

begin;

select cron.unschedule('quantumcore-conciliar-ramas');

drop view if exists api_quantumcore.ramas_con_estado;

drop function if exists api_quantumcore.github_webhook(uuid, uuid, text, text, text, jsonb);

drop function if exists quantumcore.github_conciliar_ramas();
drop function if exists quantumcore.github_actualizar_verificacion(uuid, uuid, uuid, text, text, text);
drop function if exists quantumcore.github_registrar_commit(uuid, uuid, text, text, text, timestamptz, uuid, uuid);
drop function if exists quantumcore.github_registrar_rama(uuid, uuid, text, text, uuid, boolean);
drop function if exists quantumcore.github_registrar_webhook(uuid, uuid, text, text, text, jsonb);

drop table if exists quantumcore.verificaciones;
drop table if exists quantumcore.commits;
drop table if exists quantumcore.ramas;
drop table if exists quantumcore.eventos_github;

alter table quantumcore.repositorios
  drop column if exists prefijo_rama_autorizado,
  drop column if exists instalacion_github_id;

commit;
