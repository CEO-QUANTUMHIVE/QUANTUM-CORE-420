begin;

create extension if not exists pgcrypto with schema extensions;

create schema if not exists quantumcore;
create schema if not exists api_quantumcore;

revoke all on schema quantumcore from public, anon;
revoke all on schema api_quantumcore from public, anon;
grant usage on schema quantumcore to authenticated, service_role;
grant usage on schema api_quantumcore to authenticated, service_role;

create table quantumcore.configuracion_instancia (
  id uuid primary key default gen_random_uuid(),
  clave text not null default 'principal' unique check (clave = 'principal'),
  nombre text not null,
  zona_horaria text not null default 'America/Argentina/Buenos_Aires',
  usuario_autoridad_id uuid references auth.users(id) on delete restrict,
  version_plan text not null default '2',
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table quantumcore.departamentos (
  id uuid primary key default gen_random_uuid(),
  codigo text not null unique check (codigo ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  nombre text not null,
  descripcion text not null default '',
  estado text not null default 'preparacion'
    check (estado in ('preparacion', 'activo', 'degradado', 'pausado', 'retirado')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table quantumcore.repositorios (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  proveedor text not null default 'github' check (proveedor in ('github', 'gitlab', 'local')),
  identificador_externo text not null,
  url text not null,
  rama_principal text not null default 'main',
  modo_acceso text not null default 'lectura'
    check (modo_acceso in ('lectura', 'trabajo_controlado')),
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'conectado', 'degradado', 'revocado')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  unique (proveedor, identificador_externo)
);

create table quantumcore.agentes (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  usuario_id uuid references auth.users(id) on delete restrict,
  codigo text not null unique check (codigo ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  nombre text not null,
  tipo text not null check (tipo in ('humano', 'agente_ia', 'servicio')),
  rol text not null
    check (rol in ('administrador_global', 'ceo_departamental', 'agente', 'observador')),
  estado text not null default 'activo'
    check (estado in ('activo', 'pausado', 'revocado')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  unique (id, departamento_id),
  check (
    (rol = 'administrador_global' and departamento_id is null)
    or (rol <> 'administrador_global' and departamento_id is not null)
  )
);

create table quantumcore.ceos (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  agente_id uuid not null,
  autoridad text not null default 'departamental'
    check (autoridad in ('departamental', 'general')),
  vigente_desde timestamptz not null default now(),
  vigente_hasta timestamptz,
  creado_en timestamptz not null default now(),
  unique (departamento_id, agente_id),
  foreign key (agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  check (vigente_hasta is null or vigente_hasta > vigente_desde)
);

create table quantumcore.nodos (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  codigo text not null unique check (codigo ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  nombre text not null,
  tipo text not null default 'vm' check (tipo in ('vm', 'local', 'cloud_run')),
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'saludable', 'degradado', 'revocado')),
  ultima_actividad_en timestamptz,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  unique (id, departamento_id)
);

create table quantumcore.capacidades (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  agente_id uuid,
  nodo_id uuid,
  codigo text not null check (codigo ~ '^[a-z0-9]+(?:[.:_-][a-z0-9]+)*$'),
  acciones text[] not null default '{}',
  alcance jsonb not null default '{}'::jsonb,
  estado text not null default 'activo' check (estado in ('activo', 'suspendido', 'revocado')),
  vigente_desde timestamptz not null default now(),
  vigente_hasta timestamptz,
  creado_en timestamptz not null default now(),
  foreign key (agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete cascade,
  foreign key (nodo_id, departamento_id)
    references quantumcore.nodos(id, departamento_id) on delete cascade,
  check (num_nonnulls(agente_id, nodo_id) = 1),
  check (cardinality(acciones) > 0),
  check (vigente_hasta is null or vigente_hasta > vigente_desde)
);

create table quantumcore.conexiones (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  codigo text not null unique check (codigo ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  origen_tipo text not null check (origen_tipo in ('quantumcore', 'departamento', 'repositorio', 'nodo')),
  origen_id uuid,
  destino_tipo text not null check (destino_tipo in ('quantumcore', 'departamento', 'repositorio', 'nodo')),
  destino_id uuid,
  transporte text not null default 'https' check (transporte in ('https', 'postgres')),
  version_contrato text not null default '1.0',
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'saludable', 'degradado', 'revocado')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table quantumcore.referencias_credenciales (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  codigo text not null unique check (codigo ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  gestor text not null check (gestor in ('google_secret_manager', 'supabase_vault', 'github_app', 'local_desarrollo')),
  referencia text not null check (referencia !~ '[[:space:]]'),
  proposito text not null,
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'activa', 'vencida', 'revocada')),
  vence_en timestamptz,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (length(referencia) between 3 and 500)
);

create table quantumcore.auditoria (
  id bigint generated always as identity primary key,
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  actor_usuario_id uuid references auth.users(id) on delete set null,
  actor_codigo text not null,
  accion text not null,
  recurso_tipo text not null,
  recurso_id text,
  resultado text not null check (resultado in ('permitido', 'rechazado', 'error')),
  detalle jsonb not null default '{}'::jsonb,
  correlacion_id uuid,
  ocurrido_en timestamptz not null default now()
);

create index repositorios_departamento_idx on quantumcore.repositorios (departamento_id);
create index agentes_departamento_idx on quantumcore.agentes (departamento_id);
create index agentes_usuario_idx on quantumcore.agentes (usuario_id) where usuario_id is not null;
create index ceos_departamento_idx on quantumcore.ceos (departamento_id);
create index ceos_agente_idx on quantumcore.ceos (agente_id);
create index nodos_departamento_idx on quantumcore.nodos (departamento_id);
create index capacidades_departamento_idx on quantumcore.capacidades (departamento_id);
create index capacidades_agente_idx on quantumcore.capacidades (agente_id) where agente_id is not null;
create index capacidades_nodo_idx on quantumcore.capacidades (nodo_id) where nodo_id is not null;
create index conexiones_departamento_idx on quantumcore.conexiones (departamento_id);
create index referencias_credenciales_departamento_idx
  on quantumcore.referencias_credenciales (departamento_id) where departamento_id is not null;
create index auditoria_departamento_fecha_idx on quantumcore.auditoria (departamento_id, ocurrido_en desc);
create index auditoria_actor_fecha_idx on quantumcore.auditoria (actor_usuario_id, ocurrido_en desc)
  where actor_usuario_id is not null;

create or replace function quantumcore.fijar_actualizado_en()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.actualizado_en = now();
  return new;
end;
$$;

create trigger configuracion_instancia_actualizada
before update on quantumcore.configuracion_instancia
for each row execute function quantumcore.fijar_actualizado_en();
create trigger departamentos_actualizados
before update on quantumcore.departamentos
for each row execute function quantumcore.fijar_actualizado_en();
create trigger repositorios_actualizados
before update on quantumcore.repositorios
for each row execute function quantumcore.fijar_actualizado_en();
create trigger agentes_actualizados
before update on quantumcore.agentes
for each row execute function quantumcore.fijar_actualizado_en();
create trigger nodos_actualizados
before update on quantumcore.nodos
for each row execute function quantumcore.fijar_actualizado_en();
create trigger conexiones_actualizadas
before update on quantumcore.conexiones
for each row execute function quantumcore.fijar_actualizado_en();
create trigger referencias_credenciales_actualizadas
before update on quantumcore.referencias_credenciales
for each row execute function quantumcore.fijar_actualizado_en();

create or replace function quantumcore.es_administrador_global()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and exists (
      select 1
      from quantumcore.agentes
      where usuario_id = (select auth.uid())
        and rol = 'administrador_global'
        and estado = 'activo'
    );
$$;

create or replace function quantumcore.tiene_acceso_departamento(p_departamento_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and exists (
      select 1
      from quantumcore.agentes
      where usuario_id = (select auth.uid())
        and estado = 'activo'
        and (
          rol = 'administrador_global'
          or departamento_id = p_departamento_id
        )
    );
$$;

create or replace function quantumcore.tiene_rol_departamento(
  p_departamento_id uuid,
  p_roles text[]
)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and exists (
      select 1
      from quantumcore.agentes
      where usuario_id = (select auth.uid())
        and estado = 'activo'
        and rol = any(p_roles)
        and (
          rol = 'administrador_global'
          or departamento_id = p_departamento_id
        )
    );
$$;

revoke all on function quantumcore.fijar_actualizado_en() from public, anon, authenticated;
revoke all on function quantumcore.es_administrador_global() from public, anon;
revoke all on function quantumcore.tiene_acceso_departamento(uuid) from public, anon;
revoke all on function quantumcore.tiene_rol_departamento(uuid, text[]) from public, anon;
grant execute on function quantumcore.es_administrador_global() to authenticated, service_role;
grant execute on function quantumcore.tiene_acceso_departamento(uuid) to authenticated, service_role;
grant execute on function quantumcore.tiene_rol_departamento(uuid, text[]) to authenticated, service_role;

create or replace function quantumcore.impedir_modificacion_auditoria()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  raise exception using errcode = '55000', message = 'auditoria es inmutable';
end;
$$;

revoke all on function quantumcore.impedir_modificacion_auditoria() from public, anon, authenticated;

create trigger auditoria_inmutable
before update or delete on quantumcore.auditoria
for each row execute function quantumcore.impedir_modificacion_auditoria();

alter table quantumcore.configuracion_instancia enable row level security;
alter table quantumcore.departamentos enable row level security;
alter table quantumcore.repositorios enable row level security;
alter table quantumcore.ceos enable row level security;
alter table quantumcore.agentes enable row level security;
alter table quantumcore.nodos enable row level security;
alter table quantumcore.capacidades enable row level security;
alter table quantumcore.conexiones enable row level security;
alter table quantumcore.referencias_credenciales enable row level security;
alter table quantumcore.auditoria enable row level security;

alter table quantumcore.configuracion_instancia force row level security;
alter table quantumcore.departamentos force row level security;
alter table quantumcore.repositorios force row level security;
alter table quantumcore.ceos force row level security;
alter table quantumcore.agentes force row level security;
alter table quantumcore.nodos force row level security;
alter table quantumcore.capacidades force row level security;
alter table quantumcore.conexiones force row level security;
alter table quantumcore.referencias_credenciales force row level security;
alter table quantumcore.auditoria force row level security;

create policy configuracion_instancia_lectura_global
on quantumcore.configuracion_instancia for select to authenticated
using ((select quantumcore.es_administrador_global()));

create policy departamentos_lectura_por_ambito
on quantumcore.departamentos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(id)));

create policy repositorios_lectura_por_ambito
on quantumcore.repositorios for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));

create policy ceos_lectura_por_ambito
on quantumcore.ceos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));

create policy agentes_lectura_por_ambito
on quantumcore.agentes for select to authenticated
using (
  usuario_id = (select auth.uid())
  or (select quantumcore.tiene_acceso_departamento(departamento_id))
);

create policy nodos_lectura_por_ambito
on quantumcore.nodos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));

