begin;

drop function if exists public.borrar_resumen_departamento(uuid,uuid);
drop function if exists public.borrar_memoria_global(uuid,uuid);
drop function if exists public.revertir_memoria(uuid,uuid);
drop function if exists api_quantumcore.borrar_resumen_departamento(uuid,uuid);
drop function if exists api_quantumcore.borrar_memoria_global(uuid,uuid);
drop function if exists api_quantumcore.revertir_memoria(uuid,uuid);
drop function if exists quantumcore.borrar_resumen_departamento(uuid,uuid);
drop function if exists quantumcore.borrar_memoria_global(uuid,uuid);
drop function if exists quantumcore.revertir_memoria(uuid,uuid);

commit;
