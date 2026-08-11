begin;
drop view if exists api_quantumcore.departamentos_conectados;
drop function if exists api_quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text);
drop function if exists quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text);
commit;
