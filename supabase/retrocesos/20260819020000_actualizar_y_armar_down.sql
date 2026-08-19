begin;

drop function if exists public.armar_memoria_global(uuid,uuid);
drop function if exists public.actualizar_resumen_departamento(uuid,uuid,text,text);
drop function if exists api_quantumcore.armar_memoria_global(uuid,uuid);
drop function if exists api_quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text);
drop function if exists quantumcore.armar_memoria_global(uuid,uuid);
drop function if exists quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text);

-- Restaura `validar_memoria_global` con el cheque «promover no eleva la
-- confianza». El cuerpo original está en
-- 20260810043602_fase_2_memoria_contexto.sql; acá se vuelve a poner el cheque.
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
  if quantumcore.rango_confianza(new.clasificacion_confianza)
     > quantumcore.rango_confianza(resumen.clasificacion_confianza) then
    raise exception using errcode = '23514', message = 'promover no eleva la confianza';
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
    new.validador_agente_id, new.departamento_origen_id, new.clasificacion_confianza
  ) then
    raise exception using errcode = '42501', message = 'validador insuficiente para la confianza declarada';
  end if;

  if new.clasificacion_confianza = 'no_validada' then
    new.validado_en := null;
  elsif new.validado_en is null then
    new.validado_en := now();
  end if;

  if new.estado = 'aprobada' and new.clasificacion_confianza = 'no_validada' then
    raise exception using errcode = '23514', message = 'una memoria aprobada requiere validacion';
  end if;

  if new.ambito_lectura = 'ecosistema'
     and (new.estado <> 'aprobada' or new.clasificacion_confianza <> 'validada_global') then
    raise exception using errcode = '23514', message = 'el ambito ecosistema requiere aprobacion y validacion global';
  end if;

  return new;
end;
$$;

commit;
