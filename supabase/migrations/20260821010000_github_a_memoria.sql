-- Reflejar la actividad de los repositorios conectados en QuantumCore y Memoria.
--
-- GitHub autentica el webhook con HMAC y manda el repositorio dentro del cuerpo
-- firmado. No manda sesión Supabase ni puede inventar encabezados privados.
-- Esta función resuelve owner/repo, deduplica el delivery, registra commits y
-- crea un único resumen por push o cambio de pull request. No copia archivos.

begin;

create or replace function quantumcore.github_webhook_de_app(
  p_repositorio_identificador text,
  p_delivery_id               text,
  p_tipo_evento               text,
  p_accion                    text,
  p_carga                     jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_repo                quantumcore.repositorios%rowtype;
  v_evento_id           uuid;
  v_ceo                 uuid;
  v_resumen_id          uuid;
  v_commit              jsonb;
  v_commits_registrados integer := 0;
  v_ref                 text;
  v_titulo              text;
  v_contenido           text;
  v_evidencia           jsonb;
  v_pr                   jsonb;
begin
  select * into v_repo
  from quantumcore.repositorios r
  where r.proveedor = 'github'
    and r.estado = 'conectado'
    and lower(r.identificador_externo) = lower(p_repositorio_identificador)
  limit 1;

  if v_repo.id is null then
    raise exception using errcode = '42501', message = 'repositorio_no_autorizado';
  end if;

  v_evento_id := quantumcore.github_registrar_webhook(
    v_repo.id,
    v_repo.departamento_id,
    p_delivery_id,
    p_tipo_evento,
    p_accion,
    p_carga
  );

  if v_evento_id is null then
    return jsonb_build_object('evento_id', null, 'duplicado', true);
  end if;

  select c.agente_id into v_ceo
  from quantumcore.ceos c
  join quantumcore.agentes a on a.id = c.agente_id
  where c.departamento_id = v_repo.departamento_id
    and c.vigente_desde <= now()
    and (c.vigente_hasta is null or c.vigente_hasta > now())
    and a.estado = 'activo'
    and a.rol = 'ceo_departamental'
  order by c.vigente_desde desc, c.id desc
  limit 1;

  if p_tipo_evento = 'push' then
    v_ref := left(coalesce(p_carga->>'ref', 'sin-rama'), 300);

    for v_commit in
      select value
      from jsonb_array_elements(
        case when jsonb_typeof(p_carga->'commits') = 'array'
          then p_carga->'commits' else '[]'::jsonb end
      )
    loop
      if coalesce(v_commit->>'id', '') ~ '^[0-9a-f]{40}$' then
        perform quantumcore.github_registrar_commit(
          v_repo.id,
          v_repo.departamento_id,
          v_commit->>'id',
          left(coalesce(nullif(v_commit->>'message', ''), 'Commit sin mensaje'), 10000),
          left(coalesce(
            v_commit->'author'->>'name',
            v_commit->'committer'->>'name',
            'desconocido'
          ), 300),
          coalesce(nullif(v_commit->>'timestamp', '')::timestamptz, now()),
          null,
          null
        );
        v_commits_registrados := v_commits_registrados + 1;
      end if;
    end loop;

    if v_ceo is not null then
      v_titulo := left(
        'Push en ' || v_repo.identificador_externo || ' · ' || v_ref,
        300
      );
      v_contenido := left(concat_ws(E'\n',
        'Repositorio: ' || v_repo.identificador_externo,
        'Rama: ' || v_ref,
        'Autor: ' || coalesce(p_carga->'pusher'->>'name', p_carga->'sender'->>'login', 'desconocido'),
        'Commits recibidos: ' || v_commits_registrados::text,
        'SHA anterior: ' || coalesce(p_carga->>'before', ''),
        'SHA nuevo: ' || coalesce(p_carga->>'after', ''),
        'Comparación: ' || coalesce(p_carga->>'compare', '')
      ), 20000);
      v_evidencia := jsonb_build_array(jsonb_build_object(
        'tipo', 'github_push',
        'delivery_id', p_delivery_id,
        'repositorio', v_repo.identificador_externo,
        'ref', v_ref,
        'sha', p_carga->>'after',
        'url', p_carga->>'compare'
      ));
    end if;
  elsif p_tipo_evento = 'pull_request'
    and jsonb_typeof(p_carga->'pull_request') = 'object' then
    v_pr := p_carga->'pull_request';
    if v_ceo is not null then
      v_titulo := left(
        'PR #' || coalesce(v_pr->>'number', p_carga->>'number', '?') ||
        ' ' || coalesce(p_accion, 'actualizado') || ' · ' || v_repo.identificador_externo,
        300
      );
      v_contenido := left(concat_ws(E'\n',
        'Repositorio: ' || v_repo.identificador_externo,
        'Pull request: #' || coalesce(p_carga->>'number', '?'),
        'Acción: ' || coalesce(p_accion, 'actualizado'),
        'Título: ' || coalesce(v_pr->>'title', 'sin título'),
        'Autor: ' || coalesce(v_pr->'user'->>'login', 'desconocido'),
        'Origen: ' || coalesce(v_pr->'head'->>'ref', ''),
        'Destino: ' || coalesce(v_pr->'base'->>'ref', ''),
        'URL: ' || coalesce(v_pr->>'html_url', '')
      ), 20000);
      v_evidencia := jsonb_build_array(jsonb_build_object(
        'tipo', 'github_pull_request',
        'delivery_id', p_delivery_id,
        'repositorio', v_repo.identificador_externo,
        'numero', p_carga->'number',
        'accion', p_accion,
        'url', v_pr->>'html_url'
      ));
    end if;
  end if;

  if v_ceo is not null and v_titulo is not null and v_contenido is not null then
    insert into quantumcore.resumenes_departamento (
      departamento_id, repositorio_id, autor_agente_id, validador_agente_id,
      titulo, contenido, origen_tipo, origen_id, evidencia,
      clasificacion_confianza, clasificacion_sensibilidad,
      ambito_lectura, estado, contenido_no_confiable
    ) values (
      v_repo.departamento_id, v_repo.id, v_ceo, v_ceo,
      v_titulo, v_contenido, 'evento', v_evento_id::text, v_evidencia,
      'validada_departamento', 'interna',
      'interno_departamento', 'promovido', true
    )
    returning id into v_resumen_id;
  end if;

  update quantumcore.eventos_github
  set procesado = true, procesado_en = now(), error = null
  where id = v_evento_id;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_repo.departamento_id, null, 'github_app',
    'reflejar_actividad', 'repositorio', v_repo.id::text, 'permitido',
    jsonb_build_object(
      'evento_id', v_evento_id,
      'tipo_evento', p_tipo_evento,
      'resumen_id', v_resumen_id,
      'commits_registrados', v_commits_registrados
    )
  );

  return jsonb_build_object(
    'evento_id', v_evento_id,
    'duplicado', false,
    'resumen_id', v_resumen_id,
    'commits_registrados', v_commits_registrados
  );
