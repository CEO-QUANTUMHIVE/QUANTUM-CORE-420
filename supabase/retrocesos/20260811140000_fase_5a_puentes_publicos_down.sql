-- Retroceso de los puentes públicos de la Fase 5a.

begin;

drop function if exists public.departamentos_conectados();
drop function if exists public.registrar_departamento(text,text,text,text,text,text,bigint,text);
drop function if exists public.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text);
drop function if exists public.delegar_a_ceo(uuid,uuid,uuid,jsonb);
drop function if exists public.crear_objetivo(uuid,uuid,text,text,text,text);

commit;
