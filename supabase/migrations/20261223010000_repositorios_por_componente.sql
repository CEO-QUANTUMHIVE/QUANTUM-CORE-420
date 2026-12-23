begin;

-- ── Varios repositorios por departamento ─────────────────────────────────
-- Un departamento puede tener más de un componente con su propio
-- repositorio: la Biblioteca Inteligente tiene el repositorio original y la
-- app PWA con su backend Neon. Son un solo departamento, con un solo CEO.
--
-- `registrar_departamento` no sirve para sumar el segundo: además del
-- repositorio pisa nombre, descripción y CEO, reasigna en silencio un
-- repositorio que fuera de otro departamento, y su conexión
-- `<departamento>-repositorio` sigue apuntando al primero.
--
-- `vincular_repositorio_a_departamento` hace sólo lo que dice:
--   * exige que el departamento ya exista y esté activo (no lo crea);
--   * no toca nombre, descripción, CEO ni la conexión principal;
--   * rechaza un repositorio que pertenezca a otro departamento;
--   * crea una conexión propia `<departamento>-<componente>`.
--
-- La delegación y el reclamo no cambian: los trabajos nuevos siguen yendo
-- al repositorio conectado más antiguo, y `reclamar_trabajo` ya filtra por
-- repositorio. Elegir componente al delegar queda para otra migración.
-- ─────────────────────────────────────────────────────────────────────────