end;
$$;

create or replace function api_quantumcore.github_webhook_de_app(
  p_repositorio_identificador text,
  p_delivery_id               text,
  p_tipo_evento               text,
  p_accion                    text,
  p_carga                     jsonb
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.github_webhook_de_app(
    p_repositorio_identificador, p_delivery_id,
    p_tipo_evento, p_accion, p_carga
  );
$$;

create or replace function public.github_webhook_de_app(
  p_repositorio_identificador text,
  p_delivery_id               text,
  p_tipo_evento               text,
  p_accion                    text,
  p_carga                     jsonb
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
  select api_quantumcore.github_webhook_de_app(
    p_repositorio_identificador, p_delivery_id,
    p_tipo_evento, p_accion, p_carga
  );
$$;

revoke all on function quantumcore.github_webhook_de_app(text,text,text,text,jsonb)
  from public, anon, authenticated;
revoke all on function api_quantumcore.github_webhook_de_app(text,text,text,text,jsonb)
  from public, anon, authenticated;
revoke all on function public.github_webhook_de_app(text,text,text,text,jsonb)
  from public, anon, authenticated;

grant execute on function quantumcore.github_webhook_de_app(text,text,text,text,jsonb)
  to service_role;
grant execute on function api_quantumcore.github_webhook_de_app(text,text,text,text,jsonb)
  to service_role;
grant execute on function public.github_webhook_de_app(text,text,text,text,jsonb)
  to service_role;

comment on function quantumcore.github_webhook_de_app(text,text,text,text,jsonb) is
  'Registra un webhook GitHub firmado y refleja push/PR en la memoria del repositorio. SECURITY DEFINER permite escribir en tablas internas; sólo service_role puede ejecutarla y la función exige un repositorio conectado.';

commit;
