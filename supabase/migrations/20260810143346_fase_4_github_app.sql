begin;

-- ── Fase 4: GitHub App y coordinación Git ─────────────────────────────────
-- Tablas: eventos_github, ramas, commits, verificaciones
-- Campos nuevos en repositorios: instalacion_github_id, prefijo_rama_autorizado
-- RPCs: github_webhook (pública), github_registrar_*, github_conciliar_ramas
-- Cron: quantumcore-conciliar-ramas (cada 15 minutos)
-- ──────────────────────────────────────────────────────────────────────────

-- 1. Campos GitHub App en repositorios
alter table quantumcore.repositorios
  add column instalacion_github_id bigint,
  add column prefijo_rama_autorizado text not null default 'codex/'
    constraint repositorios_prefijo_formato
      check (prefijo_rama_autorizado ~ '^[a-z][a-z0-9/_-]{0,49}/$');

-- 2. Tabla de webhooks GitHub (deduplicación por delivery_id)
create table quantumcore.eventos_github (
  id               uuid        primary key default gen_random_uuid(),
  repositorio_id   uuid        not null
    references quantumcore.repositorios(id) on delete restrict,
  departamento_id  uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  delivery_id      text        not null
    check (length(delivery_id) between 1 and 200),
  tipo_evento      text        not null
    check (length(tipo_evento) between 1 and 100),
  accion           text
    check (accion is null or length(accion) <= 100),
  carga            jsonb       not null default '{}'::jsonb
    check (jsonb_typeof(carga) = 'object'),
  procesado        boolean     not null default false,
  procesado_en     timestamptz,
  error            text,
  creado_en        timestamptz not null default now(),
  unique (repositorio_id, delivery_id)
);

-- 3. Tabla de ramas
create table quantumcore.ramas (
  id               uuid        primary key default gen_random_uuid(),
  repositorio_id   uuid        not null
    references quantumcore.repositorios(id) on delete restrict,
  departamento_id  uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  trabajo_id       uuid,
  sesion_id        uuid,
  nombre           text        not null
    check (length(nombre) between 1 and 300),
  sha_cabeza       text
    check (sha_cabeza is null or sha_cabeza ~ '^[0-9a-f]{40}$'),
  estado           text        not null default 'activa'
    check (estado in ('activa', 'integrada', 'abandonada', 'divergente')),
  es_rama_principal boolean    not null default false,
  creado_en        timestamptz not null default now(),
  actualizado_en   timestamptz not null default now(),
  integrada_en     timestamptz,
  unique (repositorio_id, nombre),
  unique (id, departamento_id),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict,
  check (integrada_en is null or estado = 'integrada')
);

-- 4. Tabla de commits
create table quantumcore.commits (
  id               uuid        primary key default gen_random_uuid(),
  repositorio_id   uuid        not null
    references quantumcore.repositorios(id) on delete restrict,
  departamento_id  uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  rama_id          uuid
    references quantumcore.ramas(id) on delete restrict,
  trabajo_id       uuid,
  sesion_id        uuid,
  sha              text        not null
    check (sha ~ '^[0-9a-f]{40}$'),
  mensaje          text        not null
    check (length(mensaje) between 1 and 10000),
  autor            text        not null
    check (length(autor) between 1 and 300),
  fecha_commit     timestamptz not null,
  creado_en        timestamptz not null default now(),
  unique (repositorio_id, sha),
  unique (id, departamento_id),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict
);

-- 5. Tabla de verificaciones (check runs / status checks)
create table quantumcore.verificaciones (
  id               uuid        primary key default gen_random_uuid(),
  commit_id        uuid        not null
    references quantumcore.commits(id) on delete restrict,
  repositorio_id   uuid        not null
    references quantumcore.repositorios(id) on delete restrict,
  departamento_id  uuid        not null
    references quantumcore.departamentos(id) on delete restrict,
  nombre           text        not null
    check (length(nombre) between 1 and 300),
  estado           text        not null default 'pendiente'
    check (estado in ('pendiente', 'en_progreso', 'exitoso', 'fallido', 'cancelado', 'omitido')),
  conclusion       text
    check (conclusion is null or
           conclusion in ('exitoso', 'fallido', 'cancelado', 'omitido', 'neutral', 'accion_requerida')),
  url_detalles     text
    check (url_detalles is null or length(url_detalles) <= 2000),
  creado_en        timestamptz not null default now(),
  actualizado_en   timestamptz not null default now(),
  completado_en    timestamptz,
  unique (commit_id, nombre),
  unique (id, departamento_id)
);

-- ── RLS ───────────────────────────────────────────────────────────────────

alter table quantumcore.eventos_github  enable row level security;
alter table quantumcore.ramas           enable row level security;
alter table quantumcore.commits         enable row level security;
alter table quantumcore.verificaciones  enable row level security;

create policy "eventos_github_departamento"
  on quantumcore.eventos_github
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "ramas_departamento"
  on quantumcore.ramas
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "commits_departamento"
  on quantumcore.commits
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

