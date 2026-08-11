begin;

-- ── Fase 5a: Promoción de resumen y registro de departamentos ─────────────
-- Funciones: registrar_resumen_promovido (quantumcore y api_quantumcore)
-- Vista:     api_quantumcore.departamentos_conectados
--
-- La Fase 2 dejó la tabla quantumcore.resumenes_departamento con su
-- disparador de validación, pero sin camino de escritura: la vista
-- api_quantumcore.resumenes_departamento sólo concede select. La puerta de
-- aceptación de la Fase 5a (§21) exige cerrar el trabajo con "rama, evidencia
-- y resumen promovido", así que el camino de escritura corresponde a esta fase.
-- ─────────────────────────────────────────────────────────────────────────

-- Función: registrar un resumen ya promovido por el CEO del departamento.
--
-- No reimplementa las reglas del disparador resumenes_validar_antes_insertar:
-- inserta y deja que el disparador valide huella, linaje, versión, validador
-- suficiente y coherencia entre estado, confianza y ámbito. Si la validación
-- falla, la excepción sube y la transacción entera se deshace.
--
-- Consecuencia de fijar validador_agente_id = CEO departamental: para
-- quantumcore.es_validador_confianza ese agente alcanza como máximo
-- 'validada_departamento'. Una promoción con 'validada_global' —y por lo tanto
-- ambito_lectura = 'ecosistema'— exige un administrador_global como validador,
-- que por definición no pertenece a ningún departamento y no puede ser CEO
-- departamental. Ese camino sigue siendo tarea de otra función, no de esta.
create or replace function quantumcore.registrar_resumen_promovido(
  p_actor_usuario_id            uuid,
  p_departamento_id             uuid,
  p_repositorio_id              uuid,
  p_titulo                      text,
  p_contenido                   text,
  p_origen_tipo                 text,
  p_origen_id                   text,
  p_evidencia                   jsonb,
  p_clasificacion_confianza     text,
  p_clasificacion_sensibilidad  text,
  p_ambito_lectura              text
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_agente_id  uuid;
  v_resumen_id uuid;
begin
  -- Resolver al actor como agente activo del departamento.
  select a.id into v_agente_id
  from quantumcore.agentes a
  where a.usuario_id = p_actor_usuario_id
    and a.departamento_id = p_departamento_id
    and a.estado = 'activo'
  limit 1;

  if v_agente_id is null then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  -- Sólo un CEO vigente del departamento promueve (§17.4 del plan maestro).
  if not exists (
    select 1
    from quantumcore.ceos c
    where c.departamento_id = p_departamento_id
      and c.agente_id = v_agente_id
      and c.vigente_desde <= now()
      and (c.vigente_hasta is null or c.vigente_hasta > now())
  ) then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  -- El autor y el validador son el mismo CEO: promueve lo que él mismo firma.
  -- evidencia se normaliza al mismo valor por defecto de la columna ('[]'),
  -- para que "sin evidencia todavía" no sea una violación de not null.
  insert into quantumcore.resumenes_departamento (
    departamento_id, repositorio_id, autor_agente_id, validador_agente_id,
    titulo, contenido, origen_tipo, origen_id, evidencia,
    clasificacion_confianza, clasificacion_sensibilidad, ambito_lectura, estado
  ) values (
    p_departamento_id, p_repositorio_id, v_agente_id, v_agente_id,
    p_titulo, p_contenido, p_origen_tipo, p_origen_id,
    coalesce(p_evidencia, '[]'::jsonb),
    p_clasificacion_confianza, p_clasificacion_sensibilidad,
    p_ambito_lectura, 'promovido'
  )
  returning id into v_resumen_id;

  -- Sólo se audita el permiso concedido: como los rechazos se señalan con
  -- raise exception, cualquier fila de auditoría escrita antes se desharía
  -- junto con la transacción.
  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    p_departamento_id, p_actor_usuario_id, v_agente_id::text,
    'promover_resumen', 'resumen_departamento', v_resumen_id::text, 'permitido',
    jsonb_build_object(
      'origen_tipo', p_origen_tipo,
      'origen_id', p_origen_id,
      'ambito_lectura', p_ambito_lectura
    )
  );

  return v_resumen_id;
end;
$$;

-- RPC pública
create or replace function api_quantumcore.registrar_resumen_promovido(
  p_actor_usuario_id            uuid,
  p_departamento_id             uuid,
  p_repositorio_id              uuid,
  p_titulo                      text,
  p_contenido                   text,
  p_origen_tipo                 text,
  p_origen_id                   text,
  p_evidencia                   jsonb,
  p_clasificacion_confianza     text,
  p_clasificacion_sensibilidad  text,
  p_ambito_lectura              text
)
returns uuid
language sql
security invoker
set search_path = ''
as $$
  select quantumcore.registrar_resumen_promovido(
    p_actor_usuario_id, p_departamento_id, p_repositorio_id,
    p_titulo, p_contenido, p_origen_tipo, p_origen_id, p_evidencia,
    p_clasificacion_confianza, p_clasificacion_sensibilidad, p_ambito_lectura
  );
$$;

-- Vista: departamentos con su CEO vigente y su conexión, para el
-- RegistroDeDepartamentos.
--
-- Un departamento sin CEO o sin conexión aparece igual, con esas columnas en
-- null: los dos joins son laterales por la izquierda.
--
-- Criterio de unicidad: tanto quantumcore.ceos como quantumcore.conexiones
-- admiten varias filas por departamento, así que cada subconsulta lateral
-- devuelve a lo sumo una y la vista conserva exactamente un renglón por
-- departamento, sin duplicados sorpresivos:
--   * CEO      -> el vigente más reciente (vigente_desde desc, id desc).
--   * Conexión -> primero la saludable, después la más reciente
--                 (creado_en desc) y finalmente el código como desempate.
create view api_quantumcore.departamentos_conectados
with (security_invoker = true)
as
select
  d.id                as departamento_id,
  d.codigo            as codigo,
  d.nombre            as nombre,
  d.estado            as estado,
  ceo_vigente.agente_id  as ceo_agente_id,
  conexion.codigo        as conexion_codigo,
  conexion.transporte    as conexion_transporte,
  conexion.estado        as conexion_estado
from quantumcore.departamentos d
left join lateral (
  select c.agente_id
  from quantumcore.ceos c
  where c.departamento_id = d.id
    and c.vigente_desde <= now()
    and (c.vigente_hasta is null or c.vigente_hasta > now())
  order by c.vigente_desde desc, c.id desc
  limit 1
) ceo_vigente on true
left join lateral (
  select x.codigo, x.transporte, x.estado
  from quantumcore.conexiones x
  where x.departamento_id = d.id
  order by (x.estado = 'saludable') desc, x.creado_en desc, x.codigo
  limit 1
) conexion on true;

-- Privilegios

revoke all on function quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) from public, anon, authenticated;
revoke all on function api_quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) from public, anon, authenticated;

grant execute on function quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) to service_role;
grant execute on function api_quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) to service_role;

grant select on api_quantumcore.departamentos_conectados to authenticated, service_role;

comment on function quantumcore.registrar_resumen_promovido(uuid,uuid,uuid,text,text,text,text,jsonb,text,text,text) is
  'Camino de escritura del resumen promovido: sólo el CEO vigente del departamento; el disparador de la Fase 2 sigue siendo el único validador';
comment on view api_quantumcore.departamentos_conectados is
  'Departamentos con su CEO vigente y su conexión preferida; una fila por departamento aunque falte CEO o conexión';

commit;
