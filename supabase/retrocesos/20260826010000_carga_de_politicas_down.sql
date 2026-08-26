-- Retroceso: retira las funciones para cargar políticas y marcar salud.
--
-- Las filas que ya se cargaron en `politicas_enrutamiento` no se tocan: son
-- configuración del usuario, no artefactos de la migración. Si además se
-- quieren descartar, se pausan a mano:
--   update quantumcore.politicas_enrutamiento set estado = 'pausada';

begin;

drop function if exists public.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text);
drop function if exists api_quantumcore.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text);
drop function if exists quantumcore.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text);

drop function if exists public.marcar_salud_de_proveedor(text,text,text);
drop function if exists api_quantumcore.marcar_salud_de_proveedor(text,text,text);
drop function if exists quantumcore.marcar_salud_de_proveedor(text,text,text);

commit;
