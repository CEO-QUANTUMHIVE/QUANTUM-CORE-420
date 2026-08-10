begin;

create extension if not exists pg_cron;

insert into quantumcore.configuracion_instancia (clave, nombre)
values ('principal', 'QuantumHive')
on conflict (clave) do nothing;

create sequence quantumcore.secuencia_eventos as bigint;

create table quantumcore.objetivos (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  repositorio_id uuid,
  creador_agente_id uuid not null references quantumcore.agentes(id) on delete restrict,
  titulo text not null check (length(titulo) between 1 and 300),
  descripcion text not null default '' check (length(descripcion) <= 20000),
  resultado_esperado text not null check (length(resultado_esperado) between 1 and 10000),
  prioridad smallint not null default 50 check (prioridad between 0 and 100),
  estado text not null default 'propuesto'
    check (estado in ('propuesto', 'aprobado', 'en_progreso', 'completado', 'fallido', 'cancelado')),
  clave_idempotencia text not null check (length(clave_idempotencia) between 8 and 200),
  correlacion_id uuid not null default gen_random_uuid(),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  completado_en timestamptz,
  unique (id, departamento_id),
  unique (creador_agente_id, clave_idempotencia),
  foreign key (repositorio_id, departamento_id)
    references quantumcore.repositorios(id, departamento_id) on delete restrict,
  check (repositorio_id is null or departamento_id is not null),
  check (completado_en is null or estado = 'completado')
);

