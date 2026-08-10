begin;

-- ── Fase 5a: Piloto Fábrica Web ───────────────────────────────────────────
-- Tablas: dependencias_departamento, servicios, contratos,
--         versiones_contrato, referencias_grafo
-- Funciones: crear_objetivo, delegar_a_ceo
-- ─────────────────────────────────────────────────────────────────────────

create table quantumcore.dependencias_departamento (
  id                    uuid        primary key default gen_random_uuid(),
  departamento_origen   uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  departamento_destino  uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  trabajo_id_origen     uuid,
  trabajo_id_destino    uuid,
  tipo                  text        not null default 'bloqueante'
    check (tipo in ('bloqueante', 'informativa')),
  estado                text        not null default 'activa'
    check (estado in ('activa', 'resuelta', 'cancelada')),
  creado_en             timestamptz not null default now(),
  resuelto_en           timestamptz,
  check (departamento_origen <> departamento_destino)
);

create table quantumcore.contratos (
  id                    uuid        primary key default gen_random_uuid(),
  departamento_id       uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  nombre                text        not null
    check (length(nombre) between 1 and 200),
  version_actual        text        not null default '1.0.0'
    check (version_actual ~ '^\d+\.\d+\.\d+$'),
  estado                text        not null default 'activo'
    check (estado in ('borrador', 'activo', 'en_retiro', 'retirado')),
  creado_en             timestamptz not null default now(),
  actualizado_en        timestamptz not null default now(),
  unique (departamento_id, nombre)
);

create table quantumcore.versiones_contrato (
  id                    uuid        primary key default gen_random_uuid(),
  contrato_id           uuid        not null
    references quantumcore.contratos(id) on delete restrict,
  version               text        not null
    check (version ~ '^\d+\.\d+\.\d+$'),
  esquema               jsonb       not null default '{}'::jsonb
    check (jsonb_typeof(esquema) = 'object'),
  estado                text        not null default 'activa'
    check (estado in ('activa', 'en_retiro', 'retirada')),
  publicado_en          timestamptz not null default now(),
  retiro_en             timestamptz,
  unique (contrato_id, version)
);

create table quantumcore.servicios (
  id                    uuid        primary key default gen_random_uuid(),
  departamento_id       uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  contrato_id           uuid
    references quantumcore.contratos(id) on delete restrict,
  nombre                text        not null
    check (length(nombre) between 1 and 200),
  descripcion           text        not null default ''
    check (length(descripcion) <= 5000),
  estado                text        not null default 'activo'
    check (estado in ('activo', 'degradado', 'inactivo')),
  creado_en             timestamptz not null default now(),
  actualizado_en        timestamptz not null default now(),
  unique (departamento_id, nombre)
);

create table quantumcore.referencias_grafo (
  id                    uuid        primary key default gen_random_uuid(),
  departamento_id       uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  repositorio_id        uuid        not null
    references quantumcore.repositorios(id) on delete restrict,
  ruta_grafo            text        not null
    check (length(ruta_grafo) between 1 and 500),
  version_commit        text
    check (version_commit is null or version_commit ~ '^[0-9a-f]{40}$'),
  ultima_sincronizacion timestamptz,
  creado_en             timestamptz not null default now(),
  unique (departamento_id, repositorio_id)
);

-- RLS

alter table quantumcore.dependencias_departamento enable row level security;
alter table quantumcore.contratos                 enable row level security;
alter table quantumcore.versiones_contrato        enable row level security;
alter table quantumcore.servicios                 enable row level security;
alter table quantumcore.referencias_grafo         enable row level security;

