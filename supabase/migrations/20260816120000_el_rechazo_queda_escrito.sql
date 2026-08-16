-- Que un trabajo fallido deje escrito por qué falló.
--
-- `rechazar_trabajo` nunca llegaba a guardar nada cuando lo pedía un CEO
-- departamental. Exigía `r.nodo_id = p_nodo_id`, y el CEO corre sin nodo: la
-- reserva se crea con `nodo_id` nulo y el rechazo llega con `p_nodo_id` nulo.
-- En SQL `NULL = NULL` no es verdadero, es nulo, así que la fila nunca
-- coincidía. La función devolvía `false` sin levantar excepción y el motivo
-- quedaba sólo en la pantalla de quien lo corrió.
--
-- El efecto real, medido el 16 de agosto de 2026: cinco trabajos gastaron sus
-- cinco intentos dejando cinco `trabajo.reservado` y ningún rechazo. Sin ese
-- rastro, el bug que los hacía fallar se diagnosticó a ciegas y se anotó mal
-- dos veces.
--
-- Qué cambia:
--
-- 1. `is not distinct from` en vez de `=`, que sí trata nulo contra nulo como
--    coincidencia. Sirve igual para un CEO sin nodo y para un nodo real.
-- 2. La autorización pasa a ser la misma que la de `completar_trabajo`: la
--    reserva activa y no vencida, identificada por la huella del token. Es la
--    prueba de posesión que ya usa la entrega. Rechazar puede menos que
--    entregar, así que no afloja nada que la entrega no afloje ya.
--    `agente_servicio_autorizado` exige un nodo saludable con capacidades y un
--    usuario detrás; mientras `nodos` esté vacía, ningún CEO puede cumplirla.
-- 3. El actor de la auditoría deja de ser `nodo:null`: si no hay nodo, se
--    registra el agente de la reserva, igual que hace `reclamar_trabajo`.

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
  v_correlacion_id  uuid;
  v_agente_id       uuid;
  v_nodo_id         uuid;
  v_actor           text;
begin
  select t.departamento_id, t.correlacion_id, r.agente_id, r.nodo_id
  into v_departamento_id, v_correlacion_id, v_agente_id, v_nodo_id
  from quantumcore.trabajos t
  join quantumcore.reservas r on r.trabajo_id = t.id
  where t.id = p_trabajo_id
    and r.huella_token = p_huella_token
    and r.nodo_id is not distinct from p_nodo_id
    and r.estado = 'activa'
    and r.vence_en > now()
  for update of t, r;

  if v_departamento_id is null then return false; end if;

  -- Si viene un nodo, sigue teniendo que estar autorizado. Si no viene, la
  -- huella de la reserva es la identidad, igual que en `completar_trabajo`.
  if p_nodo_id is not null and quantumcore.agente_servicio_autorizado(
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

  v_actor := coalesce('nodo:' || v_nodo_id::text, 'agente:' || v_agente_id::text, 'sin-identidad');

  insert into quantumcore.auditoria
    (departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
     recurso_id, resultado, detalle, correlacion_id)
  values (
    v_departamento_id, p_actor_usuario_id, v_actor,
    'rechazar_trabajo', 'trabajo', p_trabajo_id::text, 'rechazado',
    jsonb_build_object('motivo', p_motivo), v_correlacion_id
  );

  perform quantumcore.registrar_evento_interno(
    v_departamento_id, 'trabajo.fallido', v_actor,
    'trabajo', p_trabajo_id::text, 'departamento', v_departamento_id,
    'trabajo-fallido:' || p_trabajo_id::text,
    jsonb_build_object('trabajo_id', p_trabajo_id, 'motivo', p_motivo),
    v_correlacion_id
  );
  return true;
end;
$$;

comment on function quantumcore.rechazar_trabajo(uuid,text,text,uuid,uuid) is
  'Marca un trabajo como fallido dejando el motivo escrito. Autoriza por la '
  'huella de la reserva activa, igual que completar_trabajo. Si se pasa un '
  'nodo, además exige que el nodo esté autorizado.';

commit;
