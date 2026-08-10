"""Valida la Fase 3 contra Supabase dentro de una transacción reversible."""

from pathlib import Path
import re
import sys
import uuid

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion


MIGRACION = next((REPO / "supabase" / "migrations").glob("*_fase_3_trabajos_eventos.sql"))
RETROCESO = next((REPO / "supabase" / "retrocesos").glob("*_fase_3_trabajos_eventos_down.sql"))


def sin_transaccion(ruta: Path) -> str:
    sql = ruta.read_text(encoding="utf-8")
    sql = re.sub(r"^\s*begin\s*;", "", sql, count=1, flags=re.IGNORECASE)
    return re.sub(r"commit\s*;\s*$", "", sql, count=1, flags=re.IGNORECASE)


def uno(cursor, consulta: str, parametros: tuple = ()):
    cursor.execute(consulta, parametros)
    fila = cursor.fetchone()
    return None if fila is None else fila[0]


def exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise AssertionError(mensaje)


def probar() -> None:
    conexion = psycopg.connect(
        **cargar_configuracion(), sslmode="require", connect_timeout=20
    )
    exitos: list[str] = []
    try:
        with conexion.cursor() as cursor:
            fase_aplicada = bool(
                uno(cursor, "select to_regclass('quantumcore.trabajos') is not null")
            )
            if not fase_aplicada:
                cursor.execute(sin_transaccion(MIGRACION))

            tablas = (
                "objetivos", "trabajos", "reservas", "entregas", "dependencias_trabajo",
                "eventos", "eventos_salida", "eventos_entrada", "eventos_fallidos",
                "aprobaciones", "efectos_externos", "limites_gasto", "costos",
                "proveedores", "politicas_enrutamiento",
            )
            exigir(all(uno(cursor, "select to_regclass(%s) is not null", (f"quantumcore.{t}",)) for t in tablas),
                   "faltan tablas de fase 3")
            exitos.append("15 tablas y funciones creadas")

            usuario_admin, usuario_a, usuario_b = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
            cursor.executemany("insert into auth.users (id) values (%s)",
                               [(usuario_admin,), (usuario_a,), (usuario_b,)])
            dep_a = uno(cursor, """
                insert into quantumcore.departamentos (codigo,nombre,estado)
                values (%s,'Fase 3 A','activo') returning id
                """, (f"fase3-a-{uuid.uuid4().hex[:8]}",))
            dep_b = uno(cursor, """
                insert into quantumcore.departamentos (codigo,nombre,estado)
                values (%s,'Fase 3 B','activo') returning id
                """, (f"fase3-b-{uuid.uuid4().hex[:8]}",))
            repo_a = uno(cursor, """
                insert into quantumcore.repositorios
                  (departamento_id,identificador_externo,url,estado)
                values (%s,%s,'https://example.invalid/f3','conectado') returning id
                """, (dep_a, f"fase3-{uuid.uuid4().hex}"))
            admin = uno(cursor, """
                insert into quantumcore.agentes (usuario_id,codigo,nombre,tipo,rol)
                values (%s,%s,'Dominus F3','agente_ia','administrador_global') returning id
                """, (usuario_admin, f"dominus-f3-{uuid.uuid4().hex[:8]}"))
            agente_a = uno(cursor, """
                insert into quantumcore.agentes
                  (departamento_id,usuario_id,codigo,nombre,tipo,rol)
                values (%s,%s,%s,'CEO F3 A','agente_ia','ceo_departamental') returning id
                """, (dep_a, usuario_a, f"ceo-f3-a-{uuid.uuid4().hex[:8]}"))
            uno(cursor, """
                insert into quantumcore.agentes
                  (departamento_id,usuario_id,codigo,nombre,tipo,rol)
                values (%s,%s,%s,'CEO F3 B','agente_ia','ceo_departamental') returning id
                """, (dep_b, usuario_b, f"ceo-f3-b-{uuid.uuid4().hex[:8]}"))
            nodo = uno(cursor, """
                insert into quantumcore.nodos (departamento_id,codigo,nombre,estado)
                values (%s,%s,'Nodo F3','saludable') returning id
                """, (dep_a, f"nodo-f3-{uuid.uuid4().hex[:8]}"))
            cursor.execute("""
                insert into quantumcore.capacidades
                  (departamento_id,nodo_id,codigo,acciones,alcance)
                values (%s,%s,%s,array['reclamar','probar'],%s::jsonb)
                """, (dep_a, nodo, f"cap-f3-{uuid.uuid4().hex[:8]}",
                      '{"repositorio":"controlado"}'))

            objetivo = uno(cursor, """
                insert into quantumcore.objetivos
                  (departamento_id,repositorio_id,creador_agente_id,titulo,
                   resultado_esperado,estado,clave_idempotencia)
                values (%s,%s,%s,'Objetivo F3','Puerta completa','aprobado',%s) returning id
                """, (dep_a, repo_a, agente_a, f"obj-{uuid.uuid4().hex}"))

            clave = f"trabajo-{uuid.uuid4().hex}"
            trabajo = uno(cursor, """
                select (quantumcore.crear_trabajo(
                  %s,%s,%s,'Trabajo durable',%s::jsonb,%s::jsonb,
                  'codigo-controlado@v1',%s::jsonb,%s,80
                )).id
                """, (objetivo, dep_a, repo_a, '{"tipo":"codigo"}',
                      '["pruebas verdes"]', '{"rutas":["nucleo"]}', clave))
            repetido = uno(cursor, """
                select (quantumcore.crear_trabajo(
                  %s,%s,%s,'Trabajo durable',%s::jsonb,%s::jsonb,
                  'codigo-controlado@v1',%s::jsonb,%s,80
                )).id
                """, (objetivo, dep_a, repo_a, '{"tipo":"codigo"}',
                      '["pruebas verdes"]', '{"rutas":["nucleo"]}', clave))
            exigir(trabajo == repetido, "crear_trabajo no es idempotente")
            exigir(uno(cursor, "select count(*) from quantumcore.eventos where entidad_id=%s", (str(trabajo),)) == 1,
                   "se duplicó trabajo.creado")
            exitos.append("creación idempotente y salida transaccional")

            token = "a" * 64
            reclamado = uno(cursor, """
                select (quantumcore.reclamar_trabajo(%s,%s,null,%s,%s,interval '5 minutes')).id
                """, (dep_a, repo_a, nodo, token))
            exigir(reclamado == trabajo, "el nodo no reclamó el trabajo")
            exigir(uno(cursor, "select count(*) from quantumcore.reservas where trabajo_id=%s and estado='activa'", (trabajo,)) == 1,
                   "la reserva no quedó durable")
            cursor.execute("update quantumcore.nodos set estado='revocado' where id=%s", (nodo,))
            exigir(uno(cursor, "select quantumcore.renovar_reserva(%s,%s,interval '5 minutes')", (trabajo, token)) is False,
                   "un nodo revocado renovó la reserva")
            fondo = uno(cursor, "select quantumcore.procesar_ciclo_fondo()")
            exigir(fondo["trabajos_de_nodos_revocados"] == 1, "el ciclo no recuperó el nodo revocado")
            exigir(uno(cursor, "select estado from quantumcore.trabajos where id=%s", (trabajo,)) == "pendiente",
                   "el trabajo no volvió a pendiente")
            exitos.append("reserva durable, revocación y recuperación sin web")

            evento_externo = uuid.uuid4()
            argumentos = (
                evento_externo, dep_a, "avance.publicado", "nodo-f3", 1,
                uuid.uuid4(), uuid.uuid4(), "trabajo", str(trabajo), nodo,
                "cursor-1", f"evento-{uuid.uuid4().hex}", '{"avance":50}'
            )
            consulta_evento = """
                select duplicado from quantumcore.ingresar_evento(
                  %s,%s,%s,%s,%s,now(),%s,null,%s,%s,%s,'nodo',%s,%s,%s,%s::jsonb,
                  'agente_no_verificado','interno'
                )
            """
            exigir(uno(cursor, consulta_evento, argumentos) is False, "el primer evento parece duplicado")
            exigir(uno(cursor, consulta_evento, argumentos) is True, "el duplicado no fue reconocido")
            exigir(uno(cursor, consulta_evento, argumentos) is True, "el tercer envío no fue reconocido")
            exigir(uno(cursor, "select recepciones from quantumcore.eventos_entrada where departamento_id=%s and origen_id=%s", (dep_a, nodo)) == 3,
                   "no quedaron tres recepciones auditables")
            exitos.append("evento duplicado produce un solo hecho y tres recepciones")

            cursor.execute("update quantumcore.nodos set estado='saludable' where id=%s", (nodo,))
            token2 = "b" * 64
            exigir(uno(cursor, "select (quantumcore.reclamar_trabajo(%s,%s,null,%s,%s,interval '5 minutes')).id",
                       (dep_a, repo_a, nodo, token2)) == trabajo, "no se pudo reclamar tras recuperar")
            exigir(uno(cursor, "select quantumcore.publicar_avance(%s,%s,%s::jsonb)",
                       (trabajo, token2, '{"porcentaje":75}')) is True, "no se publicó avance")
            huella = "c" * 64
            aprobacion = uno(cursor, """
                select quantumcore.solicitar_aprobacion(
                  %s,%s,'desplegar','entorno','produccion',%s,10
                )
                """, (trabajo, agente_a, huella))
            exigir(aprobacion is not None, "no se solicitó aprobación")
            exigir(uno(cursor, "select quantumcore.resolver_aprobacion(%s,%s,true,'aprobado para prueba')",
                       (aprobacion, admin)) is True, "el administrador no pudo aprobar")
            proveedor = uno(cursor, """
                insert into quantumcore.proveedores
                  (codigo,nombre,tipo,capacidades,estado)
                values (%s,'Proveedor F3','ia',array['codigo'],'saludable') returning id
                """, (f"proveedor-f3-{uuid.uuid4().hex[:8]}",))
            cursor.execute("""
                insert into quantumcore.politicas_enrutamiento
                  (proveedor_id,capacidad,tipo_trabajo,modelo,prioridad,estado)
                values (%s,'codigo','*','modelo-f3',90,'activa')
                """, (proveedor,))
            elegido = uno(cursor, "select proveedor_id from quantumcore.seleccionar_proveedor(%s,'codigo','prueba',1)", (dep_a,))
            exigir(elegido == proveedor, "el enrutamiento no eligió el proveedor saludable")

            efecto = uno(cursor, """
                insert into quantumcore.efectos_externos
                  (trabajo_id,departamento_id,aprobacion_id,proveedor_id,accion,recurso_tipo,
                   recurso_id,huella_contenido,clave_idempotencia,clasificacion_reintento,
                   requiere_aprobacion,costo_estimado)
                values (%s,%s,%s,%s,'desplegar','entorno','produccion',%s,%s,
                        'idempotente_por_clave',true,5) returning id
                """, (trabajo, dep_a, aprobacion, proveedor, huella, f"efecto-{uuid.uuid4().hex}"))
            exigir(uno(cursor, "select quantumcore.autorizar_efecto(%s)", (efecto,)) is True,
                   "la aprobación exacta no autorizó el efecto")
            exigir(uno(cursor, "select quantumcore.registrar_resultado_ambiguo(%s,'timeout',%s::jsonb)",
                       (efecto, '[{"tipo":"timeout"}]')) is True, "el efecto no entró en reconciliación")
            exigir(uno(cursor, "select quantumcore.resolver_reconciliacion_efecto(%s,false,null,'[]'::jsonb)", (efecto,)) is False,
                   "se reintentó sin evidencia")
            exigir(uno(cursor, "select quantumcore.resolver_reconciliacion_efecto(%s,false,null,%s::jsonb)",
                       (efecto, '[{"consulta":"no_existe"}]')) is True, "la reconciliación con evidencia falló")
            exitos.append("aprobación exacta, enrutamiento y reconciliación ambigua")

            trabajo_tope = uno(cursor, """
                select (quantumcore.crear_trabajo(
                  %s,%s,%s,'Trabajo con tope',%s::jsonb,%s::jsonb,
                  'codigo-controlado@v1',%s::jsonb,%s,70
                )).id
                """, (objetivo, dep_a, repo_a, '{"tipo":"codigo"}', '["tope"]',
                      '{"rutas":["nucleo"]}', f"tope-{uuid.uuid4().hex}"))
            cursor.execute("update quantumcore.trabajos set limite_dinero=1 where id=%s", (trabajo_tope,))
            efecto_tope = uno(cursor, """
                insert into quantumcore.efectos_externos
                  (trabajo_id,departamento_id,proveedor_id,accion,recurso_tipo,recurso_id,
                   huella_contenido,clave_idempotencia,clasificacion_reintento,costo_estimado)
                values (%s,%s,%s,'probar','servicio','f3',%s,%s,'idempotente_por_clave',2)
                returning id
                """, (trabajo_tope, dep_a, proveedor, "d" * 64, f"tope-efecto-{uuid.uuid4().hex}"))
            exigir(uno(cursor, "select quantumcore.autorizar_efecto(%s)", (efecto_tope,)) is False,
                   "un efecto superó el tope")
            exigir(uno(cursor, "select motivo_detencion from quantumcore.trabajos where id=%s", (trabajo_tope,)) == "tope_excedido",
                   "el trabajo no se cortó por tope")
            exitos.append("tope duro detiene efecto y trabajo")

            cursor.execute("reset role")
            cursor.execute("set local role authenticated")
            cursor.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(usuario_a),))
            exigir(uno(cursor, "select count(*) from quantumcore.trabajos where departamento_id=%s", (dep_a,)) >= 2,
                   "el CEO no ve su departamento")
            cursor.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(usuario_b),))
            exigir(uno(cursor, "select count(*) from quantumcore.trabajos where departamento_id=%s", (dep_a,)) == 0,
                   "RLS filtró mal otro departamento")
            cursor.execute("reset role")
            exitos.append("RLS aísla departamentos")

            exigir(uno(cursor, "select count(*) from cron.job where jobname='quantumcore-procesar-fondo'") == 1,
                   "el ciclo de cron no quedó programado")
            exitos.append("cron durable programado cada minuto")

            if fase_aplicada:
                exitos.append("estado desplegado validado sin alterar el esquema")
            else:
                cursor.execute(sin_transaccion(RETROCESO))
                exigir(uno(cursor, "select to_regclass('quantumcore.trabajos') is null"), "el retroceso no quitó trabajos")
                exigir(uno(cursor, "select count(*) from cron.job where jobname='quantumcore-procesar-fondo'") == 0,
                       "el retroceso no quitó el cron")
                exitos.append("retroceso completo verificado")
    finally:
        conexion.rollback()
        conexion.close()

    print(f"Fase 3 remota reversible: {len(exitos)}/{len(exitos)} controles OK")
    for texto in exitos:
        print(f"- {texto}")


if __name__ == "__main__":
    probar()
