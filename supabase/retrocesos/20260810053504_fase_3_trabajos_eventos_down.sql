begin;

select cron.unschedule('quantumcore-procesar-fondo')
where exists (select 1 from cron.job where jobname = 'quantumcore-procesar-fondo');

drop view if exists api_quantumcore.politicas_enrutamiento;
drop view if exists api_quantumcore.proveedores;
drop view if exists api_quantumcore.costos;
drop view if exists api_quantumcore.limites_gasto;
drop view if exists api_quantumcore.efectos_externos;
drop view if exists api_quantumcore.aprobaciones;
drop view if exists api_quantumcore.eventos_fallidos;
drop view if exists api_quantumcore.eventos_entrada;
drop view if exists api_quantumcore.eventos_salida;
drop view if exists api_quantumcore.eventos;
drop view if exists api_quantumcore.dependencias_trabajo;
drop view if exists api_quantumcore.entregas;
drop view if exists api_quantumcore.reservas;
drop view if exists api_quantumcore.trabajos;
drop view if exists api_quantumcore.objetivos;

drop function if exists quantumcore.procesar_ciclo_fondo();
drop function if exists quantumcore.seleccionar_proveedor(uuid,text,text,numeric);
drop function if exists quantumcore.registrar_costo(uuid,uuid,uuid,uuid,uuid,text,numeric,bigint,bigint,integer,text,jsonb);
drop function if exists quantumcore.resolver_reconciliacion_efecto(uuid,boolean,text,jsonb);
drop function if exists quantumcore.registrar_resultado_ambiguo(uuid,text,jsonb);
drop function if exists quantumcore.autorizar_efecto(uuid);
drop function if exists quantumcore.excede_limite(uuid,uuid,uuid,numeric,bigint,integer);
drop function if exists quantumcore.resolver_aprobacion(uuid,uuid,boolean,text);
drop function if exists quantumcore.solicitar_aprobacion(uuid,uuid,text,text,text,text,numeric);
drop function if exists quantumcore.confirmar_evento_salida(uuid,text);
drop function if exists quantumcore.reclamar_eventos_salida(uuid,text,uuid,text,integer);
drop function if exists quantumcore.ingresar_evento(uuid,uuid,text,text,bigint,timestamptz,uuid,uuid,uuid,text,text,text,uuid,text,text,jsonb,text,text);
drop function if exists quantumcore.completar_trabajo(uuid,text,text,jsonb,jsonb);
drop function if exists quantumcore.publicar_avance(uuid,text,jsonb);
drop function if exists quantumcore.renovar_reserva(uuid,text,interval);
drop function if exists quantumcore.reclamar_trabajo(uuid,uuid,uuid,uuid,text,interval);
drop function if exists quantumcore.crear_trabajo(uuid,uuid,uuid,text,jsonb,jsonb,text,jsonb,text,integer);
drop function if exists quantumcore.registrar_evento_interno(uuid,text,text,text,text,text,uuid,text,jsonb,uuid,uuid);

drop table if exists quantumcore.eventos_fallidos;
drop table if exists quantumcore.eventos_entrada;
drop table if exists quantumcore.eventos_salida;
drop table if exists quantumcore.eventos;
drop table if exists quantumcore.costos;
drop table if exists quantumcore.efectos_externos;
drop table if exists quantumcore.aprobaciones;
drop table if exists quantumcore.limites_gasto;
drop table if exists quantumcore.politicas_enrutamiento;
drop table if exists quantumcore.proveedores;
drop table if exists quantumcore.dependencias_trabajo;
drop table if exists quantumcore.entregas;
drop table if exists quantumcore.reservas;
drop table if exists quantumcore.trabajos;
drop table if exists quantumcore.objetivos;
drop sequence if exists quantumcore.secuencia_eventos;

-- pg_cron es una extensión compartida: el retroceso no la elimina.
commit;
