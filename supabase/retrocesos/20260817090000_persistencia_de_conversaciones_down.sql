begin;

drop function if exists public.limpiar_conversacion(uuid);
drop function if exists public.agregar_turno(uuid, jsonb);
drop function if exists public.turnos_de_conversacion(uuid);
drop function if exists quantumcore.limpiar_conversacion(uuid);
drop function if exists quantumcore.agregar_turno(uuid, jsonb);
drop function if exists quantumcore.turnos_de_conversacion(uuid);
drop table if exists quantumcore.conversaciones;

commit;
