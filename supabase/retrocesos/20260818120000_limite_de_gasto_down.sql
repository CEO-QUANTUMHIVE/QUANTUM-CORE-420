begin;

drop function if exists public.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz);
drop function if exists api_quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz);
drop function if exists quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz);

commit;
