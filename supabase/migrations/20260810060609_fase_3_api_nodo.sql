begin;

create or replace function quantumcore.agente_servicio_autorizado(
  p_usuario_id uuid,
  p_departamento_id uuid,
  p_nodo_id uuid
)
returns uuid
language sql
stable
security invoker
set search_path = ''
as $$
  select a.id
  from quantumcore.agentes a
  join quantumcore.nodos n
    on n.id = p_nodo_id and n.departamento_id = p_departamento_id
  where a.usuario_id = p_usuario_id
    and a.departamento_id = p_departamento_id
    and a.tipo = 'servicio'
    and a.estado = 'activo'
    and n.estado = 'saludable'
    and exists (
      select 1 from quantumcore.capacidades c
      where c.nodo_id = n.id and c.departamento_id = p_departamento_id
        and c.estado = 'activo' and c.vigente_desde <= now()
        and (c.vigente_hasta is null or c.vigente_hasta > now())
    )
  limit 1;
$$;

create or replace function quantumcore.rechazar_trabajo(
  p_trabajo_id uuid,
  p_huella_token text,
  p_motivo text,
  p_actor_usuario_id uuid,
  p_nodo_id uuid
)
returns boolean
language plpgsql
security invoker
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

create or replace function api_quantumcore.nodo_reclamar_trabajo(
  p_actor_usuario_id uuid,
  p_departamento_id uuid,
  p_repositorio_id uuid,
  p_nodo_id uuid,
  p_huella_token text
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_agente_id uuid;
  v_trabajo quantumcore.trabajos;
begin
  v_agente_id := quantumcore.agente_servicio_autorizado(
    p_actor_usuario_id, p_departamento_id, p_nodo_id
  );
  if v_agente_id is null then
    raise exception using errcode = '42501', message = 'nodo o identidad no autorizados';
  end if;
  v_trabajo := quantumcore.reclamar_trabajo(
    p_departamento_id, p_repositorio_id, v_agente_id, p_nodo_id,
    p_huella_token, interval '5 minutes'
  );
  if v_trabajo.id is null then return null; end if;
  return to_jsonb(v_trabajo);
end;
$$;

create or replace function api_quantumcore.nodo_renovar_reserva(
  p_actor_usuario_id uuid,
  p_departamento_id uuid,
  p_nodo_id uuid,
  p_trabajo_id uuid,
  p_huella_token text
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  if quantumcore.agente_servicio_autorizado(
      p_actor_usuario_id, p_departamento_id, p_nodo_id
    ) is null then return false; end if;
  if not exists (
    select 1 from quantumcore.reservas
    where trabajo_id = p_trabajo_id and departamento_id = p_departamento_id
      and nodo_id = p_nodo_id and huella_token = p_huella_token and estado = 'activa'
  ) then return false; end if;
  return quantumcore.renovar_reserva(p_trabajo_id, p_huella_token, interval '5 minutes');
end;
$$;

create or replace function api_quantumcore.nodo_publicar_avance(
  p_actor_usuario_id uuid,
  p_departamento_id uuid,
  p_nodo_id uuid,
  p_trabajo_id uuid,
  p_huella_token text,
  p_avance jsonb
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  if quantumcore.agente_servicio_autorizado(
      p_actor_usuario_id, p_departamento_id, p_nodo_id
    ) is null then return false; end if;
  if not exists (
    select 1 from quantumcore.reservas
    where trabajo_id = p_trabajo_id and departamento_id = p_departamento_id
      and nodo_id = p_nodo_id and huella_token = p_huella_token and estado = 'activa'
  ) then return false; end if;
  return quantumcore.publicar_avance(p_trabajo_id, p_huella_token, p_avance);
end;
$$;

create or replace function api_quantumcore.nodo_completar_trabajo(
  p_actor_usuario_id uuid,
  p_departamento_id uuid,
  p_nodo_id uuid,
  p_trabajo_id uuid,
  p_huella_token text,
  p_resumen text,
  p_evidencias jsonb,
  p_resultado jsonb
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
begin
  if quantumcore.agente_servicio_autorizado(
      p_actor_usuario_id, p_departamento_id, p_nodo_id
    ) is null then return null; end if;
  if not exists (
    select 1 from quantumcore.reservas
    where trabajo_id = p_trabajo_id and departamento_id = p_departamento_id
      and nodo_id = p_nodo_id and huella_token = p_huella_token and estado = 'activa'
  ) then return null; end if;
  return quantumcore.completar_trabajo(
    p_trabajo_id, p_huella_token, p_resumen, p_evidencias, p_resultado
  );
end;
$$;

create or replace function api_quantumcore.nodo_rechazar_trabajo(
  p_actor_usuario_id uuid,
  p_departamento_id uuid,
  p_nodo_id uuid,
  p_trabajo_id uuid,
  p_huella_token text,
  p_motivo text
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  if not exists (
    select 1 from quantumcore.trabajos
    where id = p_trabajo_id and departamento_id = p_departamento_id
  ) then return false; end if;
  return quantumcore.rechazar_trabajo(
    p_trabajo_id, p_huella_token, p_motivo, p_actor_usuario_id, p_nodo_id
  );
end;
$$;

create or replace function api_quantumcore.nodo_ingresar_evento(
  p_actor_usuario_id uuid,
  p_departamento_id uuid,
  p_nodo_id uuid,
  p_sobre jsonb
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_resultado record;
begin
  if quantumcore.agente_servicio_autorizado(
      p_actor_usuario_id, p_departamento_id, p_nodo_id
    ) is null then
    raise exception using errcode = '42501', message = 'nodo o identidad no autorizados';
  end if;
  if p_sobre->>'version_evento' <> '1.0'
     or p_sobre#>>'{origen,tipo}' <> 'nodo'
     or (p_sobre#>>'{origen,id}')::uuid <> p_nodo_id
     or p_sobre#>>'{destino,tipo}' <> 'quantumcore'
     or (p_sobre#>>'{identidad,emisor_id}')::uuid <> p_nodo_id then
    raise exception using errcode = '22023', message = 'sobre de evento fuera de contrato';
  end if;

  select * into v_resultado
  from quantumcore.ingresar_evento(
    (p_sobre->>'id_evento')::uuid,
    p_departamento_id,
    p_sobre->>'tipo_evento',
    'nodo:' || p_nodo_id::text,
    (p_sobre->>'secuencia')::bigint,
    (p_sobre->>'ocurrido_en')::timestamptz,
    coalesce((p_sobre->>'correlacion_id')::uuid, (p_sobre->>'traza_id')::uuid),
    (p_sobre->>'causalidad_id')::uuid,
    (p_sobre->>'traza_id')::uuid,
    coalesce(p_sobre#>>'{datos,entidad_tipo}', 'evento'),
    coalesce(p_sobre#>>'{datos,entidad_id}', p_sobre->>'id_evento'),
    'nodo', p_nodo_id, p_sobre->>'cursor', p_sobre->>'clave_idempotencia',
    p_sobre->'datos', 'agente_no_verificado', 'interno'
  );
  return jsonb_build_object(
    'evento_id', v_resultado.evento_interno_id,
    'duplicado', v_resultado.duplicado,
    'recepciones', v_resultado.recepciones
  );
end;
$$;

revoke all on function quantumcore.agente_servicio_autorizado(uuid,uuid,uuid) from public, anon, authenticated;
revoke all on function quantumcore.rechazar_trabajo(uuid,text,text,uuid,uuid) from public, anon, authenticated;
revoke all on function api_quantumcore.nodo_reclamar_trabajo(uuid,uuid,uuid,uuid,text) from public, anon, authenticated;
revoke all on function api_quantumcore.nodo_renovar_reserva(uuid,uuid,uuid,uuid,text) from public, anon, authenticated;
revoke all on function api_quantumcore.nodo_publicar_avance(uuid,uuid,uuid,uuid,text,jsonb) from public, anon, authenticated;
revoke all on function api_quantumcore.nodo_completar_trabajo(uuid,uuid,uuid,uuid,text,text,jsonb,jsonb) from public, anon, authenticated;
revoke all on function api_quantumcore.nodo_rechazar_trabajo(uuid,uuid,uuid,uuid,text,text) from public, anon, authenticated;
revoke all on function api_quantumcore.nodo_ingresar_evento(uuid,uuid,uuid,jsonb) from public, anon, authenticated;

grant execute on function quantumcore.agente_servicio_autorizado(uuid,uuid,uuid) to service_role;
grant execute on function quantumcore.rechazar_trabajo(uuid,text,text,uuid,uuid) to service_role;
grant execute on function api_quantumcore.nodo_reclamar_trabajo(uuid,uuid,uuid,uuid,text) to service_role;
grant execute on function api_quantumcore.nodo_renovar_reserva(uuid,uuid,uuid,uuid,text) to service_role;
grant execute on function api_quantumcore.nodo_publicar_avance(uuid,uuid,uuid,uuid,text,jsonb) to service_role;
grant execute on function api_quantumcore.nodo_completar_trabajo(uuid,uuid,uuid,uuid,text,text,jsonb,jsonb) to service_role;
grant execute on function api_quantumcore.nodo_rechazar_trabajo(uuid,uuid,uuid,uuid,text,text) to service_role;
grant execute on function api_quantumcore.nodo_ingresar_evento(uuid,uuid,uuid,jsonb) to service_role;

comment on function api_quantumcore.nodo_reclamar_trabajo(uuid,uuid,uuid,uuid,text) is
  'RPC exclusiva del servidor: valida identidad de servicio, nodo, departamento y capacidad';

commit;
