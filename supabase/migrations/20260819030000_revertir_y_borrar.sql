-- Revertir una versión y borrar de forma selectiva.
--
-- El versionado conserva la historia, así que «revertir» no muta la fila
-- vieja: escribe una versión nueva con el contenido de la que se quiere
-- restaurar. La vieja queda como estaba y la restaurada pasa a ser vigente.
--
-- El borrado es el selector manual de Sergio: sólo el usuario autoridad
-- (configuracion_instancia.usuario_autoridad_id) puede borrar. No hay borrado
-- automático ni por antigüedad.

begin;

create or replace function quantumcore.revertir_memoria(
  p_memoria_id      uuid,
  p_actor_agente_id uuid
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_origen quantumcore.memorias_globales%rowtype;
  v_vigente quantumcore.memorias_globales%rowtype;
  v_nueva uuid;
begin
  select * into v_origen
  from quantumcore.memorias_globales
  where id = p_memoria_id;

  if not found then
    raise exception using errcode = '42704', message = 'memoria_inexistente';
  end if;

  if not exists (
    select 1 from quantumcore.agentes a
    where a.id = p_actor_agente_id
      and a.estado = 'activo'
      and a.rol = 'administrador_global'
  ) then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  -- La vigente es la última del linaje (la que nadie corrige).
  select * into v_vigente
  from quantumcore.memorias_globales
  where linaje_id = v_origen.linaje_id
    and not exists (
      select 1 from quantumcore.memorias_globales c
      where c.corrige_a_id = quantumcore.memorias_globales.id
    )
  limit 1;

  if v_vigente.id = v_origen.id then
    raise exception using errcode = '23514', message = 'ya_es_la_vigente';
  end if;

  insert into quantumcore.memorias_globales (
    linaje_id, version, corrige_a_id, resumen_origen_id,
    departamento_origen_id, repositorio_id, autor_agente_id,
    validador_agente_id, titulo, contenido, origen_tipo, origen_id,
    evidencia, clasificacion_confianza, clasificacion_sensibilidad,
    ambito_lectura, estado
  ) values (
    v_origen.linaje_id, v_vigente.version + 1, v_vigente.id,
    v_origen.resumen_origen_id, v_origen.departamento_origen_id,
    v_origen.repositorio_id, v_origen.autor_agente_id,
    p_actor_agente_id, v_origen.titulo, v_origen.contenido,
    v_origen.origen_tipo, v_origen.origen_id, v_origen.evidencia,
    'validada_global', 'interna', 'ecosistema', 'aprobada'
  )
  returning id into v_nueva;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
    recurso_id, resultado, detalle
  ) values (
    v_origen.departamento_origen_id, null, p_actor_agente_id::text,
    'revertir_memoria', 'memoria_global', v_nueva::text, 'permitido',
    jsonb_build_object('restaurada_de', p_memoria_id)
  );

  return v_nueva;
end;
$$;

create or replace function quantumcore.borrar_memoria_global(
  p_memoria_id       uuid,
  p_actor_usuario_id uuid
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_departamento uuid;
  v_autoridad    uuid;
begin
  select usuario_autoridad_id into v_autoridad
  from quantumcore.configuracion_instancia where clave = 'principal';

  if v_autoridad is null or p_actor_usuario_id <> v_autoridad then
    raise exception using errcode = '42501', message = 'solo_autoridad';
  end if;

  select departamento_origen_id into v_departamento
  from quantumcore.memorias_globales where id = p_memoria_id;

  if v_departamento is null then
    return false;
  end if;

  if exists (
    select 1 from quantumcore.memorias_globales
    where corrige_a_id = p_memoria_id
  ) then
    raise exception using errcode = '23503', message = 'tiene_correctores';
  end if;

  delete from quantumcore.memorias_globales where id = p_memoria_id;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
    recurso_id, resultado, detalle
  ) values (
    v_departamento, p_actor_usuario_id, p_actor_usuario_id::text,
    'borrar_memoria_global', 'memoria_global', p_memoria_id::text, 'permitido',
    '{}'::jsonb
  );

  return true;
end;
$$;

