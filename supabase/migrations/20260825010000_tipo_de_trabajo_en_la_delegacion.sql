-- Tipo de trabajo en la delegación: qué worker agarra cada cosa.
--
-- `EjecutorDeAgente` reparte por `(departamento, tipo_trabajo)` y el CEO ya
-- registra varios adaptadores, pero ningún trabajo traía tipo: todos caían al
-- comodín. Con esto Dominus puede decir si algo es liviano —lo hace un modelo
-- por API, gratis— o pesado, y recién ahí el reparto sirve de algo.
--
-- La política decide, el modelo propone (§17.2): el tipo se valida contra una
-- lista cerrada acá adentro. Si viene cualquier otra cosa —o no viene— queda
-- `liviano`, que es el que menos autoridad y menos dinero consume. Un modelo
-- no puede escalarse a sí mismo pidiendo un tipo más caro.

-- El parámetro nuevo lleva default, así que la versión de cinco argumentos
-- quedaría ambigua. Se retiran primero, de afuera hacia adentro.
drop function if exists public.delegar_como_dominus(uuid,text,text,text,text);
drop function if exists api_quantumcore.delegar_como_dominus(uuid,text,text,text,text);
drop function if exists quantumcore.delegar_como_dominus(uuid,text,text,text,text);

create or replace function quantumcore.delegar_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text,
  p_tipo_trabajo         text default 'liviano'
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
  v_tipo        text;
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
      message = 'no hay administrador global activo con usuario';
  end if;

  -- La columna es `prefijo_rama_autorizado`. La migración 20260815030000
  -- quedó escrita con un nombre que nunca existió en el esquema: el archivo
  -- del repositorio y lo aplicado en producción habían divergido.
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

  -- Lista cerrada. Lo que no esté acá cae a `liviano`: ante la duda, el
  -- trabajo lo hace el worker más barato y falla barato.
  v_tipo := lower(coalesce(nullif(trim(p_tipo_trabajo), ''), 'liviano'));
  if v_tipo not in ('liviano', 'pesado', 'pruebas') then
    v_tipo := 'liviano';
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
  -- que se reusa el objetivo que ya está.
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
    -- Fuera del bloque `control` además de adentro: `EjecutorDeAgente` lo lee
    -- de la raíz de la instrucción para elegir adaptador, antes de mirar nada
    -- del contenido.
    'tipo_trabajo', v_tipo,
    'control', jsonb_build_object(
      'objetivo', p_titulo,
      'descripcion', p_descripcion,
      'resultado_esperado', p_resultado_esperado,
      'tipo_trabajo', v_tipo,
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
    'rama', v_instruccion->>'rama',
    'tipo_trabajo', v_tipo
  );
end;
$$;

create or replace function api_quantumcore.delegar_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text,
  p_tipo_trabajo         text default 'liviano'
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.delegar_como_dominus(
    p_departamento_destino, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia, p_tipo_trabajo
  );
$$;

-- PostgREST sólo alcanza `public`.
create or replace function public.delegar_como_dominus(
  p_departamento_destino uuid,
  p_titulo               text,
  p_descripcion          text,
  p_resultado_esperado   text,
  p_clave_idempotencia   text,
  p_tipo_trabajo         text default 'liviano'
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.delegar_como_dominus(
    p_departamento_destino, p_titulo, p_descripcion,
    p_resultado_esperado, p_clave_idempotencia, p_tipo_trabajo
  );
$$;

-- Escribe en el plano de control y elige identidad por su cuenta: sólo el
-- servidor la ejecuta.
revoke all on function quantumcore.delegar_como_dominus(uuid,text,text,text,text,text)
  from public, anon, authenticated;
revoke all on function api_quantumcore.delegar_como_dominus(uuid,text,text,text,text,text)
  from public, anon, authenticated;
revoke all on function public.delegar_como_dominus(uuid,text,text,text,text,text)
  from public, anon, authenticated;

grant execute on function quantumcore.delegar_como_dominus(uuid,text,text,text,text,text)
  to service_role;
grant execute on function api_quantumcore.delegar_como_dominus(uuid,text,text,text,text,text)
  to service_role;
grant execute on function public.delegar_como_dominus(uuid,text,text,text,text,text)
  to service_role;
