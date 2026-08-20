begin;

-- Trabajos que ve el panel.
--
-- El área Trabajos mostró datos fijos desde el arranque; esto le da una
-- lectura verdadera. La vista api_quantumcore.trabajos ya existía con
-- security_invoker y grant para service_role; falta el puente público que
-- PostgREST puede llamar (el patrón de departamentos_conectados) y el nombre
-- del departamento, que vive en su propia vista de api_quantumcore.

create or replace function public.trabajos_del_panel()
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select coalesce(jsonb_agg(to_jsonb(t) order by t.actualizado_en desc), '[]'::jsonb)
  from (
    select
      tr.id,
      tr.titulo,
      tr.estado,
      tr.prioridad,
      tr.creado_en,
      tr.actualizado_en,
      d.codigo as departamento_codigo,
      d.nombre as departamento_nombre
    from api_quantumcore.trabajos tr
    join api_quantumcore.departamentos d on d.id = tr.departamento_id
  ) t;
$$;

-- Privilegios: el panel entra por PANEL_TOKEN y esta función la ejecuta
-- service_role, así que sólo esa rol la llama.
revoke all on function public.trabajos_del_panel() from public, anon, authenticated;
grant execute on function public.trabajos_del_panel() to service_role;

commit;