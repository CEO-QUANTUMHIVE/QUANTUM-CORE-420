-- Reclamo atómico por carril para pools de workers concurrentes.
--
-- El ejecutor ya elegía adaptador por `tipo_trabajo`, pero el reclamo durable
-- reservaba primero cualquier fila del departamento. Dos procesos dedicados
-- podían tomar trabajos de otro carril y rechazarlos después. Esta sobrecarga
-- filtra antes del `FOR UPDATE SKIP LOCKED`, que es el único punto donde la
-- elección puede hacerse sin carrera.

begin;

create or replace function quantumcore.reclamar_trabajo(
  p_departamento_id uuid,
  p_repositorio_id uuid,
  p_agente_id uuid,
  p_nodo_id uuid,
  p_huella_token text,
  p_duracion interval,
  p_tipos_trabajo text[]
)
returns quantumcore.trabajos
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_trabajo quantumcore.trabajos;
  v_actor text;
begin
  if p_huella_token !~ '^[a-f0-9]{64}$'
     or p_duracion <= interval '0 seconds'
     or p_duracion > interval '15 minutes' then
    raise exception using errcode = '22023', message = 'reserva invalida';
  end if;

  if p_tipos_trabajo is not null and (
    cardinality(p_tipos_trabajo) = 0 or exists (
      select 1 from unnest(p_tipos_trabajo) tipo
      where tipo !~ '^[a-z0-9][a-z0-9_-]{0,62}$'
    )
  ) then
    raise exception using errcode = '22023', message = 'tipos de trabajo invalidos';
  end if;

  if p_agente_id is not null and not exists (
    select 1 from quantumcore.agentes
    where id = p_agente_id and departamento_id = p_departamento_id and estado = 'activo'
  ) then
    insert into quantumcore.auditoria
      (departamento_id, actor_codigo, accion, recurso_tipo, resultado, detalle)
    values (
      p_departamento_id, coalesce(p_agente_id::text, 'sin-agente'),
      'reclamar_trabajo', 'trabajo', 'rechazado',
      jsonb_build_object('motivo', 'agente_fuera_de_alcance_o_revocado')
    );
    return null;
  end if;

  if p_nodo_id is not null and not exists (
    select 1 from quantumcore.nodos n
    where n.id = p_nodo_id and n.departamento_id = p_departamento_id
      and n.estado = 'saludable'
      and exists (
        select 1 from quantumcore.capacidades c
        where c.nodo_id = n.id and c.departamento_id = p_departamento_id
          and c.estado = 'activo' and c.vigente_desde <= now()
          and (c.vigente_hasta is null or c.vigente_hasta > now())
      )
  ) then
    insert into quantumcore.auditoria
      (departamento_id, actor_codigo, accion, recurso_tipo, recurso_id, resultado, detalle)
    values (
      p_departamento_id, coalesce(p_nodo_id::text, 'sin-nodo'),
      'reclamar_trabajo', 'nodo', p_nodo_id::text, 'rechazado',
      jsonb_build_object('motivo', 'nodo_fuera_de_alcance_revocado_o_sin_capacidad')
    );
    return null;
  end if;

  select t.* into v_trabajo
  from quantumcore.trabajos t
  where t.departamento_id = p_departamento_id
    and (p_repositorio_id is null or t.repositorio_id = p_repositorio_id)
    and (
      p_tipos_trabajo is null
      or coalesce(nullif(t.instruccion_control->>'tipo_trabajo', ''), 'liviano')
         = any(p_tipos_trabajo)
    )
    and t.estado = 'pendiente'
    and t.proximo_intento_en <= now()
    and (t.fecha_limite is null or t.fecha_limite > now())
    and t.intento_actual < t.intentos_maximos
    and not exists (
      select 1
      from quantumcore.dependencias_trabajo d
      join quantumcore.trabajos bloqueante on bloqueante.id = d.depende_de_trabajo_id
      where d.trabajo_id = t.id and d.tipo = 'bloqueante'
        and bloqueante.estado <> 'completado'
    )
  order by t.prioridad desc, t.creado_en, t.id
  limit 1
  for update of t skip locked;

  if v_trabajo.id is null then return null; end if;

  update quantumcore.trabajos
  set estado = 'reservado', agente_asignado_id = p_agente_id,
      nodo_asignado_id = p_nodo_id, intento_actual = intento_actual + 1,
      iniciado_en = coalesce(iniciado_en, now())
  where id = v_trabajo.id
  returning * into v_trabajo;

  insert into quantumcore.reservas
    (trabajo_id, departamento_id, agente_id, nodo_id, huella_token, vence_en)
  values (
    v_trabajo.id, p_departamento_id, p_agente_id, p_nodo_id,
    p_huella_token, now() + p_duracion
  );

  v_actor := coalesce('nodo:' || p_nodo_id::text, 'agente:' || p_agente_id::text);
  perform quantumcore.registrar_evento_interno(
    p_departamento_id, 'trabajo.reservado', v_actor, 'trabajo', v_trabajo.id::text,
    'departamento', p_departamento_id,
    'trabajo-reservado:' || v_trabajo.id::text || ':' || v_trabajo.intento_actual::text,
    jsonb_build_object(
      'trabajo_id', v_trabajo.id,
      'intento', v_trabajo.intento_actual,
      'tipo_trabajo', coalesce(
        nullif(v_trabajo.instruccion_control->>'tipo_trabajo', ''), 'liviano'
      )
    ),
    v_trabajo.correlacion_id
  );
  return v_trabajo;
end;
$$;

-- Conserva el contrato histórico. Los consumidores sin carril explícito
-- siguen viendo todo el departamento y delegan en la sobrecarga nueva.
create or replace function quantumcore.reclamar_trabajo(
  p_departamento_id uuid,
  p_repositorio_id uuid,
  p_agente_id uuid,
  p_nodo_id uuid,
  p_huella_token text,
  p_duracion interval default interval '5 minutes'
)
returns quantumcore.trabajos
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.reclamar_trabajo(
    p_departamento_id, p_repositorio_id, p_agente_id, p_nodo_id,
    p_huella_token, p_duracion, null::text[]
  );
$$;

revoke all on function quantumcore.reclamar_trabajo(
  uuid,uuid,uuid,uuid,text,interval,text[]
) from public, anon, authenticated;
grant execute on function quantumcore.reclamar_trabajo(
  uuid,uuid,uuid,uuid,text,interval,text[]
) to service_role;

revoke all on function quantumcore.reclamar_trabajo(
  uuid,uuid,uuid,uuid,text,interval
) from public, anon, authenticated;
grant execute on function quantumcore.reclamar_trabajo(
  uuid,uuid,uuid,uuid,text,interval
) to service_role;

commit;
