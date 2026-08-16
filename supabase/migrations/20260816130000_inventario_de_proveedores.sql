-- Inventario real de cuentas: la pestaña Conexiones deja de mostrar nombres
-- inventados en `page.tsx` y empieza a leer `quantumcore.proveedores`.
--
-- La sensación era «cada vez más descentralizado»: cuatro correos, dos Azure,
-- dos GCP, AWS, Oracle, Alibaba, siete bases, y ningún lugar que dijera qué
-- hay. `quantumcore.proveedores` existe desde la Fase 3 y estaba vacía. Esta
-- migración no crea una tabla nueva ni un sistema nuevo: le pone el mismo
-- camino de alta que ya tiene un departamento (`registrar_departamento`) a
-- una tabla que ya estaba diseñada para esto.
--
-- Alcance de hoy: inventariar y listar. El proveedor puede ser global
-- (`departamento_id` nulo, p. ej. una clave de Groq que cualquier CEO usa) o
-- de un departamento puntual. Todavía no decide solo con qué cerebro trabaja
-- cada agente -eso es `politicas_enrutamiento`, que sigue vacía y es el paso
-- siguiente, no este-. Hoy sólo dice la verdad de qué existe.

begin;

create or replace function quantumcore.registrar_proveedor(
  p_codigo         text,
  p_nombre         text,
  p_tipo           text,
  p_capacidades    text[],
  p_departamento_id uuid default null,
  p_notas          text default ''
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_proveedor uuid;
begin
  if p_codigo !~ '^[a-z0-9]+(?:-[a-z0-9]+)*$' then
    raise exception using errcode = '22023', message = 'codigo_invalido';
  end if;
  if p_tipo not in ('ia', 'nube', 'repositorio', 'base_datos', 'mensajeria', 'otro') then
    raise exception using errcode = '22023', message = 'tipo_invalido';
  end if;

  insert into quantumcore.proveedores (
    departamento_id, codigo, nombre, tipo, capacidades, estado, detalle_salud
  ) values (
    p_departamento_id, p_codigo, p_nombre, p_tipo, coalesce(p_capacidades, '{}'),
    'pendiente', jsonb_build_object('notas', coalesce(p_notas, ''))
  )
  on conflict (codigo) do update
    set nombre = excluded.nombre,
        tipo = excluded.tipo,
        capacidades = excluded.capacidades,
        departamento_id = excluded.departamento_id,
        detalle_salud = jsonb_set(quantumcore.proveedores.detalle_salud, '{notas}',
                                   to_jsonb(coalesce(p_notas, ''))),
        actualizado_en = now()
  returning id into v_proveedor;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    p_departamento_id, null, 'panel',
    'registrar_proveedor', 'proveedor', v_proveedor::text, 'permitido',
    jsonb_build_object('codigo', p_codigo, 'tipo', p_tipo)
  );

  return v_proveedor;
end;
$$;

create or replace function api_quantumcore.registrar_proveedor(
  p_codigo         text,
  p_nombre         text,
  p_tipo           text,
  p_capacidades    text[],
  p_departamento_id uuid default null,
  p_notas          text default ''
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.registrar_proveedor(
    p_codigo, p_nombre, p_tipo, p_capacidades, p_departamento_id, p_notas
  );
$$;

-- Vista: una fila por proveedor, con el nombre del departamento si es de uno
-- solo. `null` en `departamento_nombre` significa «disponible para todos».
create view api_quantumcore.proveedores_registrados
with (security_invoker = true)
as
select
  p.id             as proveedor_id,
  p.codigo         as codigo,
  p.nombre         as nombre,
  p.tipo           as tipo,
  p.capacidades    as capacidades,
  p.estado         as estado,
  p.departamento_id as departamento_id,
  d.nombre         as departamento_nombre,
  coalesce(p.detalle_salud->>'notas', '') as notas,
  p.creado_en      as creado_en
from quantumcore.proveedores p
left join quantumcore.departamentos d on d.id = p.departamento_id
order by p.tipo, p.nombre;

create or replace function public.registrar_proveedor(
  p_codigo         text,
  p_nombre         text,
  p_tipo           text,
  p_capacidades    text[],
  p_departamento_id uuid default null,
  p_notas          text default ''
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.registrar_proveedor(
    p_codigo, p_nombre, p_tipo, p_capacidades, p_departamento_id, p_notas
  );
$$;

create or replace function public.proveedores_registrados()
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select coalesce(jsonb_agg(to_jsonb(p)), '[]'::jsonb)
  from api_quantumcore.proveedores_registrados p;
$$;

revoke all on function quantumcore.registrar_proveedor(text,text,text,text[],uuid,text) from public, anon, authenticated;
revoke all on function api_quantumcore.registrar_proveedor(text,text,text,text[],uuid,text) from public, anon, authenticated;
revoke all on function public.registrar_proveedor(text,text,text,text[],uuid,text) from public, anon, authenticated;
revoke all on function public.proveedores_registrados() from public, anon, authenticated;

grant execute on function quantumcore.registrar_proveedor(text,text,text,text[],uuid,text) to service_role;
grant execute on function api_quantumcore.registrar_proveedor(text,text,text,text[],uuid,text) to service_role;
grant execute on function public.registrar_proveedor(text,text,text,text[],uuid,text) to service_role;
grant execute on function public.proveedores_registrados() to service_role;
grant select on api_quantumcore.proveedores_registrados to authenticated, service_role;

comment on function quantumcore.registrar_proveedor(text,text,text,text[],uuid,text) is
  'Alta o actualización de una cuenta/suscripción real en el inventario. Sin credenciales: sólo qué existe.';
comment on view api_quantumcore.proveedores_registrados is
  'Inventario de cuentas y suscripciones, una fila por proveedor, con su departamento si es exclusivo de uno.';

commit;
