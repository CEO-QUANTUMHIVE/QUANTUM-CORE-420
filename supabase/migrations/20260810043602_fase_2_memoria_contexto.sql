begin;

create extension if not exists vector with schema extensions;

-- Supabase puede tener pgvector instalado en public o extensions.
set local search_path = quantumcore, api_quantumcore, public, extensions, pg_catalog;

do $$
begin
  if not exists (
    select 1
    from pg_constraint
    where conname = 'repositorios_id_departamento_unique'
      and conrelid = 'quantumcore.repositorios'::regclass
  ) then
    alter table quantumcore.repositorios
      add constraint repositorios_id_departamento_unique
      unique (id, departamento_id);
  end if;
end;
$$;

create table quantumcore.sesiones (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null,
  repositorio_id uuid not null,
  agente_id uuid not null,
  herramienta text not null check (length(herramienta) between 1 and 120),
  rama text not null check (length(rama) between 1 and 300),
  version_repositorio text not null check (length(version_repositorio) between 1 and 200),
  objetivo_referencia text not null check (length(objetivo_referencia) between 1 and 500),
  trabajo_referencia text check (trabajo_referencia is null or length(trabajo_referencia) between 1 and 500),
  estado text not null default 'activa'
    check (estado in ('activa', 'bloqueada', 'completada', 'fallida', 'cancelada')),
  resumen text not null default '' check (length(resumen) <= 20000),
  contexto_entregado jsonb not null default '[]'::jsonb
    check (jsonb_typeof(contexto_entregado) = 'array'),
  avances jsonb not null default '[]'::jsonb
    check (jsonb_typeof(avances) = 'array'),
  decisiones jsonb not null default '[]'::jsonb
    check (jsonb_typeof(decisiones) = 'array'),
  evidencias jsonb not null default '[]'::jsonb
    check (jsonb_typeof(evidencias) = 'array'),
  bloqueos jsonb not null default '[]'::jsonb
    check (jsonb_typeof(bloqueos) = 'array'),
  entrega_final text check (entrega_final is null or length(entrega_final) <= 20000),
  siguiente_paso text check (siguiente_paso is null or length(siguiente_paso) <= 5000),
  iniciada_en timestamptz not null default now(),
  cerrada_en timestamptz,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  busqueda tsvector generated always as (
    setweight(to_tsvector('spanish'::regconfig, coalesce(objetivo_referencia, '')), 'A') ||
    setweight(to_tsvector('spanish'::regconfig, coalesce(resumen, '')), 'B') ||
    setweight(to_tsvector('spanish'::regconfig, coalesce(siguiente_paso, '')), 'C')
  ) stored,
  embedding vector(384),
  modelo_embedding text,
  unique (id, departamento_id),
  foreign key (departamento_id)
    references quantumcore.departamentos(id) on delete restrict,
  foreign key (repositorio_id, departamento_id)
    references quantumcore.repositorios(id, departamento_id) on delete restrict,
  foreign key (agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  check (cerrada_en is null or cerrada_en >= iniciada_en),
  check (
    (estado in ('activa', 'bloqueada') and cerrada_en is null)
    or (estado in ('completada', 'fallida', 'cancelada') and cerrada_en is not null)
  ),
  check (
    (embedding is null and modelo_embedding is null)
    or (embedding is not null and coalesce(modelo_embedding, '') <> '')
  )
);

create table quantumcore.resumenes_departamento (
  id uuid primary key default gen_random_uuid(),
  linaje_id uuid not null default gen_random_uuid(),
  version integer not null default 1 check (version > 0),
  corrige_a_id uuid references quantumcore.resumenes_departamento(id) on delete restrict,
  departamento_id uuid not null,
  repositorio_id uuid not null,
  sesion_id uuid,
  autor_agente_id uuid not null,
  validador_agente_id uuid,
  titulo text not null check (length(titulo) between 1 and 300),
  contenido text not null check (length(contenido) between 1 and 20000),
  origen_tipo text not null
    check (origen_tipo in ('trabajo', 'commit', 'entrega', 'sesion', 'documento', 'evento')),
  origen_id text not null check (length(origen_id) between 1 and 500),
  evidencia jsonb not null default '[]'::jsonb
    check (jsonb_typeof(evidencia) = 'array'),
  clasificacion_confianza text not null default 'no_validada'
    check (clasificacion_confianza in ('no_validada', 'validada_departamento', 'validada_global')),
  clasificacion_sensibilidad text not null default 'restringida'
    check (clasificacion_sensibilidad in ('restringida', 'interna', 'publica')),
  ambito_lectura text not null default 'interno_departamento'
    check (ambito_lectura in ('interno_departamento', 'ecosistema', 'solo_administradores')),
  estado text not null default 'borrador'
    check (estado in ('borrador', 'validado', 'promovido', 'cuarentena', 'retirado')),
  contenido_no_confiable boolean not null default true check (contenido_no_confiable),
  huella_contenido text not null default '' check (length(huella_contenido) in (0, 64)),
  validado_en timestamptz,
  vigente_desde timestamptz not null default now(),
  vigente_hasta timestamptz,
  creado_en timestamptz not null default now(),
  busqueda tsvector generated always as (
    setweight(to_tsvector('spanish'::regconfig, coalesce(titulo, '')), 'A') ||
    setweight(to_tsvector('spanish'::regconfig, coalesce(contenido, '')), 'B')
  ) stored,
  embedding vector(384),
  modelo_embedding text,
  unique (linaje_id, version),
  unique (id, departamento_id),
  foreign key (departamento_id)
    references quantumcore.departamentos(id) on delete restrict,
  foreign key (repositorio_id, departamento_id)
    references quantumcore.repositorios(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict,
  foreign key (autor_agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  foreign key (validador_agente_id)
    references quantumcore.agentes(id) on delete restrict,
  check (
    (version = 1 and corrige_a_id is null)
    or (version > 1 and corrige_a_id is not null)
  ),
  check (vigente_hasta is null or vigente_hasta > vigente_desde),
  check (
    (embedding is null and modelo_embedding is null)
    or (embedding is not null and coalesce(modelo_embedding, '') <> '')
  )
);

create table quantumcore.memorias_globales (
  id uuid primary key default gen_random_uuid(),
  linaje_id uuid not null default gen_random_uuid(),
  version integer not null default 1 check (version > 0),
  corrige_a_id uuid references quantumcore.memorias_globales(id) on delete restrict,
  resumen_origen_id uuid not null,
  departamento_origen_id uuid not null,
  repositorio_id uuid not null,
  autor_agente_id uuid not null,
  validador_agente_id uuid,
  titulo text not null check (length(titulo) between 1 and 300),
  contenido text not null check (length(contenido) between 1 and 20000),
  origen_tipo text not null check (origen_tipo in ('trabajo', 'commit', 'entrega')),
  origen_id text not null check (length(origen_id) between 1 and 500),
  evidencia jsonb not null default '[]'::jsonb
    check (jsonb_typeof(evidencia) = 'array'),
  clasificacion_confianza text not null default 'no_validada'
    check (clasificacion_confianza in ('no_validada', 'validada_departamento', 'validada_global')),
  clasificacion_sensibilidad text not null default 'restringida'
    check (clasificacion_sensibilidad in ('restringida', 'interna', 'publica')),
  ambito_lectura text not null default 'interno_departamento'
    check (ambito_lectura in ('interno_departamento', 'ecosistema', 'solo_administradores')),
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'aprobada', 'cuarentena', 'retirada')),
  contenido_no_confiable boolean not null default true check (contenido_no_confiable),
  huella_contenido text not null default '' check (length(huella_contenido) in (0, 64)),
  validado_en timestamptz,
  vigente_desde timestamptz not null default now(),
  vigente_hasta timestamptz,
  creado_en timestamptz not null default now(),
  busqueda tsvector generated always as (
    setweight(to_tsvector('spanish'::regconfig, coalesce(titulo, '')), 'A') ||
    setweight(to_tsvector('spanish'::regconfig, coalesce(contenido, '')), 'B')
  ) stored,
  embedding vector(384),
  modelo_embedding text,
  unique (linaje_id, version),
  foreign key (resumen_origen_id, departamento_origen_id)
    references quantumcore.resumenes_departamento(id, departamento_id) on delete restrict,
  foreign key (departamento_origen_id)
    references quantumcore.departamentos(id) on delete restrict,
  foreign key (repositorio_id, departamento_origen_id)
    references quantumcore.repositorios(id, departamento_id) on delete restrict,
  foreign key (autor_agente_id, departamento_origen_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  foreign key (validador_agente_id)
    references quantumcore.agentes(id) on delete restrict,
  check (
    (version = 1 and corrige_a_id is null)
    or (version > 1 and corrige_a_id is not null)
  ),
  check (vigente_hasta is null or vigente_hasta > vigente_desde),
  check (
    (embedding is null and modelo_embedding is null)
    or (embedding is not null and coalesce(modelo_embedding, '') <> '')
  )
);

create table quantumcore.decisiones_globales (
  id uuid primary key default gen_random_uuid(),
  linaje_id uuid not null default gen_random_uuid(),
  version integer not null default 1 check (version > 0),
  corrige_a_id uuid references quantumcore.decisiones_globales(id) on delete restrict,
  departamento_id uuid,
  repositorio_id uuid,
  sesion_id uuid,
  autor_agente_id uuid not null references quantumcore.agentes(id) on delete restrict,
  validador_agente_id uuid references quantumcore.agentes(id) on delete restrict,
  titulo text not null check (length(titulo) between 1 and 300),
  decision text not null check (length(decision) between 1 and 20000),
  fundamento text not null default '' check (length(fundamento) <= 20000),
  consecuencias jsonb not null default '[]'::jsonb
    check (jsonb_typeof(consecuencias) = 'array'),
  origen_tipo text not null
    check (origen_tipo in ('trabajo', 'commit', 'entrega', 'sesion', 'documento', 'manual')),
  origen_id text not null check (length(origen_id) between 1 and 500),
  evidencia jsonb not null default '[]'::jsonb
    check (jsonb_typeof(evidencia) = 'array'),
  clasificacion_confianza text not null default 'no_validada'
    check (clasificacion_confianza in ('no_validada', 'validada_departamento', 'validada_global')),
  clasificacion_sensibilidad text not null default 'restringida'
    check (clasificacion_sensibilidad in ('restringida', 'interna', 'publica')),
  ambito_lectura text not null default 'solo_administradores'
    check (ambito_lectura in ('interno_departamento', 'ecosistema', 'solo_administradores')),
  estado text not null default 'propuesta'
    check (estado in ('propuesta', 'vigente', 'cuarentena', 'revocada')),
  aplicable_como_control boolean not null default false check (not aplicable_como_control),
  huella_contenido text not null default '' check (length(huella_contenido) in (0, 64)),
  validado_en timestamptz,
  vigente_desde timestamptz not null default now(),
  vigente_hasta timestamptz,
  creado_en timestamptz not null default now(),
  busqueda tsvector generated always as (
    setweight(to_tsvector('spanish'::regconfig, coalesce(titulo, '')), 'A') ||
    setweight(to_tsvector('spanish'::regconfig, coalesce(decision, '')), 'B') ||
    setweight(to_tsvector('spanish'::regconfig, coalesce(fundamento, '')), 'C')
  ) stored,
  embedding vector(384),
  modelo_embedding text,
  unique (linaje_id, version),
  foreign key (departamento_id)
    references quantumcore.departamentos(id) on delete restrict,
  foreign key (repositorio_id, departamento_id)
    references quantumcore.repositorios(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict,
  check (
    (departamento_id is null and repositorio_id is null and sesion_id is null)
    or departamento_id is not null
  ),
  check (
    (version = 1 and corrige_a_id is null)
    or (version > 1 and corrige_a_id is not null)
  ),
  check (vigente_hasta is null or vigente_hasta > vigente_desde),
  check (
    (embedding is null and modelo_embedding is null)
    or (embedding is not null and coalesce(modelo_embedding, '') <> '')
  )
);

create index sesiones_departamento_estado_fecha_idx
  on quantumcore.sesiones (departamento_id, estado, iniciada_en desc);
create index sesiones_repositorio_fecha_idx
  on quantumcore.sesiones (repositorio_id, iniciada_en desc);
create index sesiones_agente_fecha_idx
  on quantumcore.sesiones (agente_id, iniciada_en desc);
create index sesiones_busqueda_idx
  on quantumcore.sesiones using gin (busqueda);
create index sesiones_embedding_hnsw_idx
  on quantumcore.sesiones using hnsw (embedding vector_cosine_ops)
  where embedding is not null;

create index resumenes_departamento_estado_fecha_idx
  on quantumcore.resumenes_departamento (departamento_id, estado, creado_en desc);
create index resumenes_repositorio_fecha_idx
  on quantumcore.resumenes_departamento (repositorio_id, creado_en desc);
create index resumenes_sesion_idx
  on quantumcore.resumenes_departamento (sesion_id) where sesion_id is not null;
create index resumenes_autor_idx
  on quantumcore.resumenes_departamento (autor_agente_id, creado_en desc);
create index resumenes_validador_idx
  on quantumcore.resumenes_departamento (validador_agente_id)
  where validador_agente_id is not null;
create index resumenes_corrige_idx
  on quantumcore.resumenes_departamento (corrige_a_id) where corrige_a_id is not null;
create index resumenes_busqueda_idx
  on quantumcore.resumenes_departamento using gin (busqueda);
create index resumenes_embedding_hnsw_idx
  on quantumcore.resumenes_departamento using hnsw (embedding vector_cosine_ops)
  where embedding is not null;

create index memorias_departamento_estado_fecha_idx
  on quantumcore.memorias_globales (departamento_origen_id, estado, creado_en desc);
create index memorias_repositorio_fecha_idx
  on quantumcore.memorias_globales (repositorio_id, creado_en desc);
create index memorias_resumen_idx
  on quantumcore.memorias_globales (resumen_origen_id);
create index memorias_autor_idx
  on quantumcore.memorias_globales (autor_agente_id, creado_en desc);
create index memorias_validador_idx
  on quantumcore.memorias_globales (validador_agente_id)
  where validador_agente_id is not null;
create index memorias_corrige_idx
  on quantumcore.memorias_globales (corrige_a_id) where corrige_a_id is not null;
create index memorias_busqueda_idx
  on quantumcore.memorias_globales using gin (busqueda);
create index memorias_embedding_hnsw_idx
  on quantumcore.memorias_globales using hnsw (embedding vector_cosine_ops)
  where embedding is not null;

create index decisiones_departamento_estado_fecha_idx
  on quantumcore.decisiones_globales (departamento_id, estado, creado_en desc);
create index decisiones_repositorio_fecha_idx
  on quantumcore.decisiones_globales (repositorio_id, creado_en desc)
  where repositorio_id is not null;
create index decisiones_sesion_idx
  on quantumcore.decisiones_globales (sesion_id) where sesion_id is not null;
create index decisiones_autor_idx
  on quantumcore.decisiones_globales (autor_agente_id, creado_en desc);
create index decisiones_validador_idx
  on quantumcore.decisiones_globales (validador_agente_id)
  where validador_agente_id is not null;
create index decisiones_corrige_idx
  on quantumcore.decisiones_globales (corrige_a_id) where corrige_a_id is not null;
create index decisiones_busqueda_idx
  on quantumcore.decisiones_globales using gin (busqueda);
create index decisiones_embedding_hnsw_idx
  on quantumcore.decisiones_globales using hnsw (embedding vector_cosine_ops)
  where embedding is not null;

create trigger sesiones_actualizadas
before update on quantumcore.sesiones
for each row execute function quantumcore.fijar_actualizado_en();

create or replace function quantumcore.rango_confianza(p_clasificacion text)
returns integer
language sql
immutable
set search_path = ''
as $$
  select case p_clasificacion
    when 'no_validada' then 0
    when 'validada_departamento' then 1
    when 'validada_global' then 2
    else -1
  end;
$$;

create or replace function quantumcore.es_agente_activo()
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
    );
$$;

create or replace function quantumcore.puede_leer_contenido(
  p_departamento_id uuid,
  p_ambito_lectura text,
  p_publicable_ecosistema boolean
)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and (
      (select quantumcore.es_administrador_global())
      or case p_ambito_lectura
        when 'solo_administradores' then false
        when 'interno_departamento' then
          p_departamento_id is not null
          and (select quantumcore.tiene_acceso_departamento(p_departamento_id))
        when 'ecosistema' then
          (
            p_departamento_id is not null
            and (select quantumcore.tiene_acceso_departamento(p_departamento_id))
          )
          or (
            p_publicable_ecosistema
            and (select quantumcore.es_agente_activo())
          )
        else false
      end
    );
$$;

create or replace function quantumcore.es_validador_confianza(
  p_agente_id uuid,
  p_departamento_id uuid,
  p_clasificacion text
)
returns boolean
language sql
stable
set search_path = ''
as $$
  select case p_clasificacion
    when 'no_validada' then p_agente_id is null
    when 'validada_departamento' then exists (
      select 1
      from quantumcore.agentes
      where id = p_agente_id
        and estado = 'activo'
        and (
          rol = 'administrador_global'
          or (rol = 'ceo_departamental' and departamento_id = p_departamento_id)
        )
    )
    when 'validada_global' then exists (
      select 1
      from quantumcore.agentes
      where id = p_agente_id
        and estado = 'activo'
        and rol = 'administrador_global'
    )
    else false
  end;
$$;

create or replace function quantumcore.es_resumen_actual(p_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and not exists (
      select 1
      from quantumcore.resumenes_departamento
      where corrige_a_id = p_id
    );
$$;

create or replace function quantumcore.es_memoria_actual(p_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and not exists (
      select 1
      from quantumcore.memorias_globales
      where corrige_a_id = p_id
    );
$$;

create or replace function quantumcore.es_decision_actual(p_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select (select auth.uid()) is not null
    and not exists (
      select 1
      from quantumcore.decisiones_globales
      where corrige_a_id = p_id
    );
$$;

create or replace function quantumcore.validar_resumen_departamento()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  anterior quantumcore.resumenes_departamento%rowtype;
begin
  new.huella_contenido := encode(extensions.digest(new.contenido, 'sha256'), 'hex');

  if new.version = 1 then
    if new.corrige_a_id is not null then
      raise exception using errcode = '23514', message = 'la primera version no corrige otra';
    end if;
  else
    select * into anterior
    from quantumcore.resumenes_departamento
    where id = new.corrige_a_id
    for key share;

    if not found then
      raise exception using errcode = '23503', message = 'resumen corregido inexistente';
    end if;
    if new.linaje_id <> anterior.linaje_id or new.version <> anterior.version + 1 then
      raise exception using errcode = '23514', message = 'version o linaje de resumen invalido';
    end if;
    if new.departamento_id <> anterior.departamento_id
       or new.repositorio_id <> anterior.repositorio_id
       or new.origen_tipo <> anterior.origen_tipo
       or new.origen_id <> anterior.origen_id then
      raise exception using errcode = '23514', message = 'una correccion no cambia su procedencia';
    end if;
  end if;

  if not quantumcore.es_validador_confianza(
    new.validador_agente_id,
    new.departamento_id,
    new.clasificacion_confianza
  ) then
    raise exception using errcode = '42501', message = 'validador insuficiente para la confianza declarada';
  end if;

  if new.clasificacion_confianza = 'no_validada' then
    new.validado_en := null;
  elsif new.validado_en is null then
    new.validado_en := now();
  end if;

  if new.estado = 'promovido'
     and new.clasificacion_confianza = 'no_validada' then
    raise exception using errcode = '23514', message = 'un resumen promovido requiere validacion';
  end if;

  if new.ambito_lectura = 'ecosistema'
     and (
       new.estado <> 'promovido'
       or new.clasificacion_confianza <> 'validada_global'
     ) then
    raise exception using errcode = '23514', message = 'el ambito ecosistema requiere promocion y validacion global';
  end if;

  return new;
end;
$$;

create or replace function quantumcore.validar_memoria_global()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  resumen quantumcore.resumenes_departamento%rowtype;
  anterior quantumcore.memorias_globales%rowtype;
begin
  select * into resumen
  from quantumcore.resumenes_departamento
  where id = new.resumen_origen_id;

  if not found or resumen.estado <> 'promovido' then
    raise exception using errcode = '23514', message = 'la memoria global requiere un resumen promovido';
  end if;
  if new.departamento_origen_id <> resumen.departamento_id
     or new.repositorio_id <> resumen.repositorio_id
     or new.origen_tipo <> resumen.origen_tipo
     or new.origen_id <> resumen.origen_id then
    raise exception using errcode = '23514', message = 'la promocion debe conservar la procedencia';
  end if;
  if quantumcore.rango_confianza(new.clasificacion_confianza)
     > quantumcore.rango_confianza(resumen.clasificacion_confianza) then
    raise exception using errcode = '23514', message = 'promover no eleva la confianza';
  end if;

  new.huella_contenido := encode(extensions.digest(new.contenido, 'sha256'), 'hex');

  if new.version = 1 then
    if new.corrige_a_id is not null then
      raise exception using errcode = '23514', message = 'la primera version no corrige otra';
    end if;
  else
    select * into anterior
    from quantumcore.memorias_globales
    where id = new.corrige_a_id
    for key share;

    if not found then
      raise exception using errcode = '23503', message = 'memoria corregida inexistente';
    end if;
    if new.linaje_id <> anterior.linaje_id or new.version <> anterior.version + 1 then
      raise exception using errcode = '23514', message = 'version o linaje de memoria invalido';
    end if;
    if new.resumen_origen_id <> anterior.resumen_origen_id
       or new.departamento_origen_id <> anterior.departamento_origen_id
       or new.repositorio_id <> anterior.repositorio_id
       or new.origen_tipo <> anterior.origen_tipo
       or new.origen_id <> anterior.origen_id then
      raise exception using errcode = '23514', message = 'una correccion no cambia su procedencia';
    end if;
  end if;

  if not quantumcore.es_validador_confianza(
    new.validador_agente_id,
    new.departamento_origen_id,
    new.clasificacion_confianza
  ) then
    raise exception using errcode = '42501', message = 'validador insuficiente para la confianza declarada';
  end if;

  if new.clasificacion_confianza = 'no_validada' then
    new.validado_en := null;
  elsif new.validado_en is null then
    new.validado_en := now();
  end if;

  if new.estado = 'aprobada'
     and new.clasificacion_confianza = 'no_validada' then
    raise exception using errcode = '23514', message = 'una memoria aprobada requiere validacion';
  end if;

  if new.ambito_lectura = 'ecosistema'
     and (
       new.estado <> 'aprobada'
       or new.clasificacion_confianza <> 'validada_global'
     ) then
    raise exception using errcode = '23514', message = 'el ambito ecosistema requiere aprobacion y validacion global';
  end if;

  return new;
end;
$$;

create or replace function quantumcore.validar_decision_global()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  anterior quantumcore.decisiones_globales%rowtype;
begin
  new.huella_contenido := encode(
    extensions.digest(new.decision || E'\n' || new.fundamento, 'sha256'),
    'hex'
  );

  if new.version = 1 then
    if new.corrige_a_id is not null then
      raise exception using errcode = '23514', message = 'la primera version no corrige otra';
    end if;
  else
    select * into anterior
    from quantumcore.decisiones_globales
    where id = new.corrige_a_id
    for key share;

    if not found then
      raise exception using errcode = '23503', message = 'decision corregida inexistente';
    end if;
    if new.linaje_id <> anterior.linaje_id or new.version <> anterior.version + 1 then
      raise exception using errcode = '23514', message = 'version o linaje de decision invalido';
    end if;
    if new.departamento_id is distinct from anterior.departamento_id
       or new.repositorio_id is distinct from anterior.repositorio_id
       or new.origen_tipo <> anterior.origen_tipo
       or new.origen_id <> anterior.origen_id then
      raise exception using errcode = '23514', message = 'una correccion no cambia su procedencia';
    end if;
  end if;

  if not quantumcore.es_validador_confianza(
    new.validador_agente_id,
    new.departamento_id,
    new.clasificacion_confianza
  ) then
    raise exception using errcode = '42501', message = 'validador insuficiente para la confianza declarada';
  end if;

  if new.clasificacion_confianza = 'no_validada' then
    new.validado_en := null;
  elsif new.validado_en is null then
    new.validado_en := now();
  end if;

  if new.estado = 'vigente'
     and new.clasificacion_confianza = 'no_validada' then
    raise exception using errcode = '23514', message = 'una decision vigente requiere validacion';
  end if;

  if new.ambito_lectura = 'ecosistema'
     and (
       new.estado <> 'vigente'
       or new.clasificacion_confianza <> 'validada_global'
     ) then
    raise exception using errcode = '23514', message = 'el ambito ecosistema requiere vigencia y validacion global';
  end if;

  return new;
end;
$$;

create or replace function quantumcore.impedir_mutacion_memoria()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  raise exception using errcode = '55000', message = 'el historial de memoria es inmutable; cree una correccion';
end;
$$;

create trigger resumenes_validar_antes_insertar
before insert on quantumcore.resumenes_departamento
for each row execute function quantumcore.validar_resumen_departamento();

create trigger memorias_validar_antes_insertar
before insert on quantumcore.memorias_globales
for each row execute function quantumcore.validar_memoria_global();

create trigger decisiones_validar_antes_insertar
before insert on quantumcore.decisiones_globales
for each row execute function quantumcore.validar_decision_global();

create trigger resumenes_historial_inmutable
before update or delete on quantumcore.resumenes_departamento
for each row execute function quantumcore.impedir_mutacion_memoria();

create trigger memorias_historial_inmutable
before update or delete on quantumcore.memorias_globales
for each row execute function quantumcore.impedir_mutacion_memoria();

create trigger decisiones_historial_inmutable
before update or delete on quantumcore.decisiones_globales
for each row execute function quantumcore.impedir_mutacion_memoria();

revoke all on function quantumcore.rango_confianza(text) from public, anon, authenticated;
revoke all on function quantumcore.es_agente_activo() from public, anon;
revoke all on function quantumcore.puede_leer_contenido(uuid, text, boolean) from public, anon;
revoke all on function quantumcore.es_validador_confianza(uuid, uuid, text) from public, anon, authenticated;
revoke all on function quantumcore.es_resumen_actual(uuid) from public, anon;
revoke all on function quantumcore.es_memoria_actual(uuid) from public, anon;
revoke all on function quantumcore.es_decision_actual(uuid) from public, anon;
revoke all on function quantumcore.validar_resumen_departamento() from public, anon, authenticated;
revoke all on function quantumcore.validar_memoria_global() from public, anon, authenticated;
revoke all on function quantumcore.validar_decision_global() from public, anon, authenticated;
revoke all on function quantumcore.impedir_mutacion_memoria() from public, anon, authenticated;

grant execute on function quantumcore.rango_confianza(text) to service_role;
grant execute on function quantumcore.es_validador_confianza(uuid, uuid, text) to service_role;
grant execute on function quantumcore.es_agente_activo() to authenticated, service_role;
grant execute on function quantumcore.puede_leer_contenido(uuid, text, boolean)
  to authenticated, service_role;
grant execute on function quantumcore.es_resumen_actual(uuid) to authenticated, service_role;
grant execute on function quantumcore.es_memoria_actual(uuid) to authenticated, service_role;
grant execute on function quantumcore.es_decision_actual(uuid) to authenticated, service_role;

alter table quantumcore.sesiones enable row level security;
alter table quantumcore.resumenes_departamento enable row level security;
alter table quantumcore.memorias_globales enable row level security;
alter table quantumcore.decisiones_globales enable row level security;

alter table quantumcore.sesiones force row level security;
alter table quantumcore.resumenes_departamento force row level security;
alter table quantumcore.memorias_globales force row level security;
alter table quantumcore.decisiones_globales force row level security;

create policy sesiones_lectura_por_ambito
on quantumcore.sesiones for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));

create policy resumenes_lectura_por_ambito
on quantumcore.resumenes_departamento for select to authenticated
using (
  (select quantumcore.puede_leer_contenido(
    departamento_id,
    ambito_lectura,
    estado = 'promovido'
      and clasificacion_confianza = 'validada_global'
  ))
);

create policy memorias_lectura_por_ambito
on quantumcore.memorias_globales for select to authenticated
using (
  (select quantumcore.puede_leer_contenido(
    departamento_origen_id,
    ambito_lectura,
    estado = 'aprobada'
      and clasificacion_confianza = 'validada_global'
  ))
);

create policy decisiones_lectura_por_ambito
on quantumcore.decisiones_globales for select to authenticated
using (
  (select quantumcore.puede_leer_contenido(
    departamento_id,
    ambito_lectura,
    estado = 'vigente'
      and clasificacion_confianza = 'validada_global'
  ))
);

revoke all on quantumcore.sesiones from public, anon, authenticated;
revoke all on quantumcore.resumenes_departamento from public, anon, authenticated;
revoke all on quantumcore.memorias_globales from public, anon, authenticated;
revoke all on quantumcore.decisiones_globales from public, anon, authenticated;

grant select on quantumcore.sesiones to authenticated;
grant select on quantumcore.resumenes_departamento to authenticated;
grant select on quantumcore.memorias_globales to authenticated;
grant select on quantumcore.decisiones_globales to authenticated;

grant all on quantumcore.sesiones to service_role;
grant all on quantumcore.resumenes_departamento to service_role;
grant all on quantumcore.memorias_globales to service_role;
grant all on quantumcore.decisiones_globales to service_role;

create view api_quantumcore.sesiones
with (security_invoker = true)
as
select id, departamento_id, repositorio_id, agente_id, herramienta, rama,
       version_repositorio, objetivo_referencia, trabajo_referencia, estado,
       resumen, contexto_entregado, avances, decisiones, evidencias, bloqueos,
       entrega_final, siguiente_paso, iniciada_en, cerrada_en, creado_en,
       actualizado_en, modelo_embedding
from quantumcore.sesiones;

create view api_quantumcore.resumenes_departamento
with (security_invoker = true)
as
select id, linaje_id, version, corrige_a_id, departamento_id, repositorio_id,
       sesion_id, autor_agente_id, validador_agente_id, titulo, contenido,
       origen_tipo, origen_id, evidencia, clasificacion_confianza,
       clasificacion_sensibilidad, ambito_lectura, estado,
       contenido_no_confiable, huella_contenido, validado_en, vigente_desde,
       vigente_hasta, creado_en, modelo_embedding
from quantumcore.resumenes_departamento;

create view api_quantumcore.memorias_globales
with (security_invoker = true)
as
select id, linaje_id, version, corrige_a_id, resumen_origen_id,
       departamento_origen_id, repositorio_id, autor_agente_id,
       validador_agente_id, titulo, contenido, origen_tipo, origen_id,
       evidencia, clasificacion_confianza, clasificacion_sensibilidad,
       ambito_lectura, estado, contenido_no_confiable, huella_contenido,
       validado_en, vigente_desde, vigente_hasta, creado_en, modelo_embedding
from quantumcore.memorias_globales;

create view api_quantumcore.decisiones_globales
with (security_invoker = true)
as
select id, linaje_id, version, corrige_a_id, departamento_id, repositorio_id,
       sesion_id, autor_agente_id, validador_agente_id, titulo, decision,
       fundamento, consecuencias, origen_tipo, origen_id, evidencia,
       clasificacion_confianza, clasificacion_sensibilidad, ambito_lectura,
       estado, aplicable_como_control, huella_contenido, validado_en,
       vigente_desde, vigente_hasta, creado_en, modelo_embedding
from quantumcore.decisiones_globales;

create view api_quantumcore.trazabilidad_memoria
with (security_invoker = true)
as
select
  memoria.id as memoria_id,
  memoria.resumen_origen_id as resumen_id,
  resumen.sesion_id,
  memoria.departamento_origen_id as departamento_id,
  memoria.repositorio_id,
  memoria.origen_tipo,
  memoria.origen_id,
  memoria.evidencia,
  2::integer as saltos_hasta_origen
from quantumcore.memorias_globales memoria
join quantumcore.resumenes_departamento resumen
  on resumen.id = memoria.resumen_origen_id
where quantumcore.es_memoria_actual(memoria.id)
  and quantumcore.es_resumen_actual(resumen.id);

grant select on api_quantumcore.sesiones to authenticated, service_role;
grant select on api_quantumcore.resumenes_departamento to authenticated, service_role;
grant select on api_quantumcore.memorias_globales to authenticated, service_role;
grant select on api_quantumcore.decisiones_globales to authenticated, service_role;
grant select on api_quantumcore.trazabilidad_memoria to authenticated, service_role;

create or replace function api_quantumcore.buscar_memoria_textual(
  p_consulta text,
  p_limite integer default 20
)
returns table (
  tipo text,
  id uuid,
  departamento_id uuid,
  repositorio_id uuid,
  titulo text,
  contenido text,
  clasificacion_confianza text,
  clasificacion_sensibilidad text,
  ambito_lectura text,
  origen_tipo text,
  origen_id text,
  relevancia real
)
language sql
stable
security invoker
set search_path = pg_catalog, public, extensions
as $$
  with consulta as (
    select websearch_to_tsquery('spanish'::regconfig, left(trim(p_consulta), 500)) as valor
  ), fuentes as (
    select
      'sesion'::text as tipo,
      s.id,
      s.departamento_id,
      s.repositorio_id,
      s.objetivo_referencia as titulo,
      s.resumen as contenido,
      'no_validada'::text as clasificacion_confianza,
      'restringida'::text as clasificacion_sensibilidad,
      'interno_departamento'::text as ambito_lectura,
      'sesion'::text as origen_tipo,
      s.id::text as origen_id,
      s.busqueda
    from quantumcore.sesiones s
    where s.estado in ('activa', 'bloqueada', 'completada')

    union all

    select
      'resumen_departamento'::text,
      r.id,
      r.departamento_id,
      r.repositorio_id,
      r.titulo,
      r.contenido,
      r.clasificacion_confianza,
      r.clasificacion_sensibilidad,
      r.ambito_lectura,
      r.origen_tipo,
      r.origen_id,
      r.busqueda
    from quantumcore.resumenes_departamento r
    where r.estado in ('validado', 'promovido')
      and r.vigente_desde <= now()
      and (r.vigente_hasta is null or r.vigente_hasta > now())
      and quantumcore.es_resumen_actual(r.id)

    union all

    select
      'memoria_global'::text,
      m.id,
      m.departamento_origen_id,
      m.repositorio_id,
      m.titulo,
      m.contenido,
      m.clasificacion_confianza,
      m.clasificacion_sensibilidad,
      m.ambito_lectura,
      m.origen_tipo,
      m.origen_id,
      m.busqueda
    from quantumcore.memorias_globales m
    where m.estado = 'aprobada'
      and m.vigente_desde <= now()
      and (m.vigente_hasta is null or m.vigente_hasta > now())
      and quantumcore.es_memoria_actual(m.id)

    union all

    select
      'decision_global'::text,
      d.id,
      d.departamento_id,
      d.repositorio_id,
      d.titulo,
      d.decision || case when d.fundamento = '' then '' else E'\n' || d.fundamento end,
      d.clasificacion_confianza,
      d.clasificacion_sensibilidad,
      d.ambito_lectura,
      d.origen_tipo,
      d.origen_id,
      d.busqueda
    from quantumcore.decisiones_globales d
    where d.estado = 'vigente'
      and d.vigente_desde <= now()
      and (d.vigente_hasta is null or d.vigente_hasta > now())
      and quantumcore.es_decision_actual(d.id)
  )
  select
    f.tipo,
    f.id,
    f.departamento_id,
    f.repositorio_id,
    f.titulo,
    f.contenido,
    f.clasificacion_confianza,
    f.clasificacion_sensibilidad,
    f.ambito_lectura,
    f.origen_tipo,
    f.origen_id,
    ts_rank_cd(f.busqueda, c.valor)::real as relevancia
  from fuentes f
  cross join consulta c
  where length(trim(p_consulta)) between 1 and 500
    and f.busqueda @@ c.valor
  order by relevancia desc, f.tipo, f.id
  limit least(greatest(coalesce(p_limite, 20), 1), 50);
$$;

create or replace function api_quantumcore.buscar_memoria_semantica(
  p_embedding vector(384),
  p_limite integer default 20,
  p_distancia_maxima double precision default 0.45
)
returns table (
  tipo text,
  id uuid,
  departamento_id uuid,
  repositorio_id uuid,
  titulo text,
  contenido text,
  clasificacion_confianza text,
  clasificacion_sensibilidad text,
  ambito_lectura text,
  origen_tipo text,
  origen_id text,
  relevancia double precision
)
language sql
stable
security invoker
set search_path = pg_catalog, public, extensions
as $$
  with fuentes as (
    select
      'sesion'::text as tipo,
      s.id,
      s.departamento_id,
      s.repositorio_id,
      s.objetivo_referencia as titulo,
      s.resumen as contenido,
      'no_validada'::text as clasificacion_confianza,
      'restringida'::text as clasificacion_sensibilidad,
      'interno_departamento'::text as ambito_lectura,
      'sesion'::text as origen_tipo,
      s.id::text as origen_id,
      s.embedding
    from quantumcore.sesiones s
    where s.embedding is not null
      and s.estado in ('activa', 'bloqueada', 'completada')

    union all

    select
      'resumen_departamento'::text,
      r.id,
      r.departamento_id,
      r.repositorio_id,
      r.titulo,
      r.contenido,
      r.clasificacion_confianza,
      r.clasificacion_sensibilidad,
      r.ambito_lectura,
      r.origen_tipo,
      r.origen_id,
      r.embedding
    from quantumcore.resumenes_departamento r
    where r.embedding is not null
      and r.estado in ('validado', 'promovido')
      and r.vigente_desde <= now()
      and (r.vigente_hasta is null or r.vigente_hasta > now())
      and quantumcore.es_resumen_actual(r.id)

    union all

    select
      'memoria_global'::text,
      m.id,
      m.departamento_origen_id,
      m.repositorio_id,
      m.titulo,
      m.contenido,
      m.clasificacion_confianza,
      m.clasificacion_sensibilidad,
      m.ambito_lectura,
      m.origen_tipo,
      m.origen_id,
      m.embedding
    from quantumcore.memorias_globales m
    where m.embedding is not null
      and m.estado = 'aprobada'
      and m.vigente_desde <= now()
      and (m.vigente_hasta is null or m.vigente_hasta > now())
      and quantumcore.es_memoria_actual(m.id)

    union all

    select
      'decision_global'::text,
      d.id,
      d.departamento_id,
      d.repositorio_id,
      d.titulo,
      d.decision || case when d.fundamento = '' then '' else E'\n' || d.fundamento end,
      d.clasificacion_confianza,
      d.clasificacion_sensibilidad,
      d.ambito_lectura,
      d.origen_tipo,
      d.origen_id,
      d.embedding
    from quantumcore.decisiones_globales d
    where d.embedding is not null
      and d.estado = 'vigente'
      and d.vigente_desde <= now()
      and (d.vigente_hasta is null or d.vigente_hasta > now())
      and quantumcore.es_decision_actual(d.id)
  )
  select
    f.tipo,
    f.id,
    f.departamento_id,
    f.repositorio_id,
    f.titulo,
    f.contenido,
    f.clasificacion_confianza,
    f.clasificacion_sensibilidad,
    f.ambito_lectura,
    f.origen_tipo,
    f.origen_id,
    1 - (f.embedding <=> p_embedding) as relevancia
  from fuentes f
  where p_embedding is not null
    and coalesce(p_distancia_maxima, 0.45) between 0 and 2
    and (f.embedding <=> p_embedding) <= coalesce(p_distancia_maxima, 0.45)
  order by f.embedding <=> p_embedding, f.tipo, f.id
  limit least(greatest(coalesce(p_limite, 20), 1), 50);
$$;

revoke all on function api_quantumcore.buscar_memoria_textual(text, integer)
  from public, anon;
revoke all on function api_quantumcore.buscar_memoria_semantica(vector, integer, double precision)
  from public, anon;
grant execute on function api_quantumcore.buscar_memoria_textual(text, integer)
  to authenticated, service_role;
grant execute on function api_quantumcore.buscar_memoria_semantica(vector, integer, double precision)
  to authenticated, service_role;

comment on table quantumcore.sesiones is
  'Diario estructurado de sesiones; no almacena razonamiento privado';
comment on table quantumcore.resumenes_departamento is
  'Referencias y resumenes promovibles; el detalle permanece en el departamento';
comment on table quantumcore.memorias_globales is
  'Memoria global versionada con procedencia, confianza y sensibilidad separadas';
comment on table quantumcore.decisiones_globales is
  'Decisiones versionadas que nunca amplian permisos por si mismas';
comment on function api_quantumcore.buscar_memoria_textual(text, integer) is
  'Busqueda textual con RLS y limite maximo de cincuenta resultados';
comment on function api_quantumcore.buscar_memoria_semantica(vector, integer, double precision) is
  'Busqueda vectorial con RLS; el embedding se genera fuera de esta funcion';

commit;
