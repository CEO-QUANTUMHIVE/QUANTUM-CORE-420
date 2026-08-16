begin;

-- ── Dominus delega desde el chat ─────────────────────────────────────────
-- Hasta acá delegar eran dos llamadas separadas —`crear_objetivo` y
-- `delegar_a_ceo`— y las dos pedían el `usuario_id` del actor. El chat del
-- panel no tiene sesión de usuario: entra por `PANEL_TOKEN`, no por Supabase
-- Auth. Pasarle un `usuario_id` desde el navegador sería confiar en el
-- cliente para decidir quién actúa.
--
-- Esta función resuelve el actor adentro de la base —el administrador global
-- activo, que es Dominus— y hace las dos operaciones en una transacción. El
-- panel no elige identidad ni permisos: sólo trae el texto.
--
-- También arma la instrucción de control. Es a propósito: la rama, los
-- permisos y las herramientas son la frontera de §17.2 y no pueden salir de
-- lo que proponga un modelo. El modelo aporta el «qué»; el «hasta dónde» lo
-- pone acá la base, a partir del prefijo de rama autorizado del repositorio.
-- ─────────────────────────────────────────────────────────────────────────

create or replace function quantumcore.delegar_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_usuario     uuid;
  v_agente      uuid;
  v_prefijo     text;
  v_ranura      text;
  v_objetivo    uuid;
  v_trabajo     uuid;
  v_instruccion jsonb;
begin
  -- Dominus: el administrador global activo que tiene usuario detrás.
  select a.id, a.usuario_id into v_agente, v_usuario
  from quantumcore.agentes a
  where a.rol = 'administrador_global'
    and a.estado = 'activo'
    and a.usuario_id is not null
  order by a.creado_en
  limit 1;

  if v_usuario is null then
    raise exception using errcode = '42501',
      message = 'no_hay_administrador_global_con_usuario';
  end if;

  -- El prefijo sale del repositorio conectado, no de quien pide la
  -- delegación. `delegar_a_ceo` vuelve a resolver el repositorio y falla si
  -- no hay ninguno; acá sólo necesitamos el prefijo para nombrar la rama.
  select r.prefijo_rama_autorizado into v_prefijo
  from quantumcore.repositorios r
  where r.departamento_id = p_departamento_destino
    and r.estado = 'conectado'
  order by r.creado_en
  limit 1;

  if v_prefijo is null then
    raise exception using errcode = '42501',
      message = 'el departamento destino no tiene repositorio conectado';
  end if;

  -- Nombre de rama derivado del título: sólo letras, números y guiones.
  v_ranura := trim(both '-' from regexp_replace(lower(p_titulo), '[^a-z0-9]+', '-', 'g'));
  v_ranura := left(nullif(v_ranura, ''), 40);
  if v_ranura is null then
    v_ranura := 'trabajo';
  end if;

  v_objetivo := quantumcore.crear_objetivo(
    v_usuario, p_departamento_destino, p_titulo,
    p_descripcion, p_resultado_esperado, p_clave_idempotencia
  );

  -- `crear_objetivo` devuelve null cuando la clave de idempotencia ya
  -- existía. No es un error: es la misma delegación pedida dos veces, así
  -- que se reusa el objetivo que ya está. El agente creador es el mismo que
  -- resolvimos arriba, porque un administrador global no tiene departamento
  -- y `crear_objetivo` lo elige por rol.
  if v_objetivo is null then
    select o.id into v_objetivo
    from quantumcore.objetivos o
    where o.creador_agente_id = v_agente
      and o.clave_idempotencia = p_clave_idempotencia;
  end if;

  if v_objetivo is null then
    raise exception using errcode = '42501', message = 'objetivo_no_disponible';
  end if;

  v_instruccion := jsonb_build_object(
    'accion', v_ranura,
    'rama', v_prefijo || v_ranura,
    'control', jsonb_build_object(
      'objetivo', p_titulo,
      'descripcion', p_descripcion,
      'resultado_esperado', p_resultado_esperado,
      'permisos', jsonb_build_array('leer_repositorio', 'escribir_rama'),
      'herramientas', jsonb_build_array('git', 'pruebas')
    ),
    'contenido_no_confiable', '[]'::jsonb,
    'fuentes', '[]'::jsonb
  );

  v_trabajo := quantumcore.delegar_a_ceo(
    v_usuario, v_objetivo, p_departamento_destino, v_instruccion
  );

  return jsonb_build_object(
    'objetivo_id', v_objetivo,
    'trabajo_id', v_trabajo,
    'rama', v_instruccion->>'rama'
  );
end;
$$;

create or replace function api_quantumcore.delegar_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.delegar_como_dominus(
    p_departamento_destino, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia
  );
$$;

-- PostgREST sólo alcanza `public`.
create or replace function public.delegar_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.delegar_como_dominus(
    p_departamento_destino, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia
  );
$$;

-- Escribe en el plano de control y elige identidad por su cuenta: sólo el
-- servidor la ejecuta.
revoke all on function quantumcore.delegar_como_dominus(uuid,text,text,text,text)
  from public, anon, authenticated;
revoke all on function api_quantumcore.delegar_como_dominus(uuid,text,text,text,text)
  from public, anon, authenticated;
revoke all on function public.delegar_como_dominus(uuid,text,text,text,text)
  from public, anon, authenticated;

grant execute on function quantumcore.delegar_como_dominus(uuid,text,text,text,text) to service_role;
grant execute on function api_quantumcore.delegar_como_dominus(uuid,text,text,text,text) to service_role;
grant execute on function public.delegar_como_dominus(uuid,text,text,text,text) to service_role;

commit;