create or replace function quantumcore.vincular_repositorio_a_departamento(
  p_codigo_departamento       text,
  p_componente                text,
  p_repositorio_url           text,
  p_repositorio_identificador text,
  p_prefijo_rama              text,
  p_instalacion_github_id     bigint,
  p_transporte                text default 'https'
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_departamento      uuid;
  v_repositorio       uuid;
  v_departamento_repo uuid;
  v_conexion          uuid;
  v_destino_actual    uuid;
  v_codigo_conexion   text;
  v_principal         uuid;
begin
  if p_componente is null
     or p_componente !~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'
     or p_componente = 'repositorio' then
    -- `repositorio` queda reservado: es la conexión principal del alta.
    raise exception using errcode = '22023', message = 'componente_invalido';
  end if;

  if p_repositorio_identificador is null
     or p_repositorio_identificador !~ '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$' then
    raise exception using errcode = '22023', message = 'repositorio_invalido';
  end if;

  if p_prefijo_rama is null or p_prefijo_rama !~ '^[a-z][a-z0-9/_-]{0,49}/$' then
    -- Mismo formato que exige `repositorios_prefijo_formato` (Fase 4).
    raise exception using errcode = '22023', message = 'prefijo_rama_invalido';
  end if;

  select d.id into v_departamento
  from quantumcore.departamentos d
  where d.codigo = p_codigo_departamento and d.estado = 'activo';

  if v_departamento is null then
    raise exception using errcode = 'P0002', message = 'departamento_desconocido';
  end if;

  select r.id, r.departamento_id into v_repositorio, v_departamento_repo
  from quantumcore.repositorios r
  where r.proveedor = 'github' and r.identificador_externo = p_repositorio_identificador
  for update;

  if v_repositorio is not null and v_departamento_repo <> v_departamento then
    insert into quantumcore.auditoria (
      departamento_id, actor_codigo, accion, recurso_tipo, recurso_id, resultado, detalle
    ) values (
      v_departamento, 'herramienta', 'vincular_repositorio', 'repositorio',
      v_repositorio::text, 'rechazado',
      jsonb_build_object('motivo', 'repositorio_de_otro_departamento',
                         'identificador_externo', p_repositorio_identificador)
    );
    -- Se devuelve en vez de lanzar para que el rechazo quede auditado: una
    -- excepción desharía también la fila de auditoría.
    return jsonb_build_object('error', 'repositorio_de_otro_departamento');
  end if;

  if v_repositorio is null then
    insert into quantumcore.repositorios (
      departamento_id, proveedor, identificador_externo, url,
      modo_acceso, estado, instalacion_github_id, prefijo_rama_autorizado
    ) values (
      v_departamento, 'github', p_repositorio_identificador, p_repositorio_url,
      'trabajo_controlado', 'conectado', p_instalacion_github_id, p_prefijo_rama
    )
    returning id into v_repositorio;
  else
    update quantumcore.repositorios
    set url = p_repositorio_url,
        modo_acceso = 'trabajo_controlado',
        estado = 'conectado',
        instalacion_github_id = p_instalacion_github_id,
        prefijo_rama_autorizado = p_prefijo_rama,
        actualizado_en = now()
    where id = v_repositorio;
  end if;

  v_codigo_conexion := p_codigo_departamento || '-' || p_componente;

  select c.id, c.destino_id into v_conexion, v_destino_actual
  from quantumcore.conexiones c
  where c.codigo = v_codigo_conexion
  for update;

  if v_conexion is not null
     and (v_destino_actual is distinct from v_repositorio) then
    raise exception using errcode = '23505', message = 'componente_en_uso';
  end if;

  if v_conexion is null then
    insert into quantumcore.conexiones (
      departamento_id, codigo, origen_tipo, origen_id,
      destino_tipo, destino_id, transporte, estado
    ) values (
      v_departamento, v_codigo_conexion, 'quantumcore', null,
      'repositorio', v_repositorio, p_transporte, 'saludable'
    )
    returning id into v_conexion;
  else
    update quantumcore.conexiones
    set estado = 'saludable', transporte = p_transporte, actualizado_en = now()
    where id = v_conexion;
  end if;

  select r.id into v_principal
  from quantumcore.repositorios r
  where r.departamento_id = v_departamento and r.estado = 'conectado'
  order by r.creado_en
  limit 1;

  insert into quantumcore.auditoria (
    departamento_id, actor_codigo, accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_departamento, 'herramienta', 'vincular_repositorio', 'repositorio',
    v_repositorio::text, 'permitido',
    jsonb_build_object(
      'componente', p_componente,
      'identificador_externo', p_repositorio_identificador,
      'prefijo_rama', p_prefijo_rama,
      'conexion_id', v_conexion
    )
  );

  return jsonb_build_object(
    'departamento_id', v_departamento,
    'repositorio_id', v_repositorio,
    'conexion_id', v_conexion,
    'conexion_codigo', v_codigo_conexion,
    'es_principal', v_principal = v_repositorio
  );
end;
$$;

create or replace function api_quantumcore.vincular_repositorio_a_departamento(
  p_codigo_departamento       text,
  p_componente                text,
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
  select quantumcore.vincular_repositorio_a_departamento(
    p_codigo_departamento, p_componente, p_repositorio_url,
    p_repositorio_identificador, p_prefijo_rama,
    p_instalacion_github_id, p_transporte
  );
$$;

-- PostgREST sólo alcanza `public`.
create or replace function public.vincular_repositorio_a_departamento(
  p_codigo_departamento       text,
  p_componente                text,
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
  select api_quantumcore.vincular_repositorio_a_departamento(
    p_codigo_departamento, p_componente, p_repositorio_url,
    p_repositorio_identificador, p_prefijo_rama,
    p_instalacion_github_id, p_transporte
  );
$$;

-- ── El contexto lista todos los repositorios ─────────────────────────────
-- `repositorio` se conserva igual (el más antiguo) para no romper a quien
-- ya lo lee. `repositorios` agrega todos los conectados con su componente,
-- que sale del código de la conexión que apunta a cada uno.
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
    'repositorios', coalesce((
      select jsonb_agg(jsonb_build_object(
               'identificador', r.identificador_externo,
               'url', r.url,
               'prefijo_rama', r.prefijo_rama_autorizado,
               'componente', (
                 select substr(c.codigo, length(d.codigo) + 2)
                 from quantumcore.conexiones c
                 join quantumcore.departamentos d on d.id = c.departamento_id
                 where c.departamento_id = p_departamento_id
                   and c.destino_tipo = 'repositorio'
                   and c.destino_id = r.id
                 order by c.creado_en
                 limit 1
               )
             ) order by r.creado_en)
      from quantumcore.repositorios r
      where r.departamento_id = p_departamento_id and r.estado = 'conectado'
    ), '[]'::jsonb),
    'resumenes', coalesce((
      select jsonb_agg(x order by x->>'fecha' desc)
      from (
        select jsonb_build_object(
                 'titulo', s.titulo,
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

-- ── Privilegios ──────────────────────────────────────────────────────────
-- Escribe en el plano de control: sólo el servidor la ejecuta.
revoke all on function quantumcore.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)
  from public, anon, authenticated;
revoke all on function api_quantumcore.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)
  from public, anon, authenticated;
revoke all on function public.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)
  from public, anon, authenticated;
grant execute on function quantumcore.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)
  to service_role;
grant execute on function api_quantumcore.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)
  to service_role;
grant execute on function public.vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)
  to service_role;

-- `create or replace` conserva los privilegios de contexto_de_departamento.

commit;
