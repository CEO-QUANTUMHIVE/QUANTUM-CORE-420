begin;

-- Retrocede la memoria del departamento. Los resúmenes ya promovidos quedan:
-- la memoria es inmutable por disparador y borrarla no sería un retroceso,
-- sería perder lo aprendido.

drop function if exists public.contexto_de_departamento(uuid,integer);
drop function if exists api_quantumcore.contexto_de_departamento(uuid,integer);
drop function if exists quantumcore.contexto_de_departamento(uuid,integer);

drop function if exists api_quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb);
drop function if exists quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb);

commit;
