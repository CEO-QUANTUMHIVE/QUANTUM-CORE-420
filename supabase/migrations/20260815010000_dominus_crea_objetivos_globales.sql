begin;

-- Dominus interpreta objetivos globales y delega (§5.2 del plan maestro),
-- así que un administrador global tiene que poder crear el objetivo de
-- cualquier departamento. La versión anterior sólo aceptaba a un agente del
-- propio departamento, y un administrador global no puede tener departamento
-- por el check de `agentes`: la combinación dejaba a Dominus sin poder abrir
-- ningún objetivo.

create or replace function quantumcore.crear_objetivo(
  p_actor_usuario_id    uuid,
  p_departamento_id     uuid,
  p_titulo              text,
  p_descripcion         text,
  p_resultado_esperado  text,
  p_clave_idempotencia  text
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_agente_id uuid;
  v_id        uuid;
begin
  -- Agente del propio departamento, o administrador global.
  select a.id into v_agente_id
  from quantumcore.agentes a
  where a.usuario_id = p_actor_usuario_id
    and a.estado = 'activo'
    and (a.departamento_id = p_departamento_id or a.rol = 'administrador_global')
  order by (a.departamento_id = p_departamento_id) desc
  limit 1;

  if v_agente_id is null then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  insert into quantumcore.objetivos (
    departamento_id, creador_agente_id, titulo, descripcion,
    resultado_esperado, clave_idempotencia, estado
  ) values (
    p_departamento_id, v_agente_id, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia, 'aprobado'
  )
  on conflict (creador_agente_id, clave_idempotencia) do nothing
  returning id into v_id;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    p_departamento_id, p_actor_usuario_id, v_agente_id::text,
    'crear_objetivo', 'objetivo', v_id::text, 'permitido',
    jsonb_build_object('estado_insercion', case when v_id is null then 'duplicado' else 'creado' end)
  );

  return v_id;
end;
$$;

commit;