create table quantumcore.trabajos (
  id uuid primary key default gen_random_uuid(),
  objetivo_id uuid not null references quantumcore.objetivos(id) on delete restrict,
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  repositorio_id uuid,
  sesion_id uuid,
  agente_asignado_id uuid,
  nodo_asignado_id uuid,
  titulo text not null check (length(titulo) between 1 and 300),
  instruccion_control jsonb not null check (jsonb_typeof(instruccion_control) = 'object'),
  contenido_no_confiable jsonb not null default '{}'::jsonb
    check (jsonb_typeof(contenido_no_confiable) = 'object'),
  criterios_aceptacion jsonb not null default '[]'::jsonb
    check (jsonb_typeof(criterios_aceptacion) = 'array'),
  perfil_ejecucion text not null check (perfil_ejecucion ~ '^[a-z0-9]+(?:[._-][a-z0-9]+)*@v[0-9]+$'),
  alcance jsonb not null check (jsonb_typeof(alcance) = 'object'),
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'reservado', 'en_ejecucion', 'en_revision',
                      'esperando_aprobacion', 'completado', 'fallido', 'cancelado', 'vencido')),
  prioridad smallint not null default 50 check (prioridad between 0 and 100),
  clave_idempotencia text not null check (length(clave_idempotencia) between 8 and 200),
  intento_actual smallint not null default 0 check (intento_actual >= 0),
  intentos_maximos smallint not null default 5 check (intentos_maximos between 1 and 20),
  proximo_intento_en timestamptz not null default now(),
  fecha_limite timestamptz,
  limite_dinero numeric(18,6) check (limite_dinero is null or limite_dinero >= 0),
  moneda text not null default 'USD' check (moneda ~ '^[A-Z]{3}$'),
  limite_tokens bigint check (limite_tokens is null or limite_tokens >= 0),
  limite_segundos integer check (limite_segundos is null or limite_segundos >= 0),
  avance jsonb not null default '{}'::jsonb check (jsonb_typeof(avance) = 'object'),
  motivo_detencion text,
  correlacion_id uuid not null default gen_random_uuid(),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  iniciado_en timestamptz,
  terminado_en timestamptz,
  unique (id, departamento_id),
  unique (departamento_id, clave_idempotencia),
  foreign key (repositorio_id, departamento_id)
    references quantumcore.repositorios(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict,
  foreign key (agente_asignado_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  foreign key (nodo_asignado_id, departamento_id)
    references quantumcore.nodos(id, departamento_id) on delete restrict,
  check (fecha_limite is null or fecha_limite > creado_en),
  check (terminado_en is null or estado in ('completado', 'fallido', 'cancelado', 'vencido'))
);

create table quantumcore.reservas (
  id uuid primary key default gen_random_uuid(),
  trabajo_id uuid not null,
  departamento_id uuid not null,
  agente_id uuid,
  nodo_id uuid,
  huella_token text not null check (huella_token ~ '^[a-f0-9]{64}$'),
  estado text not null default 'activa'
    check (estado in ('activa', 'suspendida', 'consumida', 'liberada', 'vencida', 'revocada')),
  reservada_en timestamptz not null default now(),
  actividad_en timestamptz not null default now(),
  vence_en timestamptz not null,
  liberada_en timestamptz,
  motivo_liberacion text,
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  foreign key (nodo_id, departamento_id)
    references quantumcore.nodos(id, departamento_id) on delete restrict,
  check (num_nonnulls(agente_id, nodo_id) >= 1),
  check (vence_en > reservada_en),
  check (
    (estado in ('activa', 'suspendida') and liberada_en is null)
    or (estado in ('consumida', 'liberada', 'vencida', 'revocada') and liberada_en is not null)
  )
);

create table quantumcore.entregas (
  id uuid primary key default gen_random_uuid(),
  trabajo_id uuid not null,
  departamento_id uuid not null,
  reserva_id uuid references quantumcore.reservas(id) on delete restrict,
  agente_id uuid,
  nodo_id uuid,
  version integer not null default 1 check (version > 0),
  resumen text not null check (length(resumen) between 1 and 20000),
  evidencias jsonb not null default '[]'::jsonb check (jsonb_typeof(evidencias) = 'array'),
  resultado jsonb not null default '{}'::jsonb check (jsonb_typeof(resultado) = 'object'),
  estado text not null default 'presentada'
    check (estado in ('presentada', 'aceptada', 'rechazada', 'reemplazada')),
  creado_en timestamptz not null default now(),
  validado_en timestamptz,
  unique (trabajo_id, version),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  foreign key (nodo_id, departamento_id)
    references quantumcore.nodos(id, departamento_id) on delete restrict,
  check (num_nonnulls(agente_id, nodo_id) >= 1)
);

create table quantumcore.dependencias_trabajo (
  trabajo_id uuid not null,
  depende_de_trabajo_id uuid not null,
  departamento_id uuid not null,
  tipo text not null default 'bloqueante' check (tipo in ('bloqueante', 'informativa')),
  creado_en timestamptz not null default now(),
  primary key (trabajo_id, depende_de_trabajo_id),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (depende_de_trabajo_id)
    references quantumcore.trabajos(id) on delete restrict,
  check (trabajo_id <> depende_de_trabajo_id)
);

create table quantumcore.proveedores (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  referencia_credencial_id uuid references quantumcore.referencias_credenciales(id) on delete restrict,
  codigo text not null unique check (codigo ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  nombre text not null check (length(nombre) between 1 and 200),
  tipo text not null check (tipo in ('ia', 'nube', 'repositorio', 'base_datos', 'mensajeria', 'otro')),
  capacidades text[] not null default '{}',
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'saludable', 'degradado', 'pausado', 'revocado')),
  prioridad_salud smallint not null default 50 check (prioridad_salud between 0 and 100),
  ultima_verificacion_en timestamptz,
  detalle_salud jsonb not null default '{}'::jsonb check (jsonb_typeof(detalle_salud) = 'object'),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table quantumcore.politicas_enrutamiento (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  proveedor_id uuid not null references quantumcore.proveedores(id) on delete restrict,
  capacidad text not null check (capacidad ~ '^[a-z0-9]+(?:[._-][a-z0-9]+)*$'),
  tipo_trabajo text not null default '*' check (length(tipo_trabajo) between 1 and 120),
  modelo text,
  prioridad smallint not null default 50 check (prioridad between 0 and 100),
  costo_maximo numeric(18,6) check (costo_maximo is null or costo_maximo >= 0),
  restricciones jsonb not null default '{}'::jsonb check (jsonb_typeof(restricciones) = 'object'),
  estado text not null default 'activa' check (estado in ('activa', 'pausada', 'retirada')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table quantumcore.limites_gasto (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  trabajo_id uuid,
  sesion_id uuid,
  proveedor_id uuid references quantumcore.proveedores(id) on delete restrict,
  ambito text not null check (ambito in ('trabajo', 'sesion', 'departamento', 'proveedor')),
  moneda text not null default 'USD' check (moneda ~ '^[A-Z]{3}$'),
  maximo_dinero numeric(18,6) check (maximo_dinero is null or maximo_dinero >= 0),
  maximo_tokens bigint check (maximo_tokens is null or maximo_tokens >= 0),
  maximo_segundos integer check (maximo_segundos is null or maximo_segundos >= 0),
  periodo text not null default 'dia' check (periodo in ('trabajo', 'sesion', 'dia', 'mes')),
  vigente_desde timestamptz not null default now(),
  vigente_hasta timestamptz,
  estado text not null default 'activo' check (estado in ('activo', 'pausado', 'retirado')),
  creado_en timestamptz not null default now(),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict,
  check (
    (ambito = 'trabajo' and trabajo_id is not null)
    or (ambito = 'sesion' and sesion_id is not null)
    or (ambito = 'departamento' and trabajo_id is null and sesion_id is null and proveedor_id is null)
    or (ambito = 'proveedor' and proveedor_id is not null)
  ),
  check (num_nonnulls(maximo_dinero, maximo_tokens, maximo_segundos) >= 1),
  check (vigente_hasta is null or vigente_hasta > vigente_desde)
);

create table quantumcore.aprobaciones (
  id uuid primary key default gen_random_uuid(),
  trabajo_id uuid not null,
  departamento_id uuid not null,
  solicitante_agente_id uuid not null,
  aprobador_agente_id uuid,
  accion text not null
    check (accion in ('integrar_rama_principal', 'cambiar_proteccion_rama', 'desplegar', 'revertir_despliegue',
                      'migracion_destructiva', 'escritura_masiva', 'ampliar_capacidad', 'conectar_repositorio',
                      'superar_limite_gasto', 'gestionar_credencial', 'corregir_memoria', 'promover_restringido',
                      'publicar_contrato_incompatible', 'comunicacion_externa')),
  recurso_tipo text not null check (length(recurso_tipo) between 1 and 120),
  recurso_id text not null check (length(recurso_id) between 1 and 500),
  huella_contenido text not null check (huella_contenido ~ '^[a-f0-9]{64}$'),
  costo_maximo numeric(18,6) check (costo_maximo is null or costo_maximo >= 0),
  moneda text not null default 'USD' check (moneda ~ '^[A-Z]{3}$'),
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'aprobada', 'rechazada', 'denegada_por_vencimiento', 'cancelada')),
  solicitada_en timestamptz not null default now(),
  vence_en timestamptz not null default (now() + interval '72 hours'),
  resuelta_en timestamptz,
  motivo text,
  correlacion_id uuid not null default gen_random_uuid(),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (solicitante_agente_id, departamento_id)
    references quantumcore.agentes(id, departamento_id) on delete restrict,
  foreign key (aprobador_agente_id)
    references quantumcore.agentes(id) on delete restrict,
  check (vence_en > solicitada_en),
  check (
    (estado = 'pendiente' and resuelta_en is null and aprobador_agente_id is null)
    or (estado <> 'pendiente' and resuelta_en is not null)
  )
);

create table quantumcore.efectos_externos (
  id uuid primary key default gen_random_uuid(),
  trabajo_id uuid not null,
  departamento_id uuid not null,
  aprobacion_id uuid references quantumcore.aprobaciones(id) on delete restrict,
  proveedor_id uuid references quantumcore.proveedores(id) on delete restrict,
  accion text not null check (length(accion) between 1 and 120),
  recurso_tipo text not null check (length(recurso_tipo) between 1 and 120),
  recurso_id text not null check (length(recurso_id) between 1 and 500),
  huella_contenido text not null check (huella_contenido ~ '^[a-f0-9]{64}$'),
  clave_idempotencia text not null check (length(clave_idempotencia) between 8 and 200),
  clasificacion_reintento text not null
    check (clasificacion_reintento in ('idempotente_nativo', 'idempotente_por_clave',
                                       'requiere_compensacion', 'no_reintentable')),
  requiere_aprobacion boolean not null default false,
  costo_estimado numeric(18,6) not null default 0 check (costo_estimado >= 0),
  moneda text not null default 'USD' check (moneda ~ '^[A-Z]{3}$'),
  estado text not null default 'preparado'
    check (estado in ('preparado', 'autorizado', 'en_ejecucion', 'reconciliando',
                      'completado', 'fallido', 'detenido', 'compensado')),
  intentos smallint not null default 0 check (intentos >= 0),
  identificador_externo text,
  solicitud jsonb not null default '{}'::jsonb check (jsonb_typeof(solicitud) = 'object'),
  evidencia jsonb not null default '[]'::jsonb check (jsonb_typeof(evidencia) = 'array'),
  ultimo_error text,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  ejecutado_en timestamptz,
  unique (departamento_id, clave_idempotencia),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  check (not requiere_aprobacion or aprobacion_id is not null)
);

create table quantumcore.costos (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  trabajo_id uuid,
  sesion_id uuid,
  efecto_externo_id uuid references quantumcore.efectos_externos(id) on delete restrict,
  proveedor_id uuid references quantumcore.proveedores(id) on delete restrict,
  modelo text,
  moneda text not null default 'USD' check (moneda ~ '^[A-Z]{3}$'),
  importe numeric(18,6) not null default 0 check (importe >= 0),
  tokens_entrada bigint not null default 0 check (tokens_entrada >= 0),
  tokens_salida bigint not null default 0 check (tokens_salida >= 0),
  segundos integer not null default 0 check (segundos >= 0),
  clave_idempotencia text not null check (length(clave_idempotencia) between 8 and 200),
  detalle jsonb not null default '{}'::jsonb check (jsonb_typeof(detalle) = 'object'),
  ocurrido_en timestamptz not null default now(),
  registrado_en timestamptz not null default now(),
  unique (departamento_id, clave_idempotencia),
  foreign key (trabajo_id, departamento_id)
    references quantumcore.trabajos(id, departamento_id) on delete restrict,
  foreign key (sesion_id, departamento_id)
    references quantumcore.sesiones(id, departamento_id) on delete restrict,
  check (num_nonnulls(trabajo_id, sesion_id, efecto_externo_id) >= 1)
);

create table quantumcore.eventos (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null,
  departamento_id uuid not null references quantumcore.departamentos(id) on delete restrict,
  tipo text not null
    check (tipo in ('objetivo.creado', 'trabajo.creado', 'trabajo.reservado', 'avance.publicado',
                    'trabajo.completado', 'trabajo.fallido', 'memoria.promovida', 'aprobacion.resuelta')),
  version_esquema text not null default '1.0' check (version_esquema = '1.0'),
  productor text not null check (length(productor) between 1 and 200),
  secuencia_productor bigint not null default nextval('quantumcore.secuencia_eventos') check (secuencia_productor > 0),
  fecha_ocurrencia timestamptz not null,
  fecha_registro timestamptz not null default now(),
  correlacion_id uuid not null,
  causacion_id uuid,
  traza_id uuid not null,
  entidad_tipo text not null check (length(entidad_tipo) between 1 and 120),
  entidad_id text not null check (length(entidad_id) between 1 and 500),
  origen_tipo text not null check (origen_tipo in ('quantumcore', 'departamento', 'nodo')),
  origen_id uuid not null,
  destino_tipo text not null check (destino_tipo in ('quantumcore', 'departamento', 'nodo')),
  destino_id uuid not null,
  clave_idempotencia text not null check (length(clave_idempotencia) between 8 and 200),
  carga_de_datos jsonb not null check (jsonb_typeof(carga_de_datos) = 'object'),
  clasificacion_confianza text not null default 'agente_no_verificado'
    check (clasificacion_confianza in ('externo_no_confiable', 'agente_no_verificado',
                                       'departamental_validado', 'global_aprobado')),
  clasificacion_sensibilidad text not null default 'interno'
    check (clasificacion_sensibilidad in ('publico', 'interno', 'confidencial', 'restringido')),
  intento smallint not null default 1 check (intento > 0),
  unique (departamento_id, evento_id),
  unique (departamento_id, clave_idempotencia),
  unique (productor, secuencia_productor),
  unique (id, departamento_id)
);

create table quantumcore.eventos_salida (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null,
  departamento_id uuid not null,
  destino_tipo text not null check (destino_tipo in ('departamento', 'nodo')),
  destino_id uuid not null,
  cursor bigint generated always as identity,
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'reservado', 'confirmado', 'agotado')),
  intentos smallint not null default 0 check (intentos >= 0),
  proximo_intento_en timestamptz not null default now(),
  huella_reserva text check (huella_reserva is null or huella_reserva ~ '^[a-f0-9]{64}$'),
  reserva_vence_en timestamptz,
  ultimo_error text,
  creado_en timestamptz not null default now(),
  confirmado_en timestamptz,
  unique (evento_id, destino_tipo, destino_id),
  unique (cursor),
  foreign key (evento_id, departamento_id)
    references quantumcore.eventos(id, departamento_id) on delete restrict
);