create policy capacidades_lectura_por_ambito
on quantumcore.capacidades for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));

create policy conexiones_lectura_por_ambito
on quantumcore.conexiones for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));

create policy referencias_credenciales_lectura_restringida
on quantumcore.referencias_credenciales for select to authenticated
using (
  (select quantumcore.tiene_rol_departamento(
    departamento_id,
    array['administrador_global', 'ceo_departamental']::text[]
  ))
);

create policy auditoria_lectura_por_ambito
on quantumcore.auditoria for select to authenticated
using (
  case
    when departamento_id is null then (select quantumcore.es_administrador_global())
    else (select quantumcore.tiene_acceso_departamento(departamento_id))
  end
);

grant select on all tables in schema quantumcore to authenticated;
grant all on all tables in schema quantumcore to service_role;
grant usage, select on all sequences in schema quantumcore to service_role;

create view api_quantumcore.departamentos
with (security_invoker = true)
as
select id, codigo, nombre, descripcion, estado, creado_en, actualizado_en
from quantumcore.departamentos;

create view api_quantumcore.repositorios
with (security_invoker = true)
as
select id, departamento_id, proveedor, identificador_externo, url,
       rama_principal, modo_acceso, estado, creado_en, actualizado_en
from quantumcore.repositorios;

create view api_quantumcore.ceos
with (security_invoker = true)
as
select id, departamento_id, agente_id, autoridad, vigente_desde, vigente_hasta
from quantumcore.ceos;

