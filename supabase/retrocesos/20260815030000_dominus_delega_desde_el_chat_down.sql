begin;

-- Retrocede la delegación desde el chat. `crear_objetivo` y `delegar_a_ceo`
-- quedan intactas: esta migración sólo agregó el envoltorio.

drop function if exists public.delegar_como_dominus(uuid,text,text,text,text);
drop function if exists api_quantumcore.delegar_como_dominus(uuid,text,text,text,text);
drop function if exists quantumcore.delegar_como_dominus(uuid,text,text,text,text);

commit;
