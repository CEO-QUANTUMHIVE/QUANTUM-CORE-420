begin;

drop trigger if exists resumenes_reflejar_en_global on quantumcore.resumenes_departamento;
drop function if exists quantumcore.reflejar_memoria_global();

-- Restaura las funciones sin los chequeos de robustez.
create or replace function quantumcore.actualizar_resumen_departamento(
  p_resumen_id      uuid,
  p_actor_agente_id uuid,
  p_titulo          text,
  p_contenido       text
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_actual quantumcore.resumenes_departamento%rowtype;
  v_nuevo  uuid;
begin
  select * into v_actual
  from quantumcore.resumenes_departamento
  where id = p_resumen_id;

  if not found then
    raise exception using errcode = '42704', message = 'resumen_inexistente';
  end if;

  if not exists (
    select 1
    from quantumcore.agentes a
    where a.id = p_actor_agente_id
      and a.estado = 'activo'
      and (
        a.rol = 'administrador_global'
        or (a.rol = 'ceo_departamental' and a.departamento_id = v_actual.departamento_id)
      )
  ) then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  insert into quantumcore.resumenes_departamento (
    linaje_id, version, corrige_a_id, departamento_id, repositorio_id,
    sesion_id, autor_agente_id, validador_agente_id, titulo, contenido,
    origen_tipo, origen_id, evidencia, clasificacion_confianza,
    clasificacion_sensibilidad, ambito_lectura, estado, contenido_no_confiable
  ) values (
    v_actual.linaje_id, v_actual.version + 1, v_actual.id,
    v_actual.departamento_id, v_actual.repositorio_id, v_actual.sesion_id,
    v_actual.autor_agente_id, v_actual.validador_agente_id, p_titulo, p_contenido,
    v_actual.origen_tipo, v_actual.origen_id, v_actual.evidencia,
    v_actual.clasificacion_confianza, v_actual.clasificacion_sensibilidad,
    v_actual.ambito_lectura, v_actual.estado, v_actual.contenido_no_confiable
  )
  returning id into v_nuevo;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
    recurso_id, resultado, detalle
  ) values (
    v_actual.departamento_id, null, p_actor_agente_id::text,
    'actualizar_resumen', 'resumen_departamento', v_nuevo::text, 'permitido',
    jsonb_build_object('corrige_a', v_actual.id)
  );

  return v_nuevo;
end;
$$;

create or replace function quantumcore.armar_memoria_global(
  p_resumen_id      uuid,
  p_actor_agente_id uuid
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_resumen  quantumcore.resumenes_departamento%rowtype;
  v_anterior quantumcore.memorias_globales%rowtype;
  v_nueva    uuid;
begin
  select * into v_resumen
  from quantumcore.resumenes_departamento
  where id = p_resumen_id;

  if not found or v_resumen.estado <> 'promovido' then
    raise exception using errcode = '23514', message = 'la memoria general requiere un resumen promovido';
  end if;

  if not exists (
    select 1
    from quantumcore.agentes a
    where a.id = p_actor_agente_id
      and a.estado = 'activo'
      and a.rol = 'administrador_global'
  ) then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  select * into v_anterior
  from quantumcore.memorias_globales
  where resumen_origen_id = p_resumen_id
    and not exists (
      select 1 from quantumcore.memorias_globales c
      where c.corrige_a_id = quantumcore.memorias_globales.id
    )
  limit 1;

  if v_anterior.id is null then
    insert into quantumcore.memorias_globales (
      resumen_origen_id, departamento_origen_id, repositorio_id,
      autor_agente_id, validador_agente_id, titulo, contenido,
      origen_tipo, origen_id, evidencia, clasificacion_confianza,
      clasificacion_sensibilidad, ambito_lectura, estado
    ) values (
      v_resumen.id, v_resumen.departamento_id, v_resumen.repositorio_id,
      v_resumen.autor_agente_id, p_actor_agente_id, v_resumen.titulo,
      v_resumen.contenido, v_resumen.origen_tipo, v_resumen.origen_id,
      v_resumen.evidencia, 'validada_global', 'interna', 'ecosistema', 'aprobada'
    )
    returning id into v_nueva;
  else
    insert into quantumcore.memorias_globales (
      linaje_id, version, corrige_a_id, resumen_origen_id,
      departamento_origen_id, repositorio_id, autor_agente_id,
      validador_agente_id, titulo, contenido, origen_tipo, origen_id,
      evidencia, clasificacion_confianza, clasificacion_sensibilidad,
      ambito_lectura, estado
    ) values (
      v_anterior.linaje_id, v_anterior.version + 1, v_anterior.id,
      v_resumen.id, v_resumen.departamento_id, v_resumen.repositorio_id,
      v_resumen.autor_agente_id, p_actor_agente_id, v_resumen.titulo,
      v_resumen.contenido, v_resumen.origen_tipo, v_resumen.origen_id,
      v_resumen.evidencia, 'validada_global', 'interna', 'ecosistema', 'aprobada'
    )
    returning id into v_nueva;
  end if;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo, accion, recurso_tipo,
    recurso_id, resultado, detalle
  ) values (
    v_resumen.departamento_id, null, p_actor_agente_id::text,
    'armar_memoria_global', 'memoria_global', v_nueva::text, 'permitido',
    jsonb_build_object('resumen_origen', p_resumen_id)
  );

  perform quantumcore.registrar_evento_interno(
    v_resumen.departamento_id, 'memoria.promovida', p_actor_agente_id::text,
    'memoria_global', v_nueva::text, 'departamento', v_resumen.departamento_id,
    'memoria-promovida:' || v_nueva::text,
    jsonb_build_object('memoria_id', v_nueva, 'resumen_origen', p_resumen_id),
    gen_random_uuid()
  );

  return v_nueva;
end;
$$;

commit;
