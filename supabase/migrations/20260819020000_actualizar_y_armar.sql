-- Revisar un resumen y armar la memoria general.
--
-- Dos funciones que faltaban para que la memoria sea evolutiva:
--
-- 1. `actualizar_resumen_departamento`: un CEO revisa un resumen que ya
--    publicó. En vez de mutar la fila (se perdería la historia), escribe una
--    versión nueva del mismo linaje con `corrige_a_id` apuntando a la vigente.
--    La vieja queda como historia y la nueva pasa a ser la vigente —eso ya lo
--    decide `es_resumen_actual`, que mira quién no tiene un corrector”.
--
-- 2. `armar_memoria_global`: Dominus (admin global) o el usuario autoridad
--    consolida un resumen promovido en la memoria general. Si ya existe una
--    memoria global para ese resumen, escribe una versión nueva; si no, la
--    primera. La confianza sube a `validada_global` porque quien arma la
--    general es la autoridad —por eso acá se relaja `validar_memoria_global`,
--    que antes prohibía elevar la confianza”.

begin;

-- Relajar el validador de memoria global: quitar el cheque «promover no
-- eleva la confianza». Quien eleva tiene que pasar `es_validador_confianza`
-- con `validada_global`, es decir, ser administrador global: la autoridad
-- sigue estando, sólo que ahora el admin global sí puede elevar.
create or replace function quantumcore.validar_memoria_global()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  resumen quantumcore.resumenes_departamento%rowtype;
  anterior quantumcore.memorias_globales%rowtype;
begin
  select * into resumen
  from quantumcore.resumenes_departamento
  where id = new.resumen_origen_id;

  if not found or resumen.estado <> 'promovido' then
    raise exception using errcode = '23514', message = 'la memoria global requiere un resumen promovido';
  end if;
  if new.departamento_origen_id <> resumen.departamento_id
     or new.repositorio_id <> resumen.repositorio_id
     or new.origen_tipo <> resumen.origen_tipo
     or new.origen_id <> resumen.origen_id then
    raise exception using errcode = '23514', message = 'la promocion debe conservar la procedencia';
  end if;

  new.huella_contenido := encode(extensions.digest(new.contenido, 'sha256'), 'hex');

  if new.version = 1 then
    if new.corrige_a_id is not null then
      raise exception using errcode = '23514', message = 'la primera version no corrige otra';
    end if;
  else
    select * into anterior
    from quantumcore.memorias_globales
    where id = new.corrige_a_id
    for key share;

    if not found then
      raise exception using errcode = '23503', message = 'memoria corregida inexistente';
    end if;
    if new.linaje_id <> anterior.linaje_id or new.version <> anterior.version + 1 then
      raise exception using errcode = '23514', message = 'version o linaje de memoria invalido';
    end if;
    if new.resumen_origen_id <> anterior.resumen_origen_id
       or new.departamento_origen_id <> anterior.departamento_origen_id
       or new.repositorio_id <> anterior.repositorio_id
       or new.origen_tipo <> anterior.origen_tipo
       or new.origen_id <> anterior.origen_id then
      raise exception using errcode = '23514', message = 'una correccion no cambia su procedencia';
    end if;
  end if;

  if not quantumcore.es_validador_confianza(
    new.validador_agente_id,
    new.departamento_origen_id,
    new.clasificacion_confianza
  ) then
    raise exception using errcode = '42501', message = 'validador insuficiente para la confianza declarada';
  end if;

  if new.clasificacion_confianza = 'no_validada' then
    new.validado_en := null;
  elsif new.validado_en is null then
    new.validado_en := now();
  end if;

  if new.estado = 'aprobada'
     and new.clasificacion_confianza = 'no_validada' then
    raise exception using errcode = '23514', message = 'una memoria aprobada requiere validacion';
  end if;

  if new.ambito_lectura = 'ecosistema'
     and (
       new.estado <> 'aprobada'
       or new.clasificacion_confianza <> 'validada_global'
     ) then
    raise exception using errcode = '23514', message = 'el ambito ecosistema requiere aprobacion y validacion global';
  end if;

  return new;
end;
$$;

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

  -- Si ya hay una memoria global para este resumen, la nueva es una versión
  -- que corrige la vigente. Si no, es la primera.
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

create or replace function api_quantumcore.actualizar_resumen_departamento(
  p_resumen_id uuid, p_actor_agente_id uuid, p_titulo text, p_contenido text
)
returns uuid language sql security invoker set search_path = ''
as $$
  select quantumcore.actualizar_resumen_departamento(p_resumen_id, p_actor_agente_id, p_titulo, p_contenido);
$$;

create or replace function api_quantumcore.armar_memoria_global(
  p_resumen_id uuid, p_actor_agente_id uuid
)
returns uuid language sql security invoker set search_path = ''
as $$
  select quantumcore.armar_memoria_global(p_resumen_id, p_actor_agente_id);
$$;

create or replace function public.actualizar_resumen_departamento(
  p_resumen_id uuid, p_actor_agente_id uuid, p_titulo text, p_contenido text
)
returns uuid language sql security invoker set search_path = ''
as $$
  select api_quantumcore.actualizar_resumen_departamento(p_resumen_id, p_actor_agente_id, p_titulo, p_contenido);
$$;

create or replace function public.armar_memoria_global(
  p_resumen_id uuid, p_actor_agente_id uuid
)
returns uuid language sql security invoker set search_path = ''
as $$
  select api_quantumcore.armar_memoria_global(p_resumen_id, p_actor_agente_id);
$$;

revoke all on function quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text) from public, anon, authenticated;
revoke all on function quantumcore.armar_memoria_global(uuid,uuid) from public, anon, authenticated;
revoke all on function api_quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text) from public, anon, authenticated;
revoke all on function api_quantumcore.armar_memoria_global(uuid,uuid) from public, anon, authenticated;
revoke all on function public.actualizar_resumen_departamento(uuid,uuid,text,text) from public, anon, authenticated;
revoke all on function public.armar_memoria_global(uuid,uuid) from public, anon, authenticated;

grant execute on function quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text) to service_role;
grant execute on function quantumcore.armar_memoria_global(uuid,uuid) to service_role;
grant execute on function api_quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text) to service_role;
grant execute on function api_quantumcore.armar_memoria_global(uuid,uuid) to service_role;
grant execute on function public.actualizar_resumen_departamento(uuid,uuid,text,text) to service_role;
grant execute on function public.armar_memoria_global(uuid,uuid) to service_role;

commit;
