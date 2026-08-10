"""Valida la API SQL de NodoQuantum en una transacción reversible."""

from pathlib import Path
import re
import sys
import uuid

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion


MIGRACION = next((REPO / "supabase" / "migrations").glob("*_fase_3_api_nodo.sql"))
RETROCESO = next((REPO / "supabase" / "retrocesos").glob("*_fase_3_api_nodo_down.sql"))


def sql_interno(ruta: Path) -> str:
    sql = ruta.read_text(encoding="utf-8")
    sql = re.sub(r"^\s*begin\s*;", "", sql, count=1, flags=re.IGNORECASE)
    return re.sub(r"commit\s*;\s*$", "", sql, count=1, flags=re.IGNORECASE)


def uno(cursor, consulta, parametros=()):
    cursor.execute(consulta, parametros)
    fila = cursor.fetchone()
    return None if fila is None else fila[0]


def probar():
    conexion = psycopg.connect(
        **cargar_configuracion(), sslmode="require", connect_timeout=20
    )
    try:
        with conexion.cursor() as cursor:
            api_aplicada = bool(uno(
                cursor,
                "select to_regprocedure('api_quantumcore.nodo_reclamar_trabajo(uuid,uuid,uuid,uuid,text)') is not null",
            ))
            if not api_aplicada:
                cursor.execute(sql_interno(MIGRACION))
            usuario_servicio, usuario_intruso = uuid.uuid4(), uuid.uuid4()
            cursor.executemany("insert into auth.users (id) values (%s)", [(usuario_servicio,), (usuario_intruso,)])
            dep = uno(cursor, """
                insert into quantumcore.departamentos (codigo,nombre,estado)
                values (%s,'API nodo F3','activo') returning id
                """, (f"api-nodo-{uuid.uuid4().hex[:8]}",))
            repo = uno(cursor, """
                insert into quantumcore.repositorios
                  (departamento_id,identificador_externo,url,estado)
                values (%s,%s,'https://example.invalid/api','conectado') returning id
                """, (dep, f"api-{uuid.uuid4().hex}"))
            agente = uno(cursor, """
                insert into quantumcore.agentes
                  (departamento_id,usuario_id,codigo,nombre,tipo,rol)
                values (%s,%s,%s,'Servicio nodo','servicio','agente') returning id
                """, (dep, usuario_servicio, f"servicio-nodo-{uuid.uuid4().hex[:8]}"))
            creador = uno(cursor, """
                insert into quantumcore.agentes
                  (departamento_id,codigo,nombre,tipo,rol)
                values (%s,%s,'CEO API','agente_ia','ceo_departamental') returning id
                """, (dep, f"ceo-api-{uuid.uuid4().hex[:8]}"))
            nodo = uno(cursor, """
                insert into quantumcore.nodos (departamento_id,codigo,nombre,estado)
                values (%s,%s,'Nodo API','saludable') returning id
                """, (dep, f"nodo-api-{uuid.uuid4().hex[:8]}"))
            cursor.execute("""
                insert into quantumcore.capacidades
                  (departamento_id,nodo_id,codigo,acciones,alcance)
                values (%s,%s,%s,array['reclamar'],%s::jsonb)
                """, (dep, nodo, f"cap-api-{uuid.uuid4().hex[:8]}", '{}'))
            objetivo = uno(cursor, """
                insert into quantumcore.objetivos
                  (departamento_id,repositorio_id,creador_agente_id,titulo,resultado_esperado,
                   estado,clave_idempotencia)
                values (%s,%s,%s,'API','Conectada','aprobado',%s) returning id
                """, (dep, repo, creador, f"obj-api-{uuid.uuid4().hex}"))
            trabajo = uno(cursor, """
                select (quantumcore.crear_trabajo(
                  %s,%s,%s,'Trabajo API',%s::jsonb,%s::jsonb,'codigo-controlado@v1',
                  %s::jsonb,%s,90
                )).id
                """, (objetivo, dep, repo, '{"tipo":"prueba"}', '["api"]',
                      '{"rutas":["pruebas"]}', f"trabajo-api-{uuid.uuid4().hex}"))
            token = "e" * 64
            reclamado = uno(cursor, """
                select api_quantumcore.nodo_reclamar_trabajo(%s,%s,%s,%s,%s)->>'id'
                """, (usuario_servicio, dep, repo, nodo, token))
            if reclamado != str(trabajo):
                raise AssertionError("la identidad de servicio no pudo reclamar")
            if uno(cursor, "select api_quantumcore.nodo_renovar_reserva(%s,%s,%s,%s,%s)",
                   (usuario_servicio, dep, nodo, trabajo, token)) is not True:
                raise AssertionError("la reserva autorizada no se renovó")
            if uno(cursor, "select api_quantumcore.nodo_publicar_avance(%s,%s,%s,%s,%s,%s::jsonb)",
                   (usuario_servicio, dep, nodo, trabajo, token, '{"porcentaje":50}')) is not True:
                raise AssertionError("el avance autenticado falló")

            sobre = {
                "id_evento": str(uuid.uuid4()), "tipo_evento": "avance.publicado",
                "version_evento": "1.0", "secuencia": 100, "cursor": "api-1",
                "ocurrido_en": "2026-08-10T00:00:00Z",
                "clave_idempotencia": f"api-evento-{uuid.uuid4().hex}",
                "origen": {"tipo": "nodo", "id": str(nodo)},
                "destino": {"tipo": "quantumcore", "id": str(uuid.uuid4())},
                "identidad": {"emisor_id": str(nodo), "referencia_credencial": "vault:nodo",
                              "mecanismo": "oidc", "firmado_en": "2026-08-10T00:00:00Z"},
                "traza_id": str(uuid.uuid4()), "datos": {"entidad_tipo": "trabajo", "entidad_id": str(trabajo)},
            }
            import json
            duplicado = uno(cursor, "select api_quantumcore.nodo_ingresar_evento(%s,%s,%s,%s::jsonb)->>'duplicado'",
                            (usuario_servicio, dep, nodo, json.dumps(sobre)))
            if duplicado != "false":
                raise AssertionError("el evento nuevo fue marcado como duplicado")

            cursor.execute("update quantumcore.nodos set estado='revocado' where id=%s", (nodo,))
            if uno(cursor, "select api_quantumcore.nodo_renovar_reserva(%s,%s,%s,%s,%s)",
                   (usuario_servicio, dep, nodo, trabajo, token)) is not False:
                raise AssertionError("un nodo revocado renovó")

            if not api_aplicada:
                cursor.execute(sql_interno(RETROCESO))
                if uno(cursor, "select to_regprocedure('api_quantumcore.nodo_reclamar_trabajo(uuid,uuid,uuid,uuid,text)') is null") is not True:
                    raise AssertionError("el retroceso de API falló")
    finally:
        conexion.rollback()
        conexion.close()
    print("API NodoQuantum remota reversible: autenticación, reclamo, avance, evento y revocación OK")


if __name__ == "__main__":
    probar()