create policy "dependencias_departamento_rls"
  on quantumcore.dependencias_departamento
  using (departamento_origen in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "contratos_rls"
  on quantumcore.contratos
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "versiones_contrato_rls"
  on quantumcore.versiones_contrato
  using (contrato_id in (
    select c.id from quantumcore.contratos c
    join quantumcore.agentes a on a.departamento_id = c.departamento_id
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "servicios_rls"
  on quantumcore.servicios
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "referencias_grafo_rls"
  on quantumcore.referencias_grafo
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

-- Función: crear objetivo global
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
  select a.id into v_agente_id
  from quantumcore.agentes a
  where a.usuario_id = p_actor_usuario_id
    and a.departamento_id = p_departamento_id
    and a.estado = 'activo'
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
    p_departamento_id, p_actor_usuario_id, 'dominus',
    'crear_objetivo', 'objetivo', v_id::text, 'permitido',
    jsonb_build_object(
      'estado_insercion', case when v_id is not null then 'creado' else 'duplicado' end
    )
  );

  return v_id;
end;
$$;

-- Función: delegar objetivo a CEO de departamento
create or replace function quantumcore.delegar_a_ceo(
  p_actor_usuario_id    uuid,
  p_objetivo_id         uuid,
  p_departamento_destino uuid,
  p_instruccion         jsonb
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_objetivo  quantumcore.objetivos;
  v_trabajo   uuid;
  v_clave     text;
begin
  select * into v_objetivo
  from quantumcore.objetivos
  where id = p_objetivo_id
    and estado = 'aprobado';

  if v_objetivo.id is null then
    raise exception using errcode = '42501', message = 'objetivo_no_encontrado_o_no_aprobado';
  end if;

  -- verificar que el actor tiene rol global
  if not exists (
    select 1 from quantumcore.agentes a
    where a.usuario_id = p_actor_usuario_id
      and a.rol in ('administrador_global', 'ceo_departamental')
      and a.estado = 'activo'
  ) then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  v_clave := 'delegacion:' || p_objetivo_id::text || ':' || p_departamento_destino::text;

  -- crear trabajo en el departamento destino
  select id into v_trabajo
  from quantumcore.crear_trabajo(
    p_objetivo_id,
    p_departamento_destino,
    null,
    'Delegación: ' || v_objetivo.titulo,
    p_instruccion,
    '[]'::jsonb,
    'dominus.delegacion@v1',
    '{}'::jsonb,
    v_clave,
    80
  );

  update quantumcore.objetivos
  set estado = 'en_progreso', actualizado_en = now()
  where id = p_objetivo_id;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_objetivo.departamento_id, p_actor_usuario_id, 'dominus',
    'delegar_objetivo', 'objetivo', p_objetivo_id::text, 'permitido',
    jsonb_build_object('departamento_destino', p_departamento_destino, 'trabajo_id', v_trabajo)
  );

  return v_trabajo;
end;
$$;

-- RPC pública
create or replace function api_quantumcore.crear_objetivo(
  p_actor_usuario_id    uuid,
  p_departamento_id     uuid,
  p_titulo              text,
  p_descripcion         text,
  p_resultado_esperado  text,
  p_clave_idempotencia  text
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.crear_objetivo(
    p_actor_usuario_id, p_departamento_id,
    p_titulo, p_descripcion, p_resultado_esperado, p_clave_idempotencia
  );
$$;

create or replace function api_quantumcore.delegar_a_ceo(
  p_actor_usuario_id    uuid,
  p_objetivo_id         uuid,
  p_departamento_destino uuid,
  p_instruccion         jsonb
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.delegar_a_ceo(
    p_actor_usuario_id, p_objetivo_id,
    p_departamento_destino, p_instruccion
  );
$$;

-- Privilegios

revoke all on function quantumcore.crear_objetivo(uuid,uuid,text,text,text,text) from public, anon, authenticated;
revoke all on function quantumcore.delegar_a_ceo(uuid,uuid,uuid,jsonb) from public, anon, authenticated;
revoke all on function api_quantumcore.crear_objetivo(uuid,uuid,text,text,text,text) from public, anon, authenticated;
revoke all on function api_quantumcore.delegar_a_ceo(uuid,uuid,uuid,jsonb) from public, anon, authenticated;

grant execute on function quantumcore.crear_objetivo(uuid,uuid,text,text,text,text) to service_role;
grant execute on function quantumcore.delegar_a_ceo(uuid,uuid,uuid,jsonb) to service_role;
grant execute on function api_quantumcore.crear_objetivo(uuid,uuid,text,text,text,text) to service_role;
grant execute on function api_quantumcore.delegar_a_ceo(uuid,uuid,uuid,jsonb) to service_role;

grant select on quantumcore.dependencias_departamento, quantumcore.contratos,
  quantumcore.versiones_contrato, quantumcore.servicios, quantumcore.referencias_grafo
  to authenticated;
grant all on quantumcore.dependencias_departamento, quantumcore.contratos,
  quantumcore.versiones_contrato, quantumcore.servicios, quantumcore.referencias_grafo
  to service_role;

commit;
