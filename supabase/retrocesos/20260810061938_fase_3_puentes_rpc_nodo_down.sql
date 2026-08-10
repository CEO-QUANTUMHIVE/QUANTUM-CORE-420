begin;
drop function if exists public.nodo_ingresar_evento(uuid,uuid,uuid,jsonb);
drop function if exists public.nodo_rechazar_trabajo(uuid,uuid,uuid,uuid,text,text);
drop function if exists public.nodo_completar_trabajo(uuid,uuid,uuid,uuid,text,text,jsonb,jsonb);
drop function if exists public.nodo_publicar_avance(uuid,uuid,uuid,uuid,text,jsonb);
drop function if exists public.nodo_renovar_reserva(uuid,uuid,uuid,uuid,text);
drop function if exists public.nodo_reclamar_trabajo(uuid,uuid,uuid,uuid,text);
notify pgrst, 'reload schema';
commit;
