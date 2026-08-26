-- Cargar políticas de enrutamiento y marcar la salud de un proveedor.
--
-- `politicas_enrutamiento` existe desde la Fase 3 y `seleccionar_proveedor` la
-- consulta, pero nunca hubo forma de escribir una fila: la tabla estuvo vacía
-- todo este tiempo y el enrutador cayó siempre a la lista fija del código.
--
-- `registrar_proveedor` deja el proveedor en `pendiente`, y `seleccionar_proveedor`
-- exige `saludable`. Sin una forma de promoverlo, ninguna política podría
-- elegirse aunque estuviera cargada. Por eso van las dos funciones juntas.

create or replace function quantumcore.marcar_salud_de_proveedor(
  p_codigo   text,
  p_estado   text default 'saludable',
  p_detalle  text default ''
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_proveedor uuid;
begin
  if p_estado not in ('pendiente', 'saludable', 'degradado', 'pausado', 'revocado') then
    raise exception using errcode = '22023', message = 'estado_invalido';
  end if;

  update quantumcore.proveedores
     set estado = p_estado,
         ultima_verificacion_en = now(),
         detalle_salud = jsonb_set(
           coalesce(detalle_salud, '{}'::jsonb), '{verificacion}',
           to_jsonb(coalesce(p_detalle, ''))),
         actualizado_en = now()
   where codigo = p_codigo
  returning id into v_proveedor;

  if v_proveedor is null then
    raise exception using errcode = '42704', message = 'proveedor_desconocido';
  end if;

  return v_proveedor;
end;
$$;


create or replace function quantumcore.registrar_politica_enrutamiento(
  p_proveedor_codigo   text,
  p_capacidad          text,
  p_tipo_trabajo       text default '*',
  p_modelo             text default null,
  p_prioridad          integer default 50,
  p_costo_maximo       numeric default null,
  p_departamento_codigo text default null
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_proveedor    uuid;
  v_departamento uuid;
  v_politica     uuid;
begin
  select id into v_proveedor
  from quantumcore.proveedores where codigo = p_proveedor_codigo;
  if v_proveedor is null then
    raise exception using errcode = '42704',
      message = 'proveedor_desconocido: ' || coalesce(p_proveedor_codigo, '(nulo)');
  end if;

  -- Sin departamento la política es global: sirve a todos y pierde con
  -- cualquier política específica, porque `seleccionar_proveedor` ordena
  -- primero las que tienen departamento.
  if p_departamento_codigo is not null then
    select id into v_departamento
    from quantumcore.departamentos where codigo = p_departamento_codigo;
    if v_departamento is null then
      raise exception using errcode = '42704',
        message = 'departamento_desconocido: ' || p_departamento_codigo;
    end if;
  end if;

  -- El CHECK de `capacidad` no admite `'*'`: es un nombre, no un comodín. El
  -- comodín vive en `tipo_trabajo`, que sí lo acepta.
  if p_capacidad !~ '^[a-z0-9]+(?:[._-][a-z0-9]+)*$' then
    raise exception using errcode = '22023',
      message = 'capacidad_invalida: usá minúsculas, dígitos y guiones';
  end if;

  insert into quantumcore.politicas_enrutamiento (
    departamento_id, proveedor_id, capacidad, tipo_trabajo,
    modelo, prioridad, costo_maximo, estado
  ) values (
    v_departamento, v_proveedor, p_capacidad, coalesce(p_tipo_trabajo, '*'),
    p_modelo, coalesce(p_prioridad, 50), p_costo_maximo, 'activa'
  )
  on conflict (
    coalesce(departamento_id, '00000000-0000-0000-0000-000000000000'::uuid),
    proveedor_id, capacidad, tipo_trabajo, coalesce(modelo, '')
  ) do update
    set prioridad     = excluded.prioridad,
        costo_maximo  = excluded.costo_maximo,
        estado        = 'activa',
        actualizado_en = now()
  returning id into v_politica;

  return v_politica;
end;
$$;


-- ── Puentes: PostgREST sólo alcanza `public` ─────────────────────────────

create or replace function api_quantumcore.marcar_salud_de_proveedor(
  p_codigo text, p_estado text default 'saludable', p_detalle text default ''
) returns uuid language sql security invoker set search_path = '' as $$
  select quantumcore.marcar_salud_de_proveedor(p_codigo, p_estado, p_detalle);
$$;

create or replace function public.marcar_salud_de_proveedor(
  p_codigo text, p_estado text default 'saludable', p_detalle text default ''
) returns uuid language sql security invoker set search_path = '' as $$
  select api_quantumcore.marcar_salud_de_proveedor(p_codigo, p_estado, p_detalle);
$$;

create or replace function api_quantumcore.registrar_politica_enrutamiento(
  p_proveedor_codigo text, p_capacidad text, p_tipo_trabajo text default '*',
  p_modelo text default null, p_prioridad integer default 50,
  p_costo_maximo numeric default null, p_departamento_codigo text default null
) returns uuid language sql security invoker set search_path = '' as $$
  select quantumcore.registrar_politica_enrutamiento(
    p_proveedor_codigo, p_capacidad, p_tipo_trabajo, p_modelo,
    p_prioridad, p_costo_maximo, p_departamento_codigo);
$$;

create or replace function public.registrar_politica_enrutamiento(
  p_proveedor_codigo text, p_capacidad text, p_tipo_trabajo text default '*',
  p_modelo text default null, p_prioridad integer default 50,
  p_costo_maximo numeric default null, p_departamento_codigo text default null
) returns uuid language sql security invoker set search_path = '' as $$
  select api_quantumcore.registrar_politica_enrutamiento(
    p_proveedor_codigo, p_capacidad, p_tipo_trabajo, p_modelo,
    p_prioridad, p_costo_maximo, p_departamento_codigo);
$$;


-- Cambian el plano de control: sólo el servidor las ejecuta.
revoke all on function quantumcore.marcar_salud_de_proveedor(text,text,text)
  from public, anon, authenticated;
revoke all on function api_quantumcore.marcar_salud_de_proveedor(text,text,text)
  from public, anon, authenticated;
revoke all on function public.marcar_salud_de_proveedor(text,text,text)
  from public, anon, authenticated;
revoke all on function quantumcore.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text)
  from public, anon, authenticated;
revoke all on function api_quantumcore.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text)
  from public, anon, authenticated;
revoke all on function public.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text)
  from public, anon, authenticated;

grant execute on function quantumcore.marcar_salud_de_proveedor(text,text,text) to service_role;
grant execute on function api_quantumcore.marcar_salud_de_proveedor(text,text,text) to service_role;
grant execute on function public.marcar_salud_de_proveedor(text,text,text) to service_role;
grant execute on function quantumcore.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text) to service_role;
grant execute on function api_quantumcore.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text) to service_role;
grant execute on function public.registrar_politica_enrutamiento(text,text,text,text,integer,numeric,text) to service_role;
