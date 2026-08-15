begin;

-- `delegar_a_ceo` creaba el trabajo con repositorio_id nulo, pero
-- `reclamar_trabajo` filtra por repositorio: el CEO del departamento nunca
-- podía reclamar lo que se le delegaba. Ahora la delegación resuelve el
-- repositorio conectado del departamento destino y lo asigna.

create or replace function quantumcore.delegar_a_ceo(
  p_actor_usuario_id     uuid,
  p_objetivo_id          uuid,
  p_departamento_destino uuid,
  p_instruccion          jsonb
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_objetivo    quantumcore.objetivos;
  v_repositorio uuid;
  v_trabajo     uuid;
  v_clave       text;
begin
  select * into v_objetivo
  from quantumcore.objetivos
  where id = p_objetivo_id and estado in ('aprobado', 'en_progreso');

  if v_objetivo.id is null then
    raise exception using errcode = '42501', message = 'objetivo_no_encontrado_o_no_aprobado';
  end if;

  if not exists (
    select 1 from quantumcore.agentes a
    where a.usuario_id = p_actor_usuario_id
      and a.rol in ('administrador_global', 'ceo_departamental')
      and a.estado = 'activo'
  ) then
    raise exception using errcode = '42501', message = 'no_autorizado';
  end if;

  -- Sin repositorio el trabajo queda inalcanzable para el CEO.
  select r.id into v_repositorio
  from quantumcore.repositorios r
  where r.departamento_id = p_departamento_destino
    and r.estado = 'conectado'
  order by r.creado_en
  limit 1;

  if v_repositorio is null then
    raise exception using errcode = '42501',
      message = 'el departamento destino no tiene repositorio conectado';
  end if;

  v_clave := 'delegacion:' || p_objetivo_id::text || ':' || p_departamento_destino::text;

  select id into v_trabajo
  from quantumcore.crear_trabajo(
    p_objetivo_id, p_departamento_destino, v_repositorio,
    'Delegación: ' || v_objetivo.titulo,
    p_instruccion, '[]'::jsonb, 'dominus.delegacion@v1',
    '{}'::jsonb, v_clave, 80
  );

  update quantumcore.objetivos
  set estado = 'en_progreso', actualizado_en = now()
  where id = p_objetivo_id;

  insert into quantumcore.auditoria (
    departamento_id, actor_usuario_id, actor_codigo,
    accion, recurso_tipo, recurso_id, resultado, detalle
  ) values (
    v_objetivo.departamento_id, p_actor_usuario_id, 'dominus',
    'delegar_objetivo', 'objetivo', p_objetivo_id::text, 'permitido',
    jsonb_build_object('departamento_destino', p_departamento_destino,
                       'repositorio_id', v_repositorio, 'trabajo_id', v_trabajo)
  );

  return v_trabajo;
end;
$$;

-- El trabajo ya delegado quedó huérfano de repositorio: se lo asignamos.
update quantumcore.trabajos t
set repositorio_id = (
      select r.id from quantumcore.repositorios r
      where r.departamento_id = t.departamento_id and r.estado = 'conectado'
      order by r.creado_en limit 1)
where t.repositorio_id is null and t.estado = 'pendiente';

commit;
