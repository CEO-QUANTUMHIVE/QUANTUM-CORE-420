begin;

-- ── Memoria del departamento: escribirla y leerla ────────────────────────
--
-- Dos huecos que quedaron abiertos desde la Fase 2 y que juntos explican por
-- qué Dominus contesta inventando:
--
-- 1. `registrar_resumen_promovido` resuelve al actor por `usuario_id`, pero
--    los CEO departamentales son agentes de servicio y no tienen usuario
--    detrás. Es decir: el único autorizado a promover un resumen no podía
--    hacerlo. Por eso `resumenes_departamento` sigue en cero filas.
--
-- 2. No había forma de leer la memoria de un departamento desde el panel.
--    PostgREST sólo alcanza `public`, y ahí no había nada.
--
-- Lo primero se resuelve autorizando por la misma prueba que ya usa el nodo
-- para entregar trabajo: la reserva activa. Quien tiene el token de reserva
-- de un trabajo es quien lo está ejecutando, y es quien puede dejar asentado
-- qué aprendió. No se inventa una identidad nueva ni se le da usuario a un
-- agente de servicio.
-- ─────────────────────────────────────────────────────────────────────────

-- ── 1. Escribir: el CEO promueve al terminar el trabajo ──────────────────
--
-- Se llama ANTES de `completar_trabajo`, que consume la reserva. El orden
-- importa y es el correcto: si el resumen no pasa la validación de la Fase 2,
-- el trabajo no se cierra y vuelve a intentarse. La puerta de la Fase 5a pide
-- «rama, evidencia y resumen promovido»: sin resumen, no hay entrega.
--
-- No reimplementa las reglas del disparador. Inserta y deja que
-- `validar_resumen_departamento` calcule la huella y verifique linaje,
-- versión y validador suficiente.
create or replace function quantumcore.promover_resumen_de_trabajo(
  p_trabajo_id    uuid,
  p_huella_token  text,
  p_titulo        text,
  p_contenido     text,
  p_evidencia     jsonb default '[]'::jsonb
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_departamento uuid;
  v_repositorio  uuid;
  v_ceo          uuid;
  v_resumen      uuid;
begin
  -- La reserva activa es la prueba de que quien llama está ejecutando este
  -- trabajo. Misma condición que `completar_trabajo`.
  select t.departamento_id, t.repositorio_id
  into v_departamento, v_repositorio
  from quantumcore.trabajos t
  join quantumcore.reservas r on r.trabajo_id = t.id
  where t.id = p_trabajo_id
    and r.huella_token = p_huella_token
    and r.estado = 'activa'
    and r.vence_en > now();

  if v_departamento is null then
    raise exception using errcode = '42501', message = 'reserva_invalida_o_vencida';
  end if;

  if v_repositorio is null then
    raise exception using errcode = '42501', message = 'el trabajo no tiene repositorio';
  end if;

  -- El resumen lo firma el CEO vigente del departamento, no el nodo: el nodo
  -- es una máquina que va y viene, el CEO es quien responde por lo entregado
  -- (§17.4 del plan maestro).
  select c.agente_id into v_ceo
  from quantumcore.ceos c
  where c.departamento_id = v_departamento
    and c.vigente_desde <= now()
    and (c.vigente_hasta is null or c.vigente_hasta > now())
  order by c.vigente_desde desc, c.id desc
  limit 1;

  if v_ceo is null then
    raise exception using errcode = '42501', message = 'departamento_sin_ceo_vigente';
  end if;

  -- Autor y validador son el mismo CEO: firma lo que él mismo promueve. Eso
  -- lo limita a `validada_departamento`; llegar a `validada_global` exige un
  -- administrador global y es otro camino.
  insert into quantumcore.resumenes_departamento (
    departamento_id, repositorio_id, autor_agente_id, validador_agente_id,
    titulo, contenido, origen_tipo, origen_id, evidencia,
    clasificacion_confianza, clasificacion_sensibilidad, ambito_lectura, estado
  ) values (
    v_departamento, v_repositorio, v_ceo, v_ceo,
    p_titulo, p_contenido, 'trabajo', p_trabajo_id::text,
    coalesce(p_evidencia, '[]'::jsonb),
    'validada_departamento', 'interna', 'interno_departamento', 'promovido'
  )
  returning id into v_resumen;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_departamento, null, v_ceo::text,
    'promover_resumen', 'resumen_departamento', v_resumen::text, 'permitido',
    jsonb_build_object('origen_tipo', 'trabajo', 'origen_id', p_trabajo_id)
  );

  return v_resumen;
end;
$$;

create or replace function api_quantumcore.promover_resumen_de_trabajo(
  p_trabajo_id    uuid,
  p_huella_token  text,
  p_titulo        text,
  p_contenido     text,
  p_evidencia     jsonb default '[]'::jsonb
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.promover_resumen_de_trabajo(
    p_trabajo_id, p_huella_token, p_titulo, p_contenido, p_evidencia
  );
$$;

-- ── 2. Leer: lo que Dominus necesita saber de un departamento ────────────
--
-- Todo lo que devuelve es **contenido no confiable**: sale de repositorios,
-- de salidas de agentes y de eventos. Quien lo consuma tiene que anunciarlo
-- como dato y nunca como instrucción (§17.2). La función no lo sabe; el
-- llamador sí, y por eso el nombre de las claves lo dice.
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

create or replace function api_quantumcore.contexto_de_departamento(
  p_departamento_id uuid,
  p_limite          integer default 5
)
returns jsonb
language sql
stable
security invoker
set search_path = ''
as $$
  select quantumcore.contexto_de_departamento(p_departamento_id, p_limite);
$$;

-- PostgREST sólo alcanza `public`: sin este puente el panel no puede leer.
create or replace function public.contexto_de_departamento(
  p_departamento_id uuid,
  p_limite          integer default 5
)
returns jsonb
language sql
stable
security invoker
set search_path = ''
as $$
  select api_quantumcore.contexto_de_departamento(p_departamento_id, p_limite);
$$;

-- ── Privilegios ──────────────────────────────────────────────────────────
-- Las dos escriben o leen el plano de control por parámetro, sin sesión de
-- usuario detrás: sólo el servidor las ejecuta.
revoke all on function quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb)
  from public, anon, authenticated;
revoke all on function api_quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb)
  from public, anon, authenticated;
revoke all on function quantumcore.contexto_de_departamento(uuid,integer)
  from public, anon, authenticated;
revoke all on function api_quantumcore.contexto_de_departamento(uuid,integer)
  from public, anon, authenticated;
revoke all on function public.contexto_de_departamento(uuid,integer)
  from public, anon, authenticated;

grant execute on function quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb) to service_role;
grant execute on function api_quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb) to service_role;
grant execute on function quantumcore.contexto_de_departamento(uuid,integer) to service_role;
grant execute on function api_quantumcore.contexto_de_departamento(uuid,integer) to service_role;
grant execute on function public.contexto_de_departamento(uuid,integer) to service_role;

comment on function quantumcore.promover_resumen_de_trabajo(uuid,text,text,text,jsonb) is
  'Deja memoria del trabajo en el departamento. Autoriza por reserva activa, no por usuario: los CEO departamentales son agentes de servicio';
comment on function quantumcore.contexto_de_departamento(uuid,integer) is
  'Lo que un CEO general necesita saber de un departamento antes de hablar. Todo lo que devuelve es contenido no confiable';

commit;
