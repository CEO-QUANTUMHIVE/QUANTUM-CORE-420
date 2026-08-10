begin;

create or replace function public.nodo_reclamar_trabajo(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_repositorio_id uuid,
  p_nodo_id uuid, p_huella_token text
)
returns jsonb language plpgsql security invoker set search_path = ''
as $$
begin
  if p_repositorio_id is null then
    return jsonb_build_object('error', 'repositorio_obligatorio');
  end if;
  if not quantumcore.nodo_tiene_accion(p_departamento_id, p_nodo_id, 'reclamar_trabajo') then
    return jsonb_build_object('error', 'no_autorizado');
  end if;
  return api_quantumcore.nodo_reclamar_trabajo(
    p_actor_usuario_id, p_departamento_id, p_repositorio_id, p_nodo_id, p_huella_token
  );
end;
$$;

create or replace function public.nodo_renovar_reserva(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text
)
returns boolean language plpgsql security invoker set search_path = ''
as $$
begin
  if not quantumcore.nodo_tiene_accion(p_departamento_id, p_nodo_id, 'renovar_reserva') then
    return false;
  end if;
  return api_quantumcore.nodo_renovar_reserva(
    p_actor_usuario_id, p_departamento_id, p_nodo_id, p_trabajo_id, p_huella_token
  );
end;
$$;

create or replace function public.nodo_publicar_avance(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text, p_avance jsonb
)
returns boolean language plpgsql security invoker set search_path = ''
as $$
begin
  if not quantumcore.nodo_tiene_accion(p_departamento_id, p_nodo_id, 'publicar_avance') then
    return false;
  end if;
  return api_quantumcore.nodo_publicar_avance(
    p_actor_usuario_id, p_departamento_id, p_nodo_id, p_trabajo_id, p_huella_token, p_avance
  );
end;
$$;

create or replace function public.nodo_completar_trabajo(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text, p_resumen text,
  p_evidencias jsonb, p_resultado jsonb
)
returns uuid language plpgsql security invoker set search_path = ''
as $$
begin
  if not quantumcore.nodo_tiene_accion(p_departamento_id, p_nodo_id, 'completar_trabajo') then
    return null;
  end if;
  return api_quantumcore.nodo_completar_trabajo(
    p_actor_usuario_id, p_departamento_id, p_nodo_id, p_trabajo_id,
    p_huella_token, p_resumen, p_evidencias, p_resultado
  );
end;
$$;

create or replace function public.nodo_rechazar_trabajo(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid,
  p_trabajo_id uuid, p_huella_token text, p_motivo text
)
returns boolean language plpgsql security invoker set search_path = ''
as $$
begin
  if not quantumcore.nodo_tiene_accion(p_departamento_id, p_nodo_id, 'rechazar_trabajo') then
    return false;
  end if;
  return api_quantumcore.nodo_rechazar_trabajo(
    p_actor_usuario_id, p_departamento_id, p_nodo_id, p_trabajo_id, p_huella_token, p_motivo
  );
end;
$$;

create or replace function public.nodo_ingresar_evento(
  p_actor_usuario_id uuid, p_departamento_id uuid, p_nodo_id uuid, p_sobre jsonb
)
returns jsonb language plpgsql security invoker set search_path = ''
as $$
begin
  if not quantumcore.nodo_tiene_accion(p_departamento_id, p_nodo_id, 'ingresar_evento') then
    return jsonb_build_object('error', 'no_autorizado');
  end if;
  return api_quantumcore.nodo_ingresar_evento(
    p_actor_usuario_id, p_departamento_id, p_nodo_id, p_sobre
  );
end;
$$;

notify pgrst, 'reload schema';
commit;