create view api_quantumcore.agentes
with (security_invoker = true)
as
select id, departamento_id, codigo, nombre, tipo, rol, estado, creado_en, actualizado_en
from quantumcore.agentes;

create view api_quantumcore.nodos
with (security_invoker = true)
as
select id, departamento_id, codigo, nombre, tipo, estado, ultima_actividad_en,
       creado_en, actualizado_en
from quantumcore.nodos;

create view api_quantumcore.capacidades
with (security_invoker = true)
as
select id, departamento_id, agente_id, nodo_id, codigo, acciones, alcance,
       estado, vigente_desde, vigente_hasta
from quantumcore.capacidades;

create view api_quantumcore.conexiones
with (security_invoker = true)
as
select id, departamento_id, codigo, origen_tipo, origen_id, destino_tipo,
       destino_id, transporte, version_contrato, estado, creado_en, actualizado_en
from quantumcore.conexiones;

create view api_quantumcore.auditoria
with (security_invoker = true)
as
select id, departamento_id, actor_codigo, accion, recurso_tipo, recurso_id,
       resultado, detalle, correlacion_id, ocurrido_en
from quantumcore.auditoria;

grant select on all tables in schema api_quantumcore to authenticated, service_role;

comment on schema quantumcore is 'Plano de control privado de QuantumCore';
comment on schema api_quantumcore is 'Vistas de solo lectura con permisos del invocador';
comment on table quantumcore.referencias_credenciales is
  'Solo referencias a gestores de secretos; nunca contiene valores de credenciales';
comment on table quantumcore.auditoria is
  'Registro inmutable de acciones sensibles y decisiones de autorización';

commit;