create table quantumcore.eventos_entrada (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null,
  departamento_id uuid not null,
  origen_tipo text not null check (origen_tipo in ('departamento', 'nodo')),
  origen_id uuid not null,
  cursor_origen text not null check (length(cursor_origen) between 1 and 200),
  estado text not null default 'pendiente'
    check (estado in ('pendiente', 'procesando', 'procesado', 'fallido')),
  recepciones integer not null default 1 check (recepciones > 0),
  intentos_proceso smallint not null default 0 check (intentos_proceso >= 0),
  proximo_intento_en timestamptz not null default now(),
  recibido_en timestamptz not null default now(),
  ultima_recepcion_en timestamptz not null default now(),
  procesado_en timestamptz,
  ultimo_error text,
  unique (departamento_id, evento_id),
  unique (departamento_id, origen_tipo, origen_id, cursor_origen),
  foreign key (evento_id, departamento_id)
    references quantumcore.eventos(id, departamento_id) on delete restrict
);

create table quantumcore.eventos_fallidos (
  id uuid primary key default gen_random_uuid(),
  evento_id uuid not null,
  departamento_id uuid not null,
  origen_bandeja text not null check (origen_bandeja in ('salida', 'entrada')),
  registro_bandeja_id uuid not null,
  intentos smallint not null check (intentos > 0),
  error_codigo text not null check (length(error_codigo) between 1 and 120),
  error_detalle text not null check (length(error_detalle) between 1 and 10000),
  evidencia jsonb not null default '[]'::jsonb check (jsonb_typeof(evidencia) = 'array'),
  estado text not null default 'cuarentena'
    check (estado in ('cuarentena', 'reproduccion_solicitada', 'resuelto', 'descartado')),
  fallido_en timestamptz not null default now(),
  resuelto_en timestamptz,
  unique (origen_bandeja, registro_bandeja_id),
  foreign key (evento_id, departamento_id)
    references quantumcore.eventos(id, departamento_id) on delete restrict
);

create unique index reservas_trabajo_activa_idx
  on quantumcore.reservas (trabajo_id)
  where estado in ('activa', 'suspendida');
create index trabajos_disponibles_idx
  on quantumcore.trabajos (departamento_id, prioridad desc, proximo_intento_en, creado_en)
  where estado = 'pendiente';
create index trabajos_objetivo_idx on quantumcore.trabajos (objetivo_id);
create index trabajos_repositorio_idx on quantumcore.trabajos (repositorio_id) where repositorio_id is not null;
create index reservas_vence_idx on quantumcore.reservas (vence_en) where estado = 'activa';
create index entregas_departamento_fecha_idx on quantumcore.entregas (departamento_id, creado_en desc);
create index dependencias_inversa_idx on quantumcore.dependencias_trabajo (depende_de_trabajo_id);
create index proveedores_departamento_estado_idx on quantumcore.proveedores (departamento_id, estado);
create index politicas_ruta_idx on quantumcore.politicas_enrutamiento
  (capacidad, departamento_id, estado, prioridad desc);
create unique index politicas_ruta_unica_idx on quantumcore.politicas_enrutamiento
  (coalesce(departamento_id, '00000000-0000-0000-0000-000000000000'::uuid),
   proveedor_id, capacidad, tipo_trabajo, coalesce(modelo, ''));
create index limites_gasto_activos_idx on quantumcore.limites_gasto
  (departamento_id, ambito, vigente_desde, vigente_hasta) where estado = 'activo';
create index aprobaciones_pendientes_idx on quantumcore.aprobaciones (vence_en) where estado = 'pendiente';
create index efectos_pendientes_idx on quantumcore.efectos_externos
  (departamento_id, estado, creado_en) where estado in ('preparado', 'autorizado', 'reconciliando');
create index costos_departamento_fecha_idx on quantumcore.costos (departamento_id, ocurrido_en desc);
create index costos_trabajo_fecha_idx on quantumcore.costos (trabajo_id, ocurrido_en desc) where trabajo_id is not null;
create index costos_proveedor_fecha_idx on quantumcore.costos (proveedor_id, ocurrido_en desc) where proveedor_id is not null;
create index eventos_entidad_idx on quantumcore.eventos (entidad_tipo, entidad_id, fecha_registro);
create index eventos_correlacion_idx on quantumcore.eventos (correlacion_id, fecha_registro);
create index eventos_salida_pendientes_idx on quantumcore.eventos_salida
  (proximo_intento_en, cursor) where estado = 'pendiente';
create index eventos_entrada_pendientes_idx on quantumcore.eventos_entrada
  (proximo_intento_en, recibido_en) where estado in ('pendiente', 'fallido');

create trigger objetivos_actualizados before update on quantumcore.objetivos
for each row execute function quantumcore.fijar_actualizado_en();
create trigger trabajos_actualizados before update on quantumcore.trabajos
for each row execute function quantumcore.fijar_actualizado_en();
create trigger proveedores_actualizados before update on quantumcore.proveedores
for each row execute function quantumcore.fijar_actualizado_en();
create trigger politicas_enrutamiento_actualizadas before update on quantumcore.politicas_enrutamiento
for each row execute function quantumcore.fijar_actualizado_en();
create trigger efectos_externos_actualizados before update on quantumcore.efectos_externos
for each row execute function quantumcore.fijar_actualizado_en();

