begin;

-- ── Alta de departamentos desde el panel ─────────────────────────────────
-- Una sola función crea el departamento, su repositorio, su CEO de servicio
-- y su conexión. Es lo que necesita el panel para que Sergio conecte un
-- departamento sin escribir SQL.
-- ─────────────────────────────────────────────────────────────────────────

create or replace function quantumcore.registrar_departamento(
  p_codigo                    text,
  p_nombre                    text,
  p_descripcion               text,
  p_repositorio_url           text,
  p_repositorio_identificador text,
  p_prefijo_rama              text,
  p_instalacion_github_id     bigint,
  p_transporte                text default 'https'
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_departamento uuid;
  v_repositorio  uuid;
  v_agente       uuid;
  v_conexion     uuid;
begin
  if p_codigo !~ '^[a-z0-9]+(?:-[a-z0-9]+)*$' then
    raise exception using errcode = '22023', message = 'codigo_invalido';
  end if;

  insert into quantumcore.departamentos (codigo, nombre, descripcion, estado)
  values (p_codigo, p_nombre, coalesce(p_descripcion, ''), 'activo')
  on conflict (codigo) do update
    set nombre = excluded.nombre,
        descripcion = excluded.descripcion,
        estado = 'activo',
        actualizado_en = now()
  returning id into v_departamento;

  insert into quantumcore.repositorios (
    departamento_id, proveedor, identificador_externo, url,
    modo_acceso, estado, instalacion_github_id, prefijo_rama_autorizado
  ) values (
    v_departamento, 'github', p_repositorio_identificador, p_repositorio_url,
    'trabajo_controlado', 'conectado', p_instalacion_github_id, p_prefijo_rama
  )
  on conflict (proveedor, identificador_externo) do update
    set departamento_id = excluded.departamento_id,
        url = excluded.url,
        modo_acceso = excluded.modo_acceso,
        estado = 'conectado',
        instalacion_github_id = excluded.instalacion_github_id,
        prefijo_rama_autorizado = excluded.prefijo_rama_autorizado,
        actualizado_en = now()
  returning id into v_repositorio;

  -- CEO de servicio del departamento. Sin un CEO, nadie puede promover
  -- resúmenes ni recibir delegaciones.
  insert into quantumcore.agentes (
    departamento_id, codigo, nombre, tipo, rol, estado
  ) values (
    v_departamento, p_codigo || '-ceo', 'CEO de ' || p_nombre,
    'servicio', 'ceo_departamental', 'activo'
  )
  on conflict (codigo) do update
    set nombre = excluded.nombre, estado = 'activo', actualizado_en = now()
  returning id into v_agente;

  insert into quantumcore.ceos (departamento_id, agente_id, autoridad)
  values (v_departamento, v_agente, 'departamental')
  on conflict (departamento_id, agente_id) do nothing;

  insert into quantumcore.conexiones (
    departamento_id, codigo, origen_tipo, origen_id,
    destino_tipo, destino_id, transporte, estado
  ) values (
    v_departamento, p_codigo || '-repositorio', 'quantumcore', null,
    'repositorio', v_repositorio, p_transporte, 'saludable'
  )
  on conflict (codigo) do update
    set estado = 'saludable', actualizado_en = now()
  returning id into v_conexion;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_departamento, null, 'panel',
    'registrar_departamento', 'departamento', v_departamento::text, 'permitido',
    jsonb_build_object(
      'repositorio_id', v_repositorio,
      'identificador_externo', p_repositorio_identificador,
      'prefijo_rama', p_prefijo_rama
    )
  );

  return jsonb_build_object(
    'departamento_id', v_departamento,
    'repositorio_id', v_repositorio,
    'ceo_agente_id', v_agente,
    'conexion_id', v_conexion
  );
end;
$$;

create or replace function api_quantumcore.registrar_departamento(
  p_codigo                    text,
  p_nombre                    text,
  p_descripcion               text,
  p_repositorio_url           text,
  p_repositorio_identificador text,
  p_prefijo_rama              text,
  p_instalacion_github_id     bigint,
  p_transporte                text default 'https'
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.registrar_departamento(
    p_codigo, p_nombre, p_descripcion, p_repositorio_url,
    p_repositorio_identificador, p_prefijo_rama,
    p_instalacion_github_id, p_transporte
  );
$$;

-- Privilegios: la función acepta datos del panel y escribe en el plano de
-- control, así que sólo el servidor puede ejecutarla.
revoke all on function quantumcore.registrar_departamento(text,text,text,text,text,text,bigint,text)
  from public, anon, authenticated;
revoke all on function api_quantumcore.registrar_departamento(text,text,text,text,text,text,bigint,text)
  from public, anon, authenticated;
grant execute on function quantumcore.registrar_departamento(text,text,text,text,text,text,bigint,text)
  to service_role;
grant execute on function api_quantumcore.registrar_departamento(text,text,text,text,text,text,bigint,text)
  to service_role;

commit;
