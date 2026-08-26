-- Retroceso: retira la delegación de planes multi-tarea.
--
-- Los objetivos y trabajos ya creados no se tocan: son trabajo real, con su
-- rama y su historial. Sólo desaparece la puerta para crear más de esta forma.

begin;

drop function if exists public.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb);
drop function if exists api_quantumcore.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb);
drop function if exists quantumcore.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb);

commit;
