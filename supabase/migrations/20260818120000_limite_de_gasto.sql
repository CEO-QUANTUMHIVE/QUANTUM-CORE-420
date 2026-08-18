-- Techo de gasto: poder cargar un límite en `limites_gasto`.
--
-- `limites_gasto` y `excede_limite` existen desde la Fase 3, y
-- `registrar_costo` ya dispara `excede_limite` al registrar cada costo:
-- cuando el consumo supera el techo, el trabajo se frena con
-- `tope_excedido`. Pero no había forma de cargar un límite: la tabla estaba
-- vacía y nadie podía poblarla desde el panel ni desde el CEO.
--
-- Esta migración agrega la función de alta, con las mismas reglas de
-- coherencia que la tabla. El control en sí (`excede_limite`) ya estaba.
--
-- Ámbitos que se pueden registrar hoy: 'departamento', 'trabajo' y
-- 'proveedor' — son los que `excede_limite` mira de verdad. El ámbito
-- 'sesion' existe en la tabla pero `excede_limite` todavía no lo evalúa, así
-- que acá se rechaza con `sesion_no_soportado` en vez de dejar un límite que
-- no frena nada.

begin;

create or replace function quantumcore.registrar_limite_gasto(
  p_departamento_id uuid,
  p_ambito          text,
  p_maximo_dinero   numeric     default null,
  p_maximo_tokens   bigint      default null,
  p_maximo_segundos integer     default null,
  p_trabajo_id      uuid        default null,
  p_proveedor_id    uuid        default null,
  p_periodo         text        default 'dia',
  p_moneda          text        default 'USD',
  p_vigente_hasta   timestamptz default null
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_limite uuid;
begin
  if p_ambito not in ('trabajo', 'sesion', 'departamento', 'proveedor') then
    raise exception using errcode = '22023', message = 'ambito_invalido';
  end if;
  if p_periodo not in ('trabajo', 'sesion', 'dia', 'mes') then
    raise exception using errcode = '22023', message = 'periodo_invalido';
  end if;
  if num_nonnulls(p_maximo_dinero, p_maximo_tokens, p_maximo_segundos) < 1 then
    raise exception using errcode = '22023', message = 'sin_tope';
  end if;
  -- Coherencia del ámbito: la misma que exige la tabla.
  if p_ambito = 'trabajo' and p_trabajo_id is null then
    raise exception using errcode = '22023', message = 'falta_trabajo_id';
  end if;
  if p_ambito = 'sesion' then
    raise exception using errcode = '22023', message = 'sesion_no_soportado';
  end if;
  if p_ambito = 'proveedor' and p_proveedor_id is null then
    raise exception using errcode = '22023', message = 'falta_proveedor_id';
  end if;
  if p_ambito = 'departamento'
     and (p_trabajo_id is not null or p_proveedor_id is not null) then
    raise exception using errcode = '22023', message = 'ambito_departamento_sin_asociados';
  end if;

  insert into quantumcore.limites_gasto (
    departamento_id, trabajo_id, proveedor_id, ambito, moneda,
    maximo_dinero, maximo_tokens, maximo_segundos, periodo, vigente_hasta
  ) values (
    p_departamento_id, p_trabajo_id, p_proveedor_id, p_ambito, p_moneda,
    p_maximo_dinero, p_maximo_tokens, p_maximo_segundos, p_periodo, p_vigente_hasta
  )
  returning id into v_limite;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    p_departamento_id, null, 'panel',
    'registrar_limite_gasto', 'limite_gasto', v_limite::text, 'permitido',
    jsonb_build_object('ambito', p_ambito, 'periodo', p_periodo)
  );

  return v_limite;
end;
$$;

create or replace function api_quantumcore.registrar_limite_gasto(
  p_departamento_id uuid,
  p_ambito          text,
  p_maximo_dinero   numeric     default null,
  p_maximo_tokens   bigint      default null,
  p_maximo_segundos integer     default null,
  p_trabajo_id      uuid        default null,
  p_proveedor_id    uuid        default null,
  p_periodo         text        default 'dia',
  p_moneda          text        default 'USD',
  p_vigente_hasta   timestamptz default null
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.registrar_limite_gasto(
    p_departamento_id, p_ambito, p_maximo_dinero, p_maximo_tokens,
    p_maximo_segundos, p_trabajo_id, p_proveedor_id, p_periodo, p_moneda,
    p_vigente_hasta
  );
$$;

create or replace function public.registrar_limite_gasto(
  p_departamento_id uuid,
  p_ambito          text,
  p_maximo_dinero   numeric     default null,
  p_maximo_tokens   bigint      default null,
  p_maximo_segundos integer     default null,
  p_trabajo_id      uuid        default null,
  p_proveedor_id    uuid        default null,
  p_periodo         text        default 'dia',
  p_moneda          text        default 'USD',
  p_vigente_hasta   timestamptz default null
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.registrar_limite_gasto(
    p_departamento_id, p_ambito, p_maximo_dinero, p_maximo_tokens,
    p_maximo_segundos, p_trabajo_id, p_proveedor_id, p_periodo, p_moneda,
    p_vigente_hasta
  );
$$;

revoke all on function quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) from public, anon, authenticated;
revoke all on function api_quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) from public, anon, authenticated;
revoke all on function public.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) from public, anon, authenticated;

grant execute on function quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) to service_role;
grant execute on function api_quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) to service_role;
grant execute on function public.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) to service_role;

comment on function quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz) is
  'Alta de un techo de gasto por departamento, trabajo o proveedor. La enforcement la hace excede_limite, que registrar_costo ya dispara.';

commit;
