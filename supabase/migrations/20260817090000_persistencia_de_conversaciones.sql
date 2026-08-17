-- Que recargar el panel no borre la charla con Dominus.
--
-- La tabla `sesiones` (Fase 2) parece la candidata obvia y no lo es: está
-- hecha para una sesión de trabajo de un agente sobre un repositorio y una
-- rama —exige `repositorio_id`, `agente_id`, `rama`, `version_repositorio`—,
-- no para una conversación de chat con Dominus, que ni siquiera está atada a
-- un solo repositorio. Forzarla ahí adentro hubiera sido la misma clase de
-- error que esta noche se corrigió en la pestaña Conexiones: dos conceptos
-- distintos compartiendo una tabla que no les queda.
--
-- Una conversación por alcance —un departamento, o «todos»— con sus turnos
-- en un array jsonb, en la misma línea que ya usa `sesiones.avances` para su
-- propio registro ordenado.

begin;

create table quantumcore.conversaciones (
  id uuid primary key default gen_random_uuid(),
  departamento_id uuid references quantumcore.departamentos(id) on delete restrict,
  turnos jsonb not null default '[]'::jsonb check (jsonb_typeof(turnos) = 'array'),
  creada_en timestamptz not null default now(),
  actualizada_en timestamptz not null default now()
);

-- Una conversación abierta por alcance. `departamento_id` nulo es la
-- conversación de «todos». `unique nulls not distinct` trata los nulos como
-- iguales entre sí para el propósito del índice —si no, Postgres deja crear
-- infinitas filas con `departamento_id = null`—.
create unique index conversaciones_alcance_unico_idx
  on quantumcore.conversaciones (departamento_id) nulls not distinct;

create index conversaciones_departamento_idx on quantumcore.conversaciones (departamento_id);

alter table quantumcore.conversaciones enable row level security;

create or replace function quantumcore.turnos_de_conversacion(
  p_departamento_id uuid
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select coalesce(c.turnos, '[]'::jsonb)
  from quantumcore.conversaciones c
  where c.departamento_id is not distinct from p_departamento_id;
$$;

create or replace function quantumcore.agregar_turno(
  p_departamento_id uuid,
  p_turno jsonb
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_turnos jsonb;
begin
  if jsonb_typeof(p_turno) <> 'object' then
    raise exception using errcode = '22023', message = 'turno_invalido';
  end if;

  insert into quantumcore.conversaciones (departamento_id, turnos)
  values (p_departamento_id, jsonb_build_array(p_turno))
  on conflict (departamento_id) do update
    set turnos = quantumcore.conversaciones.turnos || jsonb_build_array(p_turno),
        actualizada_en = now()
  returning turnos into v_turnos;

  return v_turnos;
end;
$$;

create or replace function quantumcore.limpiar_conversacion(
  p_departamento_id uuid
)
returns boolean
language sql
security invoker
set search_path = ''
as $$
  update quantumcore.conversaciones
  set turnos = '[]'::jsonb, actualizada_en = now()
  where departamento_id is not distinct from p_departamento_id
  returning true;
$$;

-- Puentes públicos, mismo patrón que el resto de la Fase 5a/inventario:
-- PostgREST sólo expone `public`, y sólo el servidor —con la clave
-- secreta— puede llamarlas.

create or replace function public.turnos_de_conversacion(p_departamento_id uuid)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.turnos_de_conversacion(p_departamento_id);
$$;

create or replace function public.agregar_turno(p_departamento_id uuid, p_turno jsonb)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.agregar_turno(p_departamento_id, p_turno);
$$;

create or replace function public.limpiar_conversacion(p_departamento_id uuid)
returns boolean
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.limpiar_conversacion(p_departamento_id);
$$;

revoke all on function quantumcore.turnos_de_conversacion(uuid) from public, anon, authenticated;
revoke all on function quantumcore.agregar_turno(uuid, jsonb) from public, anon, authenticated;
revoke all on function quantumcore.limpiar_conversacion(uuid) from public, anon, authenticated;
revoke all on function public.turnos_de_conversacion(uuid) from public, anon, authenticated;
revoke all on function public.agregar_turno(uuid, jsonb) from public, anon, authenticated;
revoke all on function public.limpiar_conversacion(uuid) from public, anon, authenticated;

grant execute on function quantumcore.turnos_de_conversacion(uuid) to service_role;
grant execute on function quantumcore.agregar_turno(uuid, jsonb) to service_role;
grant execute on function quantumcore.limpiar_conversacion(uuid) to service_role;
grant execute on function public.turnos_de_conversacion(uuid) to service_role;
grant execute on function public.agregar_turno(uuid, jsonb) to service_role;
grant execute on function public.limpiar_conversacion(uuid) to service_role;

comment on table quantumcore.conversaciones is
  'Una fila por alcance de charla con Dominus (departamento, o null = todos). Turnos en un array jsonb, no normalizado: el volumen de una conversación de chat no lo justifica.';

commit;