create or replace function quantumcore.registrar_evento_interno(
  p_departamento_id uuid,
  p_tipo text,
  p_productor text,
  p_entidad_tipo text,
  p_entidad_id text,
  p_destino_tipo text,
  p_destino_id uuid,
  p_clave_idempotencia text,
  p_carga jsonb,
  p_correlacion_id uuid,
  p_causacion_id uuid default null
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_id uuid := gen_random_uuid();
begin
  insert into quantumcore.eventos (
    id, evento_id, departamento_id, tipo, productor, fecha_ocurrencia,
    correlacion_id, causacion_id, traza_id, entidad_tipo, entidad_id,
    origen_tipo, origen_id, destino_tipo, destino_id, clave_idempotencia,
    carga_de_datos, clasificacion_confianza
  ) values (
    v_id, v_id, p_departamento_id, p_tipo, p_productor, now(),
    p_correlacion_id, p_causacion_id, p_correlacion_id, p_entidad_tipo, p_entidad_id,
    'quantumcore', (select id from quantumcore.configuracion_instancia where clave = 'principal'),
    p_destino_tipo, p_destino_id, p_clave_idempotencia, p_carga, 'global_aprobado'
  );

  if p_destino_tipo in ('departamento', 'nodo') then
    insert into quantumcore.eventos_salida
      (evento_id, departamento_id, destino_tipo, destino_id)
    values (v_id, p_departamento_id, p_destino_tipo, p_destino_id);
  end if;
  return v_id;
end;
$$;

create or replace function quantumcore.crear_trabajo(
  p_objetivo_id uuid,
  p_departamento_id uuid,
  p_repositorio_id uuid,
  p_titulo text,
  p_instruccion_control jsonb,
  p_criterios jsonb,
  p_perfil_ejecucion text,
  p_alcance jsonb,
  p_clave_idempotencia text,
  p_prioridad integer default 50
)
returns quantumcore.trabajos
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_trabajo quantumcore.trabajos;
begin
  insert into quantumcore.trabajos (
    objetivo_id, departamento_id, repositorio_id, titulo, instruccion_control,
    criterios_aceptacion, perfil_ejecucion, alcance, clave_idempotencia, prioridad
  ) values (
    p_objetivo_id, p_departamento_id, p_repositorio_id, p_titulo, p_instruccion_control,
    p_criterios, p_perfil_ejecucion, p_alcance, p_clave_idempotencia, p_prioridad
  )
  on conflict (departamento_id, clave_idempotencia) do update
    set clave_idempotencia = excluded.clave_idempotencia
  returning * into v_trabajo;

  if not exists (
    select 1 from quantumcore.eventos
    where departamento_id = p_departamento_id
      and clave_idempotencia = 'trabajo-creado:' || p_clave_idempotencia
  ) then
    perform quantumcore.registrar_evento_interno(
      p_departamento_id, 'trabajo.creado', 'quantumcore', 'trabajo', v_trabajo.id::text,
      'departamento', p_departamento_id, 'trabajo-creado:' || p_clave_idempotencia,
      jsonb_build_object('trabajo_id', v_trabajo.id, 'objetivo_id', p_objetivo_id),
      v_trabajo.correlacion_id
    );
  end if;
  return v_trabajo;
end;
$$;

create or replace function quantumcore.reclamar_trabajo(
  p_departamento_id uuid,
  p_repositorio_id uuid,
  p_agente_id uuid,
  p_nodo_id uuid,
  p_huella_token text,
  p_duracion interval default interval '5 minutes'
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
  if p_huella_token !~ '^[a-f0-9]{64}$' or p_duracion <= interval '0 seconds' or p_duracion > interval '15 minutes' then
    raise exception using errcode = '22023', message = 'reserva invalida';
  end if;

  if p_agente_id is not null and not exists (
    select 1 from quantumcore.agentes
    where id = p_agente_id and departamento_id = p_departamento_id and estado = 'activo'
  ) then
    insert into quantumcore.auditoria (departamento_id, actor_codigo, accion, recurso_tipo, resultado, detalle)
    values (p_departamento_id, coalesce(p_agente_id::text, 'sin-agente'), 'reclamar_trabajo', 'trabajo',
            'rechazado', jsonb_build_object('motivo', 'agente_fuera_de_alcance_o_revocado'));
    return null;
  end if;

  if p_nodo_id is not null and not exists (
    select 1 from quantumcore.nodos n
    where n.id = p_nodo_id and n.departamento_id = p_departamento_id and n.estado = 'saludable'
      and exists (
        select 1 from quantumcore.capacidades c
        where c.nodo_id = n.id and c.departamento_id = p_departamento_id
          and c.estado = 'activo' and c.vigente_desde <= now()
          and (c.vigente_hasta is null or c.vigente_hasta > now())
      )
  ) then
    insert into quantumcore.auditoria (departamento_id, actor_codigo, accion, recurso_tipo, recurso_id, resultado, detalle)
    values (p_departamento_id, coalesce(p_nodo_id::text, 'sin-nodo'), 'reclamar_trabajo', 'nodo',
            p_nodo_id::text, 'rechazado', jsonb_build_object('motivo', 'nodo_fuera_de_alcance_revocado_o_sin_capacidad'));
    return null;
  end if;

  select t.* into v_trabajo
  from quantumcore.trabajos t
  where t.departamento_id = p_departamento_id
    and (p_repositorio_id is null or t.repositorio_id = p_repositorio_id)
    and t.estado = 'pendiente'
    and t.proximo_intento_en <= now()
    and (t.fecha_limite is null or t.fecha_limite > now())
    and t.intento_actual < t.intentos_maximos
    and not exists (
      select 1
      from quantumcore.dependencias_trabajo d
      join quantumcore.trabajos bloqueante on bloqueante.id = d.depende_de_trabajo_id
      where d.trabajo_id = t.id and d.tipo = 'bloqueante' and bloqueante.estado <> 'completado'
    )
  order by t.prioridad desc, t.creado_en, t.id
  limit 1
  for update of t skip locked;

  if v_trabajo.id is null then return null; end if;

  update quantumcore.trabajos
  set estado = 'reservado', agente_asignado_id = p_agente_id, nodo_asignado_id = p_nodo_id,
      intento_actual = intento_actual + 1, iniciado_en = coalesce(iniciado_en, now())
  where id = v_trabajo.id
  returning * into v_trabajo;

  insert into quantumcore.reservas
    (trabajo_id, departamento_id, agente_id, nodo_id, huella_token, vence_en)
  values (v_trabajo.id, p_departamento_id, p_agente_id, p_nodo_id, p_huella_token, now() + p_duracion);

  v_actor := coalesce('nodo:' || p_nodo_id::text, 'agente:' || p_agente_id::text);
  perform quantumcore.registrar_evento_interno(
    p_departamento_id, 'trabajo.reservado', v_actor, 'trabajo', v_trabajo.id::text,
    'departamento', p_departamento_id,
    'trabajo-reservado:' || v_trabajo.id::text || ':' || v_trabajo.intento_actual::text,
    jsonb_build_object('trabajo_id', v_trabajo.id, 'intento', v_trabajo.intento_actual),
    v_trabajo.correlacion_id
  );
  return v_trabajo;
end;
$$;

create or replace function quantumcore.renovar_reserva(
  p_trabajo_id uuid,
  p_huella_token text,
  p_duracion interval default interval '5 minutes'
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  update quantumcore.reservas r
  set actividad_en = now(), vence_en = now() + p_duracion
  from quantumcore.trabajos t
  where r.trabajo_id = p_trabajo_id and r.huella_token = p_huella_token
    and r.estado = 'activa' and r.vence_en > now()
    and t.id = r.trabajo_id and t.estado in ('reservado', 'en_ejecucion', 'en_revision')
    and (r.nodo_id is null or exists (
      select 1 from quantumcore.nodos n where n.id = r.nodo_id and n.estado = 'saludable'
    ));
  return found;
end;
$$;

create or replace function quantumcore.publicar_avance(
  p_trabajo_id uuid,
  p_huella_token text,
  p_avance jsonb
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_trabajo quantumcore.trabajos;
begin
  select t.* into v_trabajo
  from quantumcore.trabajos t
  join quantumcore.reservas r on r.trabajo_id = t.id
  where t.id = p_trabajo_id and r.huella_token = p_huella_token
    and r.estado = 'activa' and r.vence_en > now()
  for update of t, r;
  if v_trabajo.id is null then return false; end if;

  update quantumcore.trabajos set estado = 'en_ejecucion', avance = p_avance where id = p_trabajo_id;
  update quantumcore.reservas set actividad_en = now() where trabajo_id = p_trabajo_id and estado = 'activa';
  perform quantumcore.registrar_evento_interno(
    v_trabajo.departamento_id, 'avance.publicado', 'quantumcore', 'trabajo', p_trabajo_id::text,
    'departamento', v_trabajo.departamento_id,
    'avance:' || p_trabajo_id::text || ':' || encode(extensions.digest(p_avance::text, 'sha256'), 'hex'),
    jsonb_build_object('trabajo_id', p_trabajo_id, 'avance', p_avance), v_trabajo.correlacion_id
  );
  return true;
end;
$$;

create or replace function quantumcore.completar_trabajo(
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
declare
  v_departamento_id uuid;
  v_correlacion_id uuid;
  v_reserva_id uuid;
  v_agente_id uuid;
  v_nodo_id uuid;
  v_entrega_id uuid;
begin
  select t.departamento_id, t.correlacion_id, r.id, r.agente_id, r.nodo_id
  into v_departamento_id, v_correlacion_id, v_reserva_id, v_agente_id, v_nodo_id
  from quantumcore.trabajos t
  join quantumcore.reservas r on r.trabajo_id = t.id
  where t.id = p_trabajo_id and r.huella_token = p_huella_token
    and r.estado = 'activa' and r.vence_en > now()
  for update of t, r;
  if v_departamento_id is null then return null; end if;

  insert into quantumcore.entregas
    (trabajo_id, departamento_id, reserva_id, agente_id, nodo_id, resumen, evidencias, resultado, estado)
  values (p_trabajo_id, v_departamento_id, v_reserva_id, v_agente_id,
          v_nodo_id, p_resumen, p_evidencias, p_resultado, 'aceptada')
  returning id into v_entrega_id;

  update quantumcore.reservas
  set estado = 'consumida', liberada_en = now(), motivo_liberacion = 'trabajo_completado'
  where id = v_reserva_id;
  update quantumcore.trabajos set estado = 'completado', terminado_en = now() where id = p_trabajo_id;
  perform quantumcore.registrar_evento_interno(
    v_departamento_id, 'trabajo.completado', 'quantumcore', 'trabajo', p_trabajo_id::text,
    'departamento', v_departamento_id, 'trabajo-completado:' || p_trabajo_id::text,
    jsonb_build_object('trabajo_id', p_trabajo_id, 'entrega_id', v_entrega_id), v_correlacion_id
  );
  return v_entrega_id;
end;
$$;

create or replace function quantumcore.ingresar_evento(
  p_evento_id uuid,
  p_departamento_id uuid,
  p_tipo text,
  p_productor text,
  p_secuencia bigint,
  p_ocurrido_en timestamptz,
  p_correlacion_id uuid,
  p_causacion_id uuid,
  p_traza_id uuid,
  p_entidad_tipo text,
  p_entidad_id text,
  p_origen_tipo text,
  p_origen_id uuid,
  p_cursor_origen text,
  p_clave_idempotencia text,
  p_carga jsonb,
  p_confianza text,
  p_sensibilidad text
)
returns table(evento_interno_id uuid, duplicado boolean, recepciones integer)
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_evento_id uuid;
begin
  select e.id into v_evento_id
  from quantumcore.eventos e
  where e.departamento_id = p_departamento_id
    and (e.evento_id = p_evento_id or e.clave_idempotencia = p_clave_idempotencia);

  if v_evento_id is not null then
    update quantumcore.eventos_entrada
    set recepciones = quantumcore.eventos_entrada.recepciones + 1, ultima_recepcion_en = now()
    where departamento_id = p_departamento_id and evento_id = v_evento_id;
    return query select v_evento_id, true, ee.recepciones
      from quantumcore.eventos_entrada ee
      where ee.departamento_id = p_departamento_id and ee.evento_id = v_evento_id;
    return;
  end if;

  insert into quantumcore.eventos (
    evento_id, departamento_id, tipo, productor, secuencia_productor, fecha_ocurrencia,
    correlacion_id, causacion_id, traza_id, entidad_tipo, entidad_id, origen_tipo, origen_id,
    destino_tipo, destino_id, clave_idempotencia, carga_de_datos,
    clasificacion_confianza, clasificacion_sensibilidad
  ) values (
    p_evento_id, p_departamento_id, p_tipo, p_productor, p_secuencia, p_ocurrido_en,
    p_correlacion_id, p_causacion_id, p_traza_id, p_entidad_tipo, p_entidad_id,
    p_origen_tipo, p_origen_id, 'quantumcore',
    (select id from quantumcore.configuracion_instancia where clave = 'principal'),
    p_clave_idempotencia, p_carga, p_confianza, p_sensibilidad
  ) returning id into v_evento_id;

  insert into quantumcore.eventos_entrada
    (evento_id, departamento_id, origen_tipo, origen_id, cursor_origen)
  values (v_evento_id, p_departamento_id, p_origen_tipo, p_origen_id, p_cursor_origen);
  return query select v_evento_id, false, 1;
end;
$$;

create or replace function quantumcore.reclamar_eventos_salida(
  p_departamento_id uuid,
  p_destino_tipo text,
  p_destino_id uuid,
  p_huella_reserva text,
  p_limite integer default 50
)
returns setof quantumcore.eventos_salida
language plpgsql
security invoker
set search_path = ''
as $$
begin
  return query
  with candidatos as (
    select s.id
    from quantumcore.eventos_salida s
    where s.departamento_id = p_departamento_id and s.destino_tipo = p_destino_tipo
      and s.destino_id = p_destino_id and s.estado = 'pendiente'
      and s.proximo_intento_en <= now()
    order by s.cursor
    limit least(greatest(p_limite, 1), 100)
    for update skip locked
  )
  update quantumcore.eventos_salida s
  set estado = 'reservado', intentos = s.intentos + 1,
      huella_reserva = p_huella_reserva, reserva_vence_en = now() + interval '60 seconds'
  from candidatos c where s.id = c.id
  returning s.*;
end;
$$;

create or replace function quantumcore.confirmar_evento_salida(p_id uuid, p_huella_reserva text)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  update quantumcore.eventos_salida
  set estado = 'confirmado', confirmado_en = now(), huella_reserva = null, reserva_vence_en = null
  where id = p_id and estado = 'reservado' and huella_reserva = p_huella_reserva;
  return found;
end;
$$;

create or replace function quantumcore.solicitar_aprobacion(
  p_trabajo_id uuid,
  p_solicitante_agente_id uuid,
  p_accion text,
  p_recurso_tipo text,
  p_recurso_id text,
  p_huella_contenido text,
  p_costo_maximo numeric default null
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_trabajo quantumcore.trabajos;
  v_id uuid;
begin
  select * into v_trabajo from quantumcore.trabajos where id = p_trabajo_id for update;
  if v_trabajo.id is null or v_trabajo.estado not in ('reservado', 'en_ejecucion', 'en_revision', 'fallido') then
    return null;
  end if;
  insert into quantumcore.aprobaciones (
    trabajo_id, departamento_id, solicitante_agente_id, accion, recurso_tipo,
    recurso_id, huella_contenido, costo_maximo, correlacion_id
  ) values (
    p_trabajo_id, v_trabajo.departamento_id, p_solicitante_agente_id, p_accion,
    p_recurso_tipo, p_recurso_id, p_huella_contenido, p_costo_maximo, v_trabajo.correlacion_id
  ) returning id into v_id;
  update quantumcore.reservas set estado = 'suspendida', actividad_en = now()
    where trabajo_id = p_trabajo_id and estado = 'activa';
  update quantumcore.trabajos set estado = 'esperando_aprobacion' where id = p_trabajo_id;
  return v_id;
end;
$$;

create or replace function quantumcore.resolver_aprobacion(
  p_aprobacion_id uuid,
  p_aprobador_agente_id uuid,
  p_aprobar boolean,
  p_motivo text
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_aprobacion quantumcore.aprobaciones;
  v_estado text;
begin
  select * into v_aprobacion from quantumcore.aprobaciones
  where id = p_aprobacion_id and estado = 'pendiente' for update;
  if v_aprobacion.id is null then return false; end if;
  if not exists (
    select 1 from quantumcore.agentes
    where id = p_aprobador_agente_id and rol = 'administrador_global' and estado = 'activo'
  ) then
    insert into quantumcore.auditoria
      (departamento_id, actor_codigo, accion, recurso_tipo, recurso_id, resultado, detalle,
       correlacion_id)
    values (
      v_aprobacion.departamento_id, p_aprobador_agente_id::text, 'resolver_aprobacion',
      'aprobacion', p_aprobacion_id::text, 'rechazado',
      jsonb_build_object('motivo', 'aprobador_no_autorizado'), v_aprobacion.correlacion_id
    );
    return false;
  end if;
  if v_aprobacion.vence_en <= now() then v_estado := 'denegada_por_vencimiento';
  elsif p_aprobar then v_estado := 'aprobada'; else v_estado := 'rechazada'; end if;

  update quantumcore.aprobaciones
  set estado = v_estado, aprobador_agente_id = p_aprobador_agente_id,
      resuelta_en = now(), motivo = p_motivo
  where id = p_aprobacion_id;
  update quantumcore.reservas
  set estado = 'liberada', liberada_en = now(), motivo_liberacion = 'aprobacion_' || v_estado
  where trabajo_id = v_aprobacion.trabajo_id and estado = 'suspendida';
  update quantumcore.trabajos
  set estado = case when v_estado = 'aprobada' then 'pendiente'
                    when v_estado = 'denegada_por_vencimiento' then 'vencido' else 'cancelado' end,
      proximo_intento_en = now(),
      terminado_en = case when v_estado = 'aprobada' then null else now() end
  where id = v_aprobacion.trabajo_id;
  perform quantumcore.registrar_evento_interno(
    v_aprobacion.departamento_id, 'aprobacion.resuelta', 'quantumcore', 'aprobacion', p_aprobacion_id::text,
    'departamento', v_aprobacion.departamento_id, 'aprobacion-resuelta:' || p_aprobacion_id::text,
    jsonb_build_object('aprobacion_id', p_aprobacion_id, 'estado', v_estado), v_aprobacion.correlacion_id
  );
  return true;
end;
$$;

create or replace function quantumcore.excede_limite(
  p_departamento_id uuid,
  p_trabajo_id uuid,
  p_proveedor_id uuid,
  p_importe numeric,
  p_tokens bigint,
  p_segundos integer
)
returns boolean
language sql
stable
security invoker
set search_path = ''
as $$
  with limites as (
    select l.*,
      case l.periodo
        when 'dia' then date_trunc('day', now())
        when 'mes' then date_trunc('month', now())
        else l.vigente_desde
      end as desde
    from quantumcore.limites_gasto l
    where l.departamento_id = p_departamento_id and l.estado = 'activo'
      and l.vigente_desde <= now() and (l.vigente_hasta is null or l.vigente_hasta > now())
      and (l.ambito = 'departamento'
           or (l.ambito = 'trabajo' and l.trabajo_id = p_trabajo_id)
           or (l.ambito = 'proveedor' and l.proveedor_id = p_proveedor_id))
  ), consumos as (
    select l.id, l.maximo_dinero, l.maximo_tokens, l.maximo_segundos,
      coalesce(sum(c.importe), 0) as dinero,
      coalesce(sum(c.tokens_entrada + c.tokens_salida), 0) as tokens,
      coalesce(sum(c.segundos), 0) as segundos
    from limites l
    left join quantumcore.costos c on c.departamento_id = p_departamento_id
      and c.ocurrido_en >= l.desde
      and (l.ambito <> 'trabajo' or c.trabajo_id = p_trabajo_id)
      and (l.ambito <> 'proveedor' or c.proveedor_id = p_proveedor_id)
    group by l.id, l.maximo_dinero, l.maximo_tokens, l.maximo_segundos
  )
  select exists (
    select 1 from consumos
    where (maximo_dinero is not null and dinero + p_importe > maximo_dinero)
       or (maximo_tokens is not null and tokens + p_tokens > maximo_tokens)
       or (maximo_segundos is not null and segundos + p_segundos > maximo_segundos)
  ) or exists (
    select 1 from quantumcore.trabajos t where t.id = p_trabajo_id and (
      (t.limite_dinero is not null and
       (select coalesce(sum(c.importe), 0) from quantumcore.costos c where c.trabajo_id = t.id) + p_importe > t.limite_dinero)
      or (t.limite_tokens is not null and
       (select coalesce(sum(c.tokens_entrada + c.tokens_salida), 0) from quantumcore.costos c where c.trabajo_id = t.id) + p_tokens > t.limite_tokens)
      or (t.limite_segundos is not null and
       (select coalesce(sum(c.segundos), 0) from quantumcore.costos c where c.trabajo_id = t.id) + p_segundos > t.limite_segundos)
    )
  );
$$;

create or replace function quantumcore.autorizar_efecto(p_efecto_id uuid)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_efecto quantumcore.efectos_externos;
  v_aprobacion quantumcore.aprobaciones;
begin
  select * into v_efecto from quantumcore.efectos_externos where id = p_efecto_id for update;
  if v_efecto.id is null or v_efecto.estado <> 'preparado' then return false; end if;
  if exists (select 1 from quantumcore.trabajos where id = v_efecto.trabajo_id and estado in ('fallido','cancelado','vencido')) then
    update quantumcore.efectos_externos set estado = 'detenido', ultimo_error = 'trabajo_no_ejecutable' where id = p_efecto_id;
    return false;
  end if;
  if quantumcore.excede_limite(v_efecto.departamento_id, v_efecto.trabajo_id,
                               v_efecto.proveedor_id, v_efecto.costo_estimado, 0, 0) then
    update quantumcore.efectos_externos set estado = 'detenido', ultimo_error = 'tope_excedido' where id = p_efecto_id;
    update quantumcore.trabajos set estado = 'fallido', motivo_detencion = 'tope_excedido', terminado_en = now()
      where id = v_efecto.trabajo_id;
    return false;
  end if;
  if v_efecto.requiere_aprobacion then
    select * into v_aprobacion from quantumcore.aprobaciones where id = v_efecto.aprobacion_id;
    if v_aprobacion.estado <> 'aprobada' or v_aprobacion.vence_en <= now()
       or v_aprobacion.accion <> v_efecto.accion
       or v_aprobacion.recurso_tipo <> v_efecto.recurso_tipo
       or v_aprobacion.recurso_id <> v_efecto.recurso_id
       or v_aprobacion.huella_contenido <> v_efecto.huella_contenido
       or (v_aprobacion.costo_maximo is not null and v_efecto.costo_estimado > v_aprobacion.costo_maximo) then
      update quantumcore.efectos_externos set estado = 'detenido', ultimo_error = 'aprobacion_invalida_o_no_coincidente'
      where id = p_efecto_id;
      return false;
    end if;
  end if;
  update quantumcore.efectos_externos set estado = 'autorizado' where id = p_efecto_id;
  return true;
end;
$$;

create or replace function quantumcore.registrar_resultado_ambiguo(
  p_efecto_id uuid, p_error text, p_evidencia jsonb
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  update quantumcore.efectos_externos
  set estado = 'reconciliando', ultimo_error = p_error,
      evidencia = evidencia || p_evidencia, intentos = intentos + 1
  where id = p_efecto_id and estado in ('autorizado', 'en_ejecucion');
  return found;
end;
$$;

create or replace function quantumcore.resolver_reconciliacion_efecto(
  p_efecto_id uuid, p_existe_externamente boolean, p_identificador text, p_evidencia jsonb
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  update quantumcore.efectos_externos
  set estado = case when p_existe_externamente then 'completado' else 'autorizado' end,
      identificador_externo = p_identificador, evidencia = evidencia || p_evidencia,
      ejecutado_en = case when p_existe_externamente then now() else ejecutado_en end,
      ultimo_error = null
  where id = p_efecto_id and estado = 'reconciliando'
    and jsonb_array_length(p_evidencia) > 0;
  return found;
end;
$$;

create or replace function quantumcore.registrar_costo(
  p_departamento_id uuid,
  p_trabajo_id uuid,
  p_sesion_id uuid,
  p_efecto_id uuid,
  p_proveedor_id uuid,
  p_modelo text,
  p_importe numeric,
  p_tokens_entrada bigint,
  p_tokens_salida bigint,
  p_segundos integer,
  p_clave_idempotencia text,
  p_detalle jsonb
)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_insertado boolean;
begin
  insert into quantumcore.costos (
    departamento_id, trabajo_id, sesion_id, efecto_externo_id, proveedor_id, modelo,
    importe, tokens_entrada, tokens_salida, segundos, clave_idempotencia, detalle
  ) values (
    p_departamento_id, p_trabajo_id, p_sesion_id, p_efecto_id, p_proveedor_id, p_modelo,
    p_importe, p_tokens_entrada, p_tokens_salida, p_segundos, p_clave_idempotencia, p_detalle
  ) on conflict (departamento_id, clave_idempotencia) do nothing;
  v_insertado := found;
  if v_insertado and p_trabajo_id is not null and quantumcore.excede_limite(
      p_departamento_id, p_trabajo_id, p_proveedor_id, 0, 0, 0) then
    update quantumcore.trabajos set estado = 'fallido', motivo_detencion = 'tope_excedido', terminado_en = now()
      where id = p_trabajo_id and estado not in ('completado','cancelado','vencido');
    update quantumcore.efectos_externos set estado = 'detenido', ultimo_error = 'tope_excedido'
      where trabajo_id = p_trabajo_id and estado in ('preparado','autorizado');
  end if;
  return v_insertado;
end;
$$;

create or replace function quantumcore.seleccionar_proveedor(
  p_departamento_id uuid, p_capacidad text, p_tipo_trabajo text, p_costo_estimado numeric
)
returns table(proveedor_id uuid, politica_id uuid, modelo text)
language sql
stable
security invoker
set search_path = ''
as $$
  select p.id, r.id, r.modelo
  from quantumcore.politicas_enrutamiento r
  join quantumcore.proveedores p on p.id = r.proveedor_id
  left join quantumcore.referencias_credenciales c on c.id = p.referencia_credencial_id
  where r.estado = 'activa' and r.capacidad = p_capacidad
    and r.tipo_trabajo in (p_tipo_trabajo, '*')
    and (r.departamento_id = p_departamento_id or r.departamento_id is null)
    and p.estado = 'saludable'
    and (p.departamento_id is null or p.departamento_id = p_departamento_id)
    and (r.costo_maximo is null or p_costo_estimado <= r.costo_maximo)
    and (p.referencia_credencial_id is null or
         (c.estado = 'activa' and (c.vence_en is null or c.vence_en > now())))
  order by (r.departamento_id is not null) desc, r.prioridad desc, p.prioridad_salud desc, p.codigo
  limit 1;
$$;

create or replace function quantumcore.procesar_ciclo_fondo()
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_reservas integer := 0;
  v_trabajos integer := 0;
  v_aprobaciones integer := 0;
  v_nodos integer := 0;
  v_eventos integer := 0;
begin
  with vencidas as (
    update quantumcore.reservas
    set estado = 'vencida', liberada_en = now(), motivo_liberacion = 'actividad_vencida'
    where estado = 'activa' and vence_en <= now()
    returning trabajo_id
  ) select count(*) into v_reservas from vencidas;

  with reintentados as (
    update quantumcore.trabajos t
    set estado = case when t.intento_actual < t.intentos_maximos then 'pendiente' else 'fallido' end,
        proximo_intento_en = now() + case least(t.intento_actual, 5)
          when 1 then interval '1 minute' when 2 then interval '2 minutes'
          when 3 then interval '4 minutes' when 4 then interval '8 minutes'
          else interval '16 minutes' end,
        motivo_detencion = case when t.intento_actual >= t.intentos_maximos then 'intentos_agotados' end,
        terminado_en = case when t.intento_actual >= t.intentos_maximos then now() end
    where t.estado in ('reservado','en_ejecucion','en_revision')
      and not exists (select 1 from quantumcore.reservas r where r.trabajo_id = t.id and r.estado = 'activa')
    returning id
  ) select count(*) into v_trabajos from reintentados;

  with expiradas as (
    update quantumcore.aprobaciones
    set estado = 'denegada_por_vencimiento', resuelta_en = now(), motivo = 'silencio_no_aprueba'
    where estado = 'pendiente' and vence_en <= now()
    returning trabajo_id
  ), liberar as (
    update quantumcore.reservas r set estado = 'liberada', liberada_en = now(), motivo_liberacion = 'aprobacion_vencida'
    where r.estado = 'suspendida' and r.trabajo_id in (select trabajo_id from expiradas)
    returning r.trabajo_id
  ), vencer_trabajos as (
    update quantumcore.trabajos t set estado = 'vencido', motivo_detencion = 'aprobacion_vencida', terminado_en = now()
    where t.id in (select trabajo_id from expiradas) returning t.id
  ) select count(*) into v_aprobaciones from vencer_trabajos;

  with revocadas as (
    update quantumcore.reservas r
    set estado = 'revocada', liberada_en = now(), motivo_liberacion = 'nodo_revocado'
    from quantumcore.nodos n
    where r.nodo_id = n.id and n.estado = 'revocado' and r.estado in ('activa','suspendida')
    returning r.trabajo_id
  ), recuperar as (
    update quantumcore.trabajos t set estado = 'pendiente', proximo_intento_en = now(),
      agente_asignado_id = null, nodo_asignado_id = null
    where t.id in (select trabajo_id from revocadas)
      and t.estado not in ('completado','fallido','cancelado','vencido')
    returning t.id
  ) select count(*) into v_nodos from recuperar;

  update quantumcore.eventos_salida
  set estado = case when intentos >= 5 then 'agotado' else 'pendiente' end,
      proximo_intento_en = now() + case least(intentos, 5)
        when 1 then interval '1 minute' when 2 then interval '2 minutes'
        when 3 then interval '4 minutes' when 4 then interval '8 minutes'
        else interval '16 minutes' end,
      huella_reserva = null, reserva_vence_en = null,
      ultimo_error = coalesce(ultimo_error, 'reserva_de_envio_vencida')
  where estado = 'reservado' and reserva_vence_en <= now();

  insert into quantumcore.eventos_fallidos
    (evento_id, departamento_id, origen_bandeja, registro_bandeja_id, intentos, error_codigo, error_detalle)
  select s.evento_id, s.departamento_id, 'salida', s.id, s.intentos,
         'intentos_agotados', coalesce(s.ultimo_error, 'entrega agotada')
  from quantumcore.eventos_salida s
  where s.estado = 'agotado'
  on conflict (origen_bandeja, registro_bandeja_id) do nothing;
  get diagnostics v_eventos = row_count;

  return jsonb_build_object(
    'reservas_vencidas', v_reservas, 'trabajos_recuperados_o_fallidos', v_trabajos,
    'aprobaciones_vencidas', v_aprobaciones, 'trabajos_de_nodos_revocados', v_nodos,
    'eventos_en_cuarentena', v_eventos, 'procesado_en', now()
  );
end;
$$;

revoke all on function quantumcore.registrar_evento_interno(uuid,text,text,text,text,text,uuid,text,jsonb,uuid,uuid) from public, anon, authenticated;
revoke all on function quantumcore.crear_trabajo(uuid,uuid,uuid,text,jsonb,jsonb,text,jsonb,text,integer) from public, anon, authenticated;
revoke all on function quantumcore.reclamar_trabajo(uuid,uuid,uuid,uuid,text,interval) from public, anon, authenticated;
revoke all on function quantumcore.renovar_reserva(uuid,text,interval) from public, anon, authenticated;
revoke all on function quantumcore.publicar_avance(uuid,text,jsonb) from public, anon, authenticated;
revoke all on function quantumcore.completar_trabajo(uuid,text,text,jsonb,jsonb) from public, anon, authenticated;
revoke all on function quantumcore.ingresar_evento(uuid,uuid,text,text,bigint,timestamptz,uuid,uuid,uuid,text,text,text,uuid,text,text,jsonb,text,text) from public, anon, authenticated;
revoke all on function quantumcore.reclamar_eventos_salida(uuid,text,uuid,text,integer) from public, anon, authenticated;
revoke all on function quantumcore.confirmar_evento_salida(uuid,text) from public, anon, authenticated;
revoke all on function quantumcore.solicitar_aprobacion(uuid,uuid,text,text,text,text,numeric) from public, anon, authenticated;
revoke all on function quantumcore.resolver_aprobacion(uuid,uuid,boolean,text) from public, anon, authenticated;
revoke all on function quantumcore.excede_limite(uuid,uuid,uuid,numeric,bigint,integer) from public, anon, authenticated;
revoke all on function quantumcore.autorizar_efecto(uuid) from public, anon, authenticated;
revoke all on function quantumcore.registrar_resultado_ambiguo(uuid,text,jsonb) from public, anon, authenticated;
revoke all on function quantumcore.resolver_reconciliacion_efecto(uuid,boolean,text,jsonb) from public, anon, authenticated;
revoke all on function quantumcore.registrar_costo(uuid,uuid,uuid,uuid,uuid,text,numeric,bigint,bigint,integer,text,jsonb) from public, anon, authenticated;
revoke all on function quantumcore.seleccionar_proveedor(uuid,text,text,numeric) from public, anon, authenticated;
revoke all on function quantumcore.procesar_ciclo_fondo() from public, anon, authenticated;

grant execute on function quantumcore.registrar_evento_interno(uuid,text,text,text,text,text,uuid,text,jsonb,uuid,uuid) to service_role;
grant execute on function quantumcore.crear_trabajo(uuid,uuid,uuid,text,jsonb,jsonb,text,jsonb,text,integer) to service_role;
grant execute on function quantumcore.reclamar_trabajo(uuid,uuid,uuid,uuid,text,interval) to service_role;
grant execute on function quantumcore.renovar_reserva(uuid,text,interval) to service_role;
grant execute on function quantumcore.publicar_avance(uuid,text,jsonb) to service_role;
grant execute on function quantumcore.completar_trabajo(uuid,text,text,jsonb,jsonb) to service_role;
grant execute on function quantumcore.ingresar_evento(uuid,uuid,text,text,bigint,timestamptz,uuid,uuid,uuid,text,text,text,uuid,text,text,jsonb,text,text) to service_role;
grant execute on function quantumcore.reclamar_eventos_salida(uuid,text,uuid,text,integer) to service_role;
grant execute on function quantumcore.confirmar_evento_salida(uuid,text) to service_role;
grant execute on function quantumcore.solicitar_aprobacion(uuid,uuid,text,text,text,text,numeric) to service_role;
grant execute on function quantumcore.resolver_aprobacion(uuid,uuid,boolean,text) to service_role;
grant execute on function quantumcore.autorizar_efecto(uuid) to service_role;
grant execute on function quantumcore.registrar_resultado_ambiguo(uuid,text,jsonb) to service_role;
grant execute on function quantumcore.resolver_reconciliacion_efecto(uuid,boolean,text,jsonb) to service_role;
grant execute on function quantumcore.registrar_costo(uuid,uuid,uuid,uuid,uuid,text,numeric,bigint,bigint,integer,text,jsonb) to service_role;
grant execute on function quantumcore.seleccionar_proveedor(uuid,text,text,numeric) to service_role;
grant execute on function quantumcore.procesar_ciclo_fondo() to service_role;

do $$
declare t text;
begin
  foreach t in array array[
    'objetivos','trabajos','reservas','entregas','dependencias_trabajo','eventos','eventos_salida',
    'eventos_entrada','eventos_fallidos','aprobaciones','efectos_externos','limites_gasto',
    'costos','proveedores','politicas_enrutamiento'
  ] loop
    execute format('alter table quantumcore.%I enable row level security', t);
    execute format('alter table quantumcore.%I force row level security', t);
  end loop;
end;
$$;

create policy objetivos_lectura_por_ambito on quantumcore.objetivos for select to authenticated
using (case when departamento_id is null then (select quantumcore.es_administrador_global())
            else (select quantumcore.tiene_acceso_departamento(departamento_id)) end);
create policy trabajos_lectura_por_ambito on quantumcore.trabajos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy reservas_lectura_por_ambito on quantumcore.reservas for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy entregas_lectura_por_ambito on quantumcore.entregas for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy dependencias_lectura_por_ambito on quantumcore.dependencias_trabajo for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy eventos_lectura_por_ambito on quantumcore.eventos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy eventos_salida_lectura_por_ambito on quantumcore.eventos_salida for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy eventos_entrada_lectura_por_ambito on quantumcore.eventos_entrada for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy eventos_fallidos_lectura_por_ambito on quantumcore.eventos_fallidos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy aprobaciones_lectura_por_ambito on quantumcore.aprobaciones for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy efectos_lectura_por_ambito on quantumcore.efectos_externos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy limites_lectura_por_ambito on quantumcore.limites_gasto for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy costos_lectura_por_ambito on quantumcore.costos for select to authenticated
using ((select quantumcore.tiene_acceso_departamento(departamento_id)));
create policy proveedores_lectura_por_ambito on quantumcore.proveedores for select to authenticated
using (case when departamento_id is null then true
            else (select quantumcore.tiene_acceso_departamento(departamento_id)) end);
create policy politicas_lectura_por_ambito on quantumcore.politicas_enrutamiento for select to authenticated
using (case when departamento_id is null then true
            else (select quantumcore.tiene_acceso_departamento(departamento_id)) end);

grant select on quantumcore.objetivos, quantumcore.trabajos, quantumcore.reservas,
  quantumcore.entregas, quantumcore.dependencias_trabajo, quantumcore.eventos,
  quantumcore.eventos_salida, quantumcore.eventos_entrada, quantumcore.eventos_fallidos,
  quantumcore.aprobaciones, quantumcore.efectos_externos, quantumcore.limites_gasto,
  quantumcore.costos, quantumcore.proveedores, quantumcore.politicas_enrutamiento to authenticated;
grant all on quantumcore.objetivos, quantumcore.trabajos, quantumcore.reservas,
  quantumcore.entregas, quantumcore.dependencias_trabajo, quantumcore.eventos,
  quantumcore.eventos_salida, quantumcore.eventos_entrada, quantumcore.eventos_fallidos,
  quantumcore.aprobaciones, quantumcore.efectos_externos, quantumcore.limites_gasto,
  quantumcore.costos, quantumcore.proveedores, quantumcore.politicas_enrutamiento to service_role;
grant usage, select on sequence quantumcore.secuencia_eventos to service_role;
grant usage, select on all sequences in schema quantumcore to service_role;

create view api_quantumcore.objetivos with (security_invoker = true) as
select id, departamento_id, repositorio_id, creador_agente_id, titulo, descripcion,
       resultado_esperado, prioridad, estado, correlacion_id, creado_en, actualizado_en, completado_en
from quantumcore.objetivos;
create view api_quantumcore.trabajos with (security_invoker = true) as
select id, objetivo_id, departamento_id, repositorio_id, sesion_id, agente_asignado_id,
       nodo_asignado_id, titulo, criterios_aceptacion, perfil_ejecucion, alcance, estado,
       prioridad, intento_actual, intentos_maximos, proximo_intento_en, fecha_limite,
       limite_dinero, moneda, limite_tokens, limite_segundos, avance, motivo_detencion,
       correlacion_id, creado_en, actualizado_en, iniciado_en, terminado_en
from quantumcore.trabajos;
create view api_quantumcore.reservas with (security_invoker = true) as
select id, trabajo_id, departamento_id, agente_id, nodo_id, estado, reservada_en,
       actividad_en, vence_en, liberada_en, motivo_liberacion from quantumcore.reservas;
create view api_quantumcore.entregas with (security_invoker = true) as
select id, trabajo_id, departamento_id, reserva_id, agente_id, nodo_id, version,
       resumen, evidencias, resultado, estado, creado_en, validado_en from quantumcore.entregas;
create view api_quantumcore.dependencias_trabajo with (security_invoker = true) as
select * from quantumcore.dependencias_trabajo;
create view api_quantumcore.eventos with (security_invoker = true) as
select id, evento_id, departamento_id, tipo, version_esquema, productor, secuencia_productor,
       fecha_ocurrencia, fecha_registro, correlacion_id, causacion_id, traza_id,
       entidad_tipo, entidad_id, origen_tipo, origen_id, destino_tipo, destino_id,
       clasificacion_confianza, clasificacion_sensibilidad, intento from quantumcore.eventos;
create view api_quantumcore.eventos_salida with (security_invoker = true) as
select id, evento_id, departamento_id, destino_tipo, destino_id, cursor, estado,
       intentos, proximo_intento_en, reserva_vence_en, ultimo_error, creado_en, confirmado_en
from quantumcore.eventos_salida;
create view api_quantumcore.eventos_entrada with (security_invoker = true) as
select * from quantumcore.eventos_entrada;
create view api_quantumcore.eventos_fallidos with (security_invoker = true) as
select * from quantumcore.eventos_fallidos;
create view api_quantumcore.aprobaciones with (security_invoker = true) as
select id, trabajo_id, departamento_id, solicitante_agente_id, aprobador_agente_id,
       accion, recurso_tipo, recurso_id, costo_maximo, moneda, estado, solicitada_en,
       vence_en, resuelta_en, motivo, correlacion_id from quantumcore.aprobaciones;
create view api_quantumcore.efectos_externos with (security_invoker = true) as
select id, trabajo_id, departamento_id, aprobacion_id, proveedor_id, accion, recurso_tipo,
       recurso_id, clave_idempotencia, clasificacion_reintento, requiere_aprobacion,
       costo_estimado, moneda, estado, intentos, identificador_externo, evidencia,
       ultimo_error, creado_en, actualizado_en, ejecutado_en from quantumcore.efectos_externos;
create view api_quantumcore.limites_gasto with (security_invoker = true) as
select * from quantumcore.limites_gasto;
create view api_quantumcore.costos with (security_invoker = true) as
select * from quantumcore.costos;
create view api_quantumcore.proveedores with (security_invoker = true) as
select id, departamento_id, codigo, nombre, tipo, capacidades, estado, prioridad_salud,
       ultima_verificacion_en, detalle_salud, creado_en, actualizado_en from quantumcore.proveedores;
create view api_quantumcore.politicas_enrutamiento with (security_invoker = true) as
select * from quantumcore.politicas_enrutamiento;

grant select on api_quantumcore.objetivos, api_quantumcore.trabajos, api_quantumcore.reservas,
  api_quantumcore.entregas, api_quantumcore.dependencias_trabajo, api_quantumcore.eventos,
  api_quantumcore.eventos_salida, api_quantumcore.eventos_entrada, api_quantumcore.eventos_fallidos,
  api_quantumcore.aprobaciones, api_quantumcore.efectos_externos, api_quantumcore.limites_gasto,
  api_quantumcore.costos, api_quantumcore.proveedores, api_quantumcore.politicas_enrutamiento
to authenticated, service_role;

select cron.schedule(
  'quantumcore-procesar-fondo',
  '* * * * *',
  'select quantumcore.procesar_ciclo_fondo()'
);

comment on function quantumcore.procesar_ciclo_fondo() is
  'Barrido durable cada 60 segundos: reservas, aprobaciones, revocaciones y bandejas';
comment on table quantumcore.efectos_externos is
  'Frontera durable de efectos: ninguna carga textual concede autoridad ni permite reintentos ciegos';
comment on table quantumcore.proveedores is
  'Registro de proveedores sin secretos; conserva únicamente referencias de credenciales';

commit;
