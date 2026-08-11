begin;

-- ── Puentes públicos de la Fase 5a ───────────────────────────────────────
-- PostgREST sólo expone el esquema `public`. Las funciones operativas viven
-- en `quantumcore` y su fachada en `api_quantumcore`; acá van los puentes
-- mínimos para que el panel pueda llamarlas, igual que los `nodo_*` de la
-- Fase 3.
-- ─────────────────────────────────────────────────────────────────────────

create or replace function public.crear_objetivo(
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
  select api_quantumcore.crear_objetivo(
    p_actor_usuario_id, p_departamento_id, p_titulo,
    p_descripcion, p_resultado_esperado, p_clave_idempotencia
  );
$$;

create or replace function public.delegar_a_ceo(
  p_actor_usuario_id     uuid,
  p_objetivo_id          uuid,
  p_departamento_destino uuid,
  p_instruccion          jsonb
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.delegar_a_ceo(
    p_actor_usuario_id, p_objetivo_id, p_departamento_destino, p_instruccion
  );
$$;

create or replace function public.registrar_resumen_promovido(
  p_actor_usuario_id           uuid,
  p_departamento_id            uuid,
  p_repositorio_id             uuid,
  p_titulo                     text,
  p_contenido                  text,
  p_origen_tipo                text,
  p_origen_id                  text,
  p_evidencia                  jsonb,
  p_clasificacion_confianza    text,
  p_clasificacion_sensibilidad text,
  p_ambito_lectura             text
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.registrar_resumen_promovido(
    p_actor_usuario_id, p_departamento_id, p_repositorio_id, p_titulo,
    p_contenido, p_origen_tipo, p_origen_id, p_evidencia,
    p_clasificacion_confianza, p_clasificacion_sensibilidad, p_ambito_lectura
  );
$$;

create or replace function public.registrar_departamento(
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
  select api_quantumcore.registrar_departamento(
    p_codigo, p_nombre, p_descripcion, p_repositorio_url,
    p_repositorio_identificador, p_prefijo_rama,
    p_instalacion_github_id, p_transporte
  );
$$;

-- Lectura de la vista. Una vista de `api_quantumcore` tampoco es alcanzable
-- desde PostgREST, así que se expone como función que devuelve jsonb.
create or replace function public.departamentos_conectados()
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select coalesce(jsonb_agg(to_jsonb(d)), '[]'::jsonb)
  from api_quantumcore.departamentos_conectados d;
$$;

-- Privilegios: todas reciben el actor por parámetro o escriben en el plano
-- de control, así que sólo el servidor las ejecuta.
revoke all on function public.crear_objetivo(uuid,uuid,text,text,text,text) from public, anon, authenticated;
revoke all on function public.delegar_a_ceo(uuid,uuid,uuid,jsonb) from public, anon, authenticated;
revoke all on function public.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) from public, anon, authenticated;
revoke all on function public.registrar_departamento(text,text,text,text,text,text,bigint,text) from public, anon, authenticated;
revoke all on function public.departamentos_conectados() from public, anon, authenticated;

grant execute on function public.crear_objetivo(uuid,uuid,text,text,text,text) to service_role;
grant execute on function public.delegar_a_ceo(uuid,uuid,uuid,jsonb) to service_role;
grant execute on function public.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) to service_role;
grant execute on function public.registrar_departamento(text,text,text,text,text,text,bigint,text) to service_role;
grant execute on function public.departamentos_conectados() to service_role;

commit;