create or replace function quantumcore.borrar_resumen_departamento(
  p_resumen_id       uuid,
  p_actor_usuario_id uuid
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_departamento uuid;
  v_autoridad    uuid;
begin
  select usuario_autoridad_id into v_autoridad
  from quantumcore.configuracion_instancia where clave = 'principal';

  if v_autoridad is null or p_actor_usuario_id <> v_autoridad then
    raise exception using errcode = '42501', message = 'solo_autoridad';
  end if;

  select departamento_id into v_departamento
  from quantumcore.resumenes_departamento where id = p_resumen_id;

  if v_departamento is null then
    return false;
  end if;

  if exists (
    select 1 from quantumcore.resumenes_departamento
    where corrige_a_id = p_resumen_id
  ) or exists (
    select 1 from quantumcore.memorias_globales
    where resumen_origen_id = p_resumen_id
  ) then
    raise exception using errcode = '23503', message = 'tiene_dependencias';
  end if;

  delete from quantumcore.resumenes_departamento where id = p_resumen_id;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
    recurso_id, resultado, detalle
  ) values (
    v_departamento, p_actor_usuario_id, p_actor_usuario_id::text,
    'borrar_resumen_departamento', 'resumen_departamento', p_resumen_id::text,
    'permitido', '{}'::jsonb
  );

  return true;
end;
$$;

create or replace function api_quantumcore.revertir_memoria(
  p_memoria_id uuid, p_actor_agente_id uuid
)
returns uuid language sql security invoker set search_path = ''
as $$
  select quantumcore.revertir_memoria(p_memoria_id, p_actor_agente_id);
$$;

create or replace function api_quantumcore.borrar_memoria_global(
  p_memoria_id uuid, p_actor_usuario_id uuid
)
returns boolean language sql security invoker set search_path = ''
as $$
  select quantumcore.borrar_memoria_global(p_memoria_id, p_actor_usuario_id);
$$;

create or replace function api_quantumcore.borrar_resumen_departamento(
  p_resumen_id uuid, p_actor_usuario_id uuid
)
returns boolean language sql security invoker set search_path = ''
as $$
  select quantumcore.borrar_resumen_departamento(p_resumen_id, p_actor_usuario_id);
$$;

create or replace function public.revertir_memoria(
  p_memoria_id uuid, p_actor_agente_id uuid
)
returns uuid language sql security invoker set search_path = ''
as $$
  select api_quantumcore.revertir_memoria(p_memoria_id, p_actor_agente_id);
$$;

create or replace function public.borrar_memoria_global(
  p_memoria_id uuid, p_actor_usuario_id uuid
)
returns boolean language sql security invoker set search_path = ''
as $$
  select api_quantumcore.borrar_memoria_global(p_memoria_id, p_actor_usuario_id);
$$;

create or replace function public.borrar_resumen_departamento(
  p_resumen_id uuid, p_actor_usuario_id uuid
)
returns boolean language sql security invoker set search_path = ''
as $$
  select api_quantumcore.borrar_resumen_departamento(p_resumen_id, p_actor_usuario_id);
$$;

revoke all on function quantumcore.revertir_memoria(uuid,uuid) from public, anon, authenticated;
revoke all on function quantumcore.borrar_memoria_global(uuid,uuid) from public, anon, authenticated;
revoke all on function quantumcore.borrar_resumen_departamento(uuid,uuid) from public, anon, authenticated;
revoke all on function api_quantumcore.revertir_memoria(uuid,uuid) from public, anon, authenticated;
revoke all on function api_quantumcore.borrar_memoria_global(uuid,uuid) from public, anon, authenticated;
revoke all on function api_quantumcore.borrar_resumen_departamento(uuid,uuid) from public, anon, authenticated;
revoke all on function public.revertir_memoria(uuid,uuid) from public, anon, authenticated;
revoke all on function public.borrar_memoria_global(uuid,uuid) from public, anon, authenticated;
revoke all on function public.borrar_resumen_departamento(uuid,uuid) from public, anon, authenticated;

grant execute on function quantumcore.revertir_memoria(uuid,uuid) to service_role;
grant execute on function quantumcore.borrar_memoria_global(uuid,uuid) to service_role;
grant execute on function quantumcore.borrar_resumen_departamento(uuid,uuid) to service_role;
grant execute on function api_quantumcore.revertir_memoria(uuid,uuid) to service_role;
grant execute on function api_quantumcore.borrar_memoria_global(uuid,uuid) to service_role;
grant execute on function api_quantumcore.borrar_resumen_departamento(uuid,uuid) to service_role;
grant execute on function public.revertir_memoria(uuid,uuid) to service_role;
grant execute on function public.borrar_memoria_global(uuid,uuid) to service_role;
grant execute on function public.borrar_resumen_departamento(uuid,uuid) to service_role;

commit;