create policy "verificaciones_departamento"
  on quantumcore.verificaciones
  using (departamento_id in (
    select a.departamento_id from quantumcore.agentes a
    where a.usuario_id = auth.uid() and a.estado = 'activo'
  ));

-- ── Funciones internas ────────────────────────────────────────────────────

create or replace function quantumcore.github_registrar_webhook(
  p_repositorio_id uuid,
  p_departamento_id uuid,
  p_delivery_id     text,
  p_tipo_evento     text,
  p_accion          text,
  p_carga           jsonb
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_id uuid;
begin
  if not exists (
    select 1 from quantumcore.repositorios
    where id = p_repositorio_id and departamento_id = p_departamento_id
  ) then
    raise exception using errcode = '42501', message = 'repositorio_no_autorizado';
  end if;

  insert into quantumcore.eventos_github
    (repositorio_id, departamento_id, delivery_id, tipo_evento, accion, carga)
  values
    (p_repositorio_id, p_departamento_id, p_delivery_id, p_tipo_evento, p_accion, p_carga)
  on conflict (repositorio_id, delivery_id) do nothing
  returning id into v_id;

  return v_id;
end;
$$;

create or replace function quantumcore.github_registrar_rama(
  p_repositorio_id  uuid,
  p_departamento_id uuid,
  p_nombre          text,
  p_sha_cabeza      text,
  p_trabajo_id      uuid    default null,
  p_es_principal    boolean default false
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_repo   quantumcore.repositorios;
  v_id     uuid;
begin
  select * into v_repo
  from quantumcore.repositorios
  where id = p_repositorio_id and departamento_id = p_departamento_id;

  if v_repo.id is null then
    raise exception using errcode = '42501', message = 'repositorio_no_autorizado';
  end if;

  -- La rama principal solo puede registrarse con la bandera correspondiente
  if p_nombre = v_repo.rama_principal and not p_es_principal then
    raise exception using errcode = '23514',
      message = 'escritura_en_rama_principal_prohibida';
  end if;

  -- Ramas de trabajo deben respetar el prefijo autorizado
  if not p_es_principal then
    if not (p_nombre like v_repo.prefijo_rama_autorizado || '%') then
      raise exception using errcode = '23514',
        message = 'prefijo_de_rama_no_autorizado';
    end if;
  end if;

  insert into quantumcore.ramas
    (repositorio_id, departamento_id, nombre, sha_cabeza, trabajo_id, es_rama_principal)
  values
    (p_repositorio_id, p_departamento_id, p_nombre, p_sha_cabeza, p_trabajo_id, p_es_principal)
  on conflict (repositorio_id, nombre) do update
    set sha_cabeza     = excluded.sha_cabeza,
        trabajo_id     = coalesce(excluded.trabajo_id, quantumcore.ramas.trabajo_id),
        actualizado_en = now()
  returning id into v_id;

  return v_id;
end;
$$;

create or replace function quantumcore.github_registrar_commit(
  p_repositorio_id  uuid,
  p_departamento_id uuid,
  p_sha             text,
  p_mensaje         text,
  p_autor           text,
  p_fecha_commit    timestamptz,
  p_rama_id         uuid        default null,
  p_trabajo_id      uuid        default null
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_id uuid;
begin
  if not exists (
    select 1 from quantumcore.repositorios
    where id = p_repositorio_id and departamento_id = p_departamento_id
  ) then
    raise exception using errcode = '42501', message = 'repositorio_no_autorizado';
  end if;

  insert into quantumcore.commits
    (repositorio_id, departamento_id, rama_id, trabajo_id, sha, mensaje, autor, fecha_commit)
  values
    (p_repositorio_id, p_departamento_id, p_rama_id, p_trabajo_id,
     p_sha, p_mensaje, p_autor, p_fecha_commit)
  on conflict (repositorio_id, sha) do update
    set rama_id    = coalesce(excluded.rama_id,    quantumcore.commits.rama_id),
        trabajo_id = coalesce(excluded.trabajo_id, quantumcore.commits.trabajo_id)
  returning id into v_id;

  return v_id;
end;
$$;

create or replace function quantumcore.github_actualizar_verificacion(
  p_commit_id       uuid,
  p_repositorio_id  uuid,
  p_departamento_id uuid,
  p_nombre          text,
  p_estado          text,
  p_conclusion      text default null
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_id uuid;
begin
  if not exists (
    select 1 from quantumcore.commits
    where id = p_commit_id
      and repositorio_id = p_repositorio_id
      and departamento_id = p_departamento_id
  ) then
    raise exception using errcode = '42501', message = 'commit_no_autorizado';
  end if;

  insert into quantumcore.verificaciones
    (commit_id, repositorio_id, departamento_id, nombre, estado, conclusion, completado_en)
  values
    (p_commit_id, p_repositorio_id, p_departamento_id,
     p_nombre, p_estado, p_conclusion,
     case when p_conclusion is not null then now() else null end)
  on conflict (commit_id, nombre) do update
    set estado        = excluded.estado,
        conclusion    = excluded.conclusion,
        completado_en = excluded.completado_en,
        actualizado_en = now()
  returning id into v_id;

  return v_id;
end;
$$;

-- Reconciliación de ramas (cron cada 15 min): marca divergentes para que el
-- servidor de aplicación las compare contra la API de GitHub en el siguiente ciclo.
create or replace function quantumcore.github_conciliar_ramas()
returns void
language plpgsql
security invoker
set search_path = ''
as $$
begin
  update quantumcore.ramas
  set estado = 'divergente'
  where estado = 'activa'
    and es_rama_principal = false
    and trabajo_id is not null
    and actualizado_en < now() - interval '15 minutes';
end;
$$;

-- ── RPC pública ───────────────────────────────────────────────────────────

create or replace function api_quantumcore.github_webhook(
  p_actor_usuario_id uuid,
  p_repositorio_id   uuid,
  p_delivery_id      text,
  p_tipo_evento      text,
  p_accion           text,
  p_carga            jsonb
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_departamento_id uuid;
  v_evento_id       uuid;
begin
  -- Solo agentes de servicio activos con acceso al repositorio
  select r.departamento_id into v_departamento_id
  from quantumcore.repositorios r
  join quantumcore.agentes a
    on a.departamento_id = r.departamento_id
   and a.usuario_id = p_actor_usuario_id
   and a.tipo = 'servicio'
   and a.estado = 'activo'
  where r.id = p_repositorio_id
  limit 1;

  if v_departamento_id is null then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  v_evento_id := quantumcore.github_registrar_webhook(
    p_repositorio_id, v_departamento_id,
    p_delivery_id, p_tipo_evento, p_accion, p_carga
  );

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_departamento_id, p_actor_usuario_id, 'github_app',
    'recibir_webhook', 'repositorio', p_repositorio_id::text,
    case when v_evento_id is not null then 'registrado' else 'duplicado' end,
    jsonb_build_object(
      'delivery_id', p_delivery_id,
      'tipo_evento', p_tipo_evento,
      'accion', p_accion,
      'evento_id', v_evento_id
    )
  );

  return jsonb_build_object(
    'evento_id', v_evento_id,
    'duplicado', v_evento_id is null
  );
end;
$$;

-- ── Vista para CEO ─────────────────────────────────────────────────────────

create or replace view api_quantumcore.ramas_con_estado
  with (security_invoker = true)
as
select
  r.id,
  r.repositorio_id,
  r.departamento_id,
  r.trabajo_id,
  r.nombre,
  r.sha_cabeza,
  r.estado,
  r.es_rama_principal,
  r.creado_en,
  r.actualizado_en,
  r.integrada_en,
  c.sha              as ultimo_sha,
  c.mensaje          as ultimo_mensaje,
  c.autor            as ultimo_autor,
  c.fecha_commit     as ultimo_commit_fecha,
  (
    select jsonb_agg(jsonb_build_object(
      'nombre', v.nombre,
      'estado', v.estado,
      'conclusion', v.conclusion
    ))
    from quantumcore.verificaciones v
    where v.commit_id = c.id
  ) as verificaciones
from quantumcore.ramas r
left join quantumcore.commits c
  on c.repositorio_id = r.repositorio_id
 and c.sha = r.sha_cabeza;

-- ── Cron de reconciliación ─────────────────────────────────────────────────

select cron.schedule(
  'quantumcore-conciliar-ramas',
  '*/15 * * * *',
  $$select quantumcore.github_conciliar_ramas();$$
);

commit;

-- ── Retroceso ──────────────────────────────────────────────────────────────
-- Para deshacer esta migración ejecutar el bloque siguiente en psql:
--
-- begin;
-- select cron.unschedule('quantumcore-conciliar-ramas');
-- drop view if exists api_quantumcore.ramas_con_estado;
-- drop function if exists api_quantumcore.github_webhook(uuid,uuid,text,text,text,jsonb);
-- drop function if exists quantumcore.github_conciliar_ramas();
-- drop function if exists quantumcore.github_actualizar_verificacion(uuid,uuid,uuid,text,text,text);
-- drop function if exists quantumcore.github_registrar_commit(uuid,uuid,text,text,text,timestamptz,uuid,uuid);
-- drop function if exists quantumcore.github_registrar_rama(uuid,uuid,text,text,uuid,boolean);
-- drop function if exists quantumcore.github_registrar_webhook(uuid,uuid,text,text,text,jsonb);
-- drop table if exists quantumcore.verificaciones;
-- drop table if exists quantumcore.commits;
-- drop table if exists quantumcore.ramas;
-- drop table if exists quantumcore.eventos_github;
-- alter table quantumcore.repositorios
--   drop column if exists prefijo_rama_autorizado,
--   drop column if exists instalacion_github_id;
-- commit;
