begin;

create or replace function public.nodo_reclamar_trabajo(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_repositorio_id uuid,
  p_nodo_id uuid, p_huella_token text
)
returns jsonb language sql security invoker set search_path = ''
as 'select api_quantumcore.nodo_reclamar_trabajo(p_actor_usuario_id,p_departamento_id,p_repositorio_id,p_nodo_id,p_huella_token)';
create or replace function public.nodo_renovar_reserva(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text
)
returns boolean language sql security invoker set search_path = ''
as 'select api_quantumcore.nodo_renovar_reserva(p_actor_usuario_id,p_departamento_id,p_nodo_id,p_trabajo_id,p_huella_token)';
create or replace function public.nodo_publicar_avance(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text, p_avance jsonb
)
returns boolean language sql security invoker set search_path = ''
as 'select api_quantumcore.nodo_publicar_avance(p_actor_usuario_id,p_departamento_id,p_nodo_id,p_trabajo_id,p_huella_token,p_avance)';
create or replace function public.nodo_completar_trabajo(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text, p_resumen text,
  p_evidencias jsonb, p_resultado jsonb
)
returns uuid language sql security invoker set search_path = ''
as 'select api_quantumcore.nodo_completar_trabajo(p_actor_usuario_id,p_departamento_id,p_nodo_id,p_trabajo_id,p_huella_token,p_resumen,p_evidencias,p_resultado)';
create or replace function public.nodo_rechazar_trabajo(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text, p_motivo text
)
returns boolean language sql security invoker set search_path = ''
as 'select api_quantumcore.nodo_rechazar_trabajo(p_actor_usuario_id,p_departamento_id,p_nodo_id,p_trabajo_id,p_huella_token,p_motivo)';
create or replace function public.nodo_ingresar_evento(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid, p_sobre jsonb
)
returns jsonb language sql security invoker set search_path = ''
as 'select api_quantumcore.nodo_ingresar_evento(p_actor_usuario_id,p_departamento_id,p_nodo_id,p_sobre)';

drop function if exists quantumcore.nodo_tiene_accion(uuid,uuid,text);
notify pgrst, 'reload schema';
commit;
