-- Retroceso de varios repositorios por departamento.
-- Retira la vinculación y devuelve `contexto_de_departamento` a su cuerpo
-- anterior (sin la lista `repositorios`).
--
-- Los repositorios y conexiones que se hayan vinculado quedan en la base:
-- borrarlos podría dejar trabajos sin repositorio. Si hace falta, se
-- revocan a mano poniendo `estado = 'revocado'`.

begin;

drop function if exists public.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text);
drop function if exists api_quantumcore.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text);
drop function if exists quantumcore.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text);

create or replace function quantumcore.contexto_de_departamento(
  p_departamento_id uuid,
  p_limite          integer default 5
)
returns jsonb
language sql
stable
security invoker
set search_path = ''
as $$
  select jsonb_build_object(
    'departamento', (
      select jsonb_build_object('codigo', d.codigo, 'nombre', d.nombre, 'descripcion', d.descripcion)
      from quantumcore.departamentos d where d.id = p_departamento_id
    ),
    'repositorio', (
      select jsonb_build_object('identificador', r.identificador_externo, 'url', r.url,
                                'prefijo_rama', r.prefijo_rama_autorizado)
      from quantumcore.repositorios r
      where r.departamento_id = p_departamento_id and r.estado = 'conectado'
      order by r.creado_en limit 1
    ),
    'resumenes', coalesce((
      select jsonb_agg(x order by x->>'fecha' desc)
      from (
        select jsonb_build_object(
                 'titulo', s.titulo,
                 -- Se recorta para que el contexto no crezca sin techo: la
                 -- memoria completa se consulta aparte si hace falta.
                 'contenido', left(s.contenido, 4000),
                 'fecha', s.creado_en,
                 'origen', s.origen_id
               ) as x
        from quantumcore.resumenes_departamento s
        where s.departamento_id = p_departamento_id
          and s.estado = 'promovido'
          and s.vigente_hasta is null
        order by s.creado_en desc
        limit greatest(p_limite, 1)
      ) t
    ), '[]'::jsonb),
    'trabajos', coalesce((
      select jsonb_agg(jsonb_build_object(
               'titulo', j.titulo, 'estado', j.estado,
               'creado', j.creado_en, 'intentos', j.intento_actual
             ) order by j.creado_en desc)
      from quantumcore.trabajos j
      where j.departamento_id = p_departamento_id
        and j.estado not in ('completado', 'cancelado')
    ), '[]'::jsonb),
    'eventos', coalesce((
      select jsonb_agg(x order by x->>'fecha' desc)
      from (
        select jsonb_build_object(
                 'tipo', e.tipo, 'fecha', e.fecha_ocurrencia,
                 'sobre', e.entidad_tipo, 'referencia', e.entidad_id
               ) as x
        from quantumcore.eventos e
        where e.departamento_id = p_departamento_id
        order by e.fecha_ocurrencia desc
        limit greatest(p_limite, 1) * 2
      ) t
    ), '[]'::jsonb)
  );
$$;

commit;
