-- Retroceso: vuelve `rechazar_trabajo` a como estaba antes del 16 de agosto.
--
-- Ojo con lo que se recupera: con esta versión, un CEO departamental que corre
-- sin nodo **no puede dejar escrito por qué falló un trabajo**. La función
-- devuelve `false` en silencio y el motivo se pierde. Está documentado en
-- `documentacion/ERRORES_Y_TRAMPAS.md`, trampa 2.

begin;

create or replace function quantumcore.rechazar_trabajo(
  p_trabajo_id uuid,
  p_huella_token text,
  p_motivo text,
  p_actor_usuario_id uuid,
  p_nodo_id uuid
)
returns boolean
language plpgsql
set search_path = ''
as $$
declare
  v_departamento_id uuid;
  v_correlacion_id uuid;
begin
  select t.departamento_id, t.correlacion_id
  into v_departamento_id, v_correlacion_id
  from quantumcore.trabajos t
  join quantumcore.reservas r on r.trabajo_id = t.id
  where t.id = p_trabajo_id and r.huella_token = p_huella_token
    and r.nodo_id = p_nodo_id and r.estado = 'activa' and r.vence_en > now()
  for update of t, r;
  if v_departamento_id is null then return false; end if;
  if quantumcore.agente_servicio_autorizado(
      p_actor_usuario_id, v_departamento_id, p_nodo_id
    ) is null then
    return false;
  end if;

  update quantumcore.reservas
  set estado = 'liberada', liberada_en = now(), motivo_liberacion = p_motivo
  where trabajo_id = p_trabajo_id and huella_token = p_huella_token and estado = 'activa';
  update quantumcore.trabajos
  set estado = 'fallido', motivo_detencion = p_motivo, terminado_en = now()
  where id = p_trabajo_id;
  insert into quantumcore.auditoria
    (departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
     recurso_id, resultado, detalle, correlacion_id)
  values (
    v_departamento_id, p_actor_usuario_id, 'nodo:' || p_nodo_id::text,
    'rechazar_trabajo', 'trabajo', p_trabajo_id::text, 'rechazado',
    jsonb_build_object('motivo', p_motivo), v_correlacion_id
  );
  perform quantumcore.registrar_evento_interno(
    v_departamento_id, 'trabajo.fallido', 'nodo:' || p_nodo_id::text,
    'trabajo', p_trabajo_id::text, 'departamento', v_departamento_id,
    'trabajo-fallido:' || p_trabajo_id::text,
    jsonb_build_object('trabajo_id', p_trabajo_id, 'motivo', p_motivo),
    v_correlacion_id
  );
  return true;
end;
$$;

commit;
