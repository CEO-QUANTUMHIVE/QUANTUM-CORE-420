-- Un plan se desglosa en varias tareas, y cada una elige su worker.
--
-- El modelo de datos ya lo permitía: `objetivos` (1) → `trabajos` (N). Lo que
-- faltaba era la puerta. `delegar_como_dominus` crea un objetivo y un solo
-- trabajo, y `delegar_a_ceo` no sirve para varios porque arma su clave de
-- idempotencia como «delegacion:<objetivo>:<departamento>»: llamarlo dos
-- veces devuelve el mismo trabajo, no uno nuevo. Por eso acá se va directo a
-- `crear_trabajo` con una clave por tarea.
--
-- Cada tarea lleva su propio `tipo_trabajo`, así que un mismo plan puede
-- mandar lo liviano a un modelo gratis y lo pesado a uno capaz. Igual que
-- siempre: la política decide, el modelo propone (§17.2). El tipo se valida
-- contra la lista cerrada y lo que no esté cae a `liviano`.

create or replace function quantumcore.delegar_plan_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text,
  p_tareas               jsonb
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_usuario      uuid;
  v_agente       uuid;
  v_prefijo      text;
  v_repositorio  uuid;
  v_objetivo     uuid;
  v_tarea        jsonb;
  v_indice       integer := 0;
  v_titulo       text;
  v_tipo         text;
  v_ranura       text;
  v_instruccion  jsonb;
  v_trabajo      uuid;
  v_creados      jsonb := '[]'::jsonb;
begin
  if jsonb_typeof(p_tareas) <> 'array' or jsonb_array_length(p_tareas) = 0 then
    raise exception using errcode = '22023', message = 'plan_sin_tareas';
  end if;
  if jsonb_array_length(p_tareas) > 20 then
    raise exception using errcode = '22023', message = 'plan_demasiado_grande';
  end if;

  select a.id, a.usuario_id into v_agente, v_usuario
  from quantumcore.agentes a
  where a.rol = 'administrador_global'
    and a.estado = 'activo'
    and a.usuario_id is not null
  order by a.creado_en
  limit 1;

  if v_usuario is null then
    raise exception using errcode = '42501',
      message = 'no hay administrador global activo con usuario';
  end if;

  select r.id, r.prefijo_rama_autorizado into v_repositorio, v_prefijo
  from quantumcore.repositorios r
  where r.departamento_id = p_departamento_destino
    and r.estado = 'conectado'
  order by r.creado_en
  limit 1;

  if v_repositorio is null then
    raise exception using errcode = '42501',
      message = 'el departamento destino no tiene repositorio conectado';
  end if;

  v_objetivo := quantumcore.crear_objetivo(
    v_usuario, p_departamento_destino, p_titulo,
    p_descripcion, p_resultado_esperado, p_clave_idempotencia
  );

  -- Clave repetida: es el mismo plan pedido otra vez. Se reusa el objetivo
  -- y, más abajo, las claves por tarea devuelven los trabajos que ya están.
  if v_objetivo is null then
    select o.id into v_objetivo
    from quantumcore.objetivos o
    where o.creador_agente_id = v_agente
      and o.clave_idempotencia = p_clave_idempotencia;
  end if;

  if v_objetivo is null then
    raise exception using errcode = '42501', message = 'objetivo_no_disponible';
  end if;

  for v_tarea in select * from jsonb_array_elements(p_tareas)
  loop
    v_indice := v_indice + 1;

    v_titulo := left(trim(coalesce(v_tarea->>'titulo', '')), 300);
    if v_titulo = '' then
      v_titulo := p_titulo || ' — paso ' || v_indice::text;
    end if;

    v_tipo := lower(coalesce(nullif(trim(v_tarea->>'tipo_trabajo'), ''), 'liviano'));
    if v_tipo not in ('liviano', 'pesado', 'pruebas') then
      v_tipo := 'liviano';
    end if;

    -- Una rama por tarea: si compartieran rama se pisarían entre ellas.
    v_ranura := trim(both '-' from regexp_replace(lower(v_titulo), '[^a-z0-9]+', '-', 'g'));
    v_ranura := left(nullif(v_ranura, ''), 34);
    if v_ranura is null then
      v_ranura := 'paso';
    end if;
    v_ranura := v_ranura || '-' || v_indice::text;

    v_instruccion := jsonb_build_object(
      'accion', v_ranura,
      'rama', v_prefijo || v_ranura,
      'tipo_trabajo', v_tipo,
      'control', jsonb_build_object(
        'objetivo', v_titulo,
        'descripcion', coalesce(v_tarea->>'descripcion', ''),
        'resultado_esperado', coalesce(v_tarea->>'resultado_esperado', ''),
        'tipo_trabajo', v_tipo,
        'plan', p_titulo,
        'paso', v_indice,
        'de', jsonb_array_length(p_tareas),
        'permisos', jsonb_build_array('leer_repositorio', 'escribir_rama'),
        'herramientas', jsonb_build_array('git', 'pruebas')
      ),
      'contenido_no_confiable', '[]'::jsonb,
      'fuentes', '[]'::jsonb
    );

    select id into v_trabajo
    from quantumcore.crear_trabajo(
      v_objetivo, p_departamento_destino, v_repositorio,
      v_titulo, v_instruccion, '[]'::jsonb, 'dominus.delegacion@v1',
      '{}'::jsonb,
      -- Por tarea y por objetivo: repetir el plan devuelve estos mismos.
      'plan:' || v_objetivo::text || ':' || v_indice::text,
      80
    );

    v_creados := v_creados || jsonb_build_object(
      'paso', v_indice, 'trabajo_id', v_trabajo, 'titulo', v_titulo,
      'tipo_trabajo', v_tipo, 'rama', v_instruccion->>'rama'
    );
  end loop;

  update quantumcore.objetivos
  set estado = 'en_progreso', actualizado_en = now()
  where id = v_objetivo;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    p_departamento_destino, v_usuario, 'dominus',
    'delegar_plan', 'objetivo', v_objetivo::text, 'permitido',
    jsonb_build_object('tareas', jsonb_array_length(p_tareas),
                       'repositorio_id', v_repositorio)
  );

  return jsonb_build_object('objetivo_id', v_objetivo, 'tareas', v_creados);
end;
$$;


create or replace function api_quantumcore.delegar_plan_como_dominus(
  p_departamento_destino uuid, p_titulo text, p_descripcion text,
  p_resultado_esperado text, p_clave_idempotencia text, p_tareas jsonb
) returns jsonb language sql security invoker set search_path = '' as $$
  select quantumcore.delegar_plan_como_dominus(
    p_departamento_destino, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia, p_tareas);
$$;

create or replace function public.delegar_plan_como_dominus(
  p_departamento_destino uuid, p_titulo text, p_descripcion text,
  p_resultado_esperado text, p_clave_idempotencia text, p_tareas jsonb
) returns jsonb language sql security invoker set search_path = '' as $$
  select api_quantumcore.delegar_plan_como_dominus(
    p_departamento_destino, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia, p_tareas);
$$;

revoke all on function quantumcore.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb)
  from public, anon, authenticated;
revoke all on function api_quantumcore.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb)
  from public, anon, authenticated;
revoke all on function public.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb)
  from public, anon, authenticated;

grant execute on function quantumcore.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb) to service_role;
grant execute on function api_quantumcore.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb) to service_role;
grant execute on function public.delegar_plan_como_dominus(uuid,text,text,text,text,jsonb) to service_role;
