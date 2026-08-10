"""Prueba dos reclamos remotos concurrentes y limpia sus datos al finalizar."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import threading
import uuid

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion


CONFIG = cargar_configuracion()


def conectar():
    return psycopg.connect(**CONFIG, sslmode="require", connect_timeout=20)


def uno(cursor, consulta, parametros=()):
    cursor.execute(consulta, parametros)
    fila = cursor.fetchone()
    return None if fila is None else fila[0]


def reclamar(barrera, departamento_id, repositorio_id, nodo_id, huella):
    with conectar() as conexion:
        with conexion.cursor() as cursor:
            barrera.wait(timeout=10)
            trabajo_id = uno(
                cursor,
                """
                select (quantumcore.reclamar_trabajo(
                  %s,%s,null,%s,%s,interval '5 minutes'
                )).id
                """,
                (departamento_id, repositorio_id, nodo_id, huella),
            )
        conexion.commit()
        return trabajo_id


def probar():
    marcador = uuid.uuid4().hex[:10]
    ids = {}
    try:
        with conectar() as conexion:
            with conexion.cursor() as cursor:
                ids["departamento"] = uno(cursor, """
                    insert into quantumcore.departamentos (codigo,nombre,estado)
                    values (%s,'Concurrencia F3','activo') returning id
                    """, (f"concurrencia-f3-{marcador}",))
                ids["repositorio"] = uno(cursor, """
                    insert into quantumcore.repositorios
                      (departamento_id,identificador_externo,url,estado)
                    values (%s,%s,'https://example.invalid/concurrencia','conectado') returning id
                    """, (ids["departamento"], f"concurrencia-{marcador}"))
                ids["agente"] = uno(cursor, """
                    insert into quantumcore.agentes
                      (departamento_id,codigo,nombre,tipo,rol)
                    values (%s,%s,'CEO concurrencia','agente_ia','ceo_departamental') returning id
                    """, (ids["departamento"], f"ceo-concurrencia-{marcador}"))
                ids["nodos"] = []
                for numero in (1, 2):
                    nodo = uno(cursor, """
                        insert into quantumcore.nodos (departamento_id,codigo,nombre,estado)
                        values (%s,%s,%s,'saludable') returning id
                        """, (ids["departamento"], f"nodo-concurrencia-{marcador}-{numero}", f"Nodo {numero}"))
                    ids["nodos"].append(nodo)
                    cursor.execute("""
                        insert into quantumcore.capacidades
                          (departamento_id,nodo_id,codigo,acciones,alcance)
                        values (%s,%s,%s,array['reclamar'],%s::jsonb)
                        """, (ids["departamento"], nodo, f"cap-concurrencia-{marcador}-{numero}", '{}'))
                ids["objetivo"] = uno(cursor, """
                    insert into quantumcore.objetivos
                      (departamento_id,repositorio_id,creador_agente_id,titulo,
                       resultado_esperado,estado,clave_idempotencia)
                    values (%s,%s,%s,'Concurrencia','Dos reclamos','aprobado',%s) returning id
                    """, (ids["departamento"], ids["repositorio"], ids["agente"], f"obj-{marcador}"))
                ids["trabajos"] = []
                for numero in (1, 2):
                    trabajo = uno(cursor, """
                        select (quantumcore.crear_trabajo(
                          %s,%s,%s,%s,%s::jsonb,%s::jsonb,'codigo-controlado@v1',
                          %s::jsonb,%s,80
                        )).id
                        """, (
                            ids["objetivo"], ids["departamento"], ids["repositorio"],
                            f"Trabajo concurrente {numero}", '{"tipo":"prueba"}', '["distinto"]',
                            '{"rutas":["pruebas"]}', f"trabajo-{marcador}-{numero}",
                        ))
                    ids["trabajos"].append(trabajo)
            conexion.commit()

        barrera = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            futuros = [
                ejecutor.submit(
                    reclamar, barrera, ids["departamento"], ids["repositorio"], nodo, str(numero) * 64
                )
                for numero, nodo in enumerate(ids["nodos"], start=1)
            ]
            reclamados = [futuro.result(timeout=30) for futuro in futuros]

        if None in reclamados or len(set(reclamados)) != 2:
            raise AssertionError(f"reclamos incorrectos: {reclamados}")

        with conectar() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    update quantumcore.reservas
                    set vence_en=now()-interval '1 second'
                    where departamento_id=%s and estado='activa'
                    """, (ids["departamento"],))
                fondo = uno(cursor, "select quantumcore.procesar_ciclo_fondo()")
                cursor.execute("""
                    select count(*) from quantumcore.trabajos
                    where departamento_id=%s and estado='pendiente'
                    """, (ids["departamento"],))
                recuperados = cursor.fetchone()[0]
            conexion.commit()
        if fondo["reservas_vencidas"] < 2 or recuperados != 2:
            raise AssertionError("el reinicio no recuperó ambos trabajos")
        print("Concurrencia remota OK: 2 nodos, 2 trabajos distintos, 2 reservas recuperadas")
    finally:
        if ids.get("departamento"):
            with conectar() as conexion:
                with conexion.cursor() as cursor:
                    dep = ids["departamento"]
                    for tabla in (
                        "eventos_fallidos", "eventos_entrada", "eventos_salida", "eventos",
                        "costos", "efectos_externos", "aprobaciones", "limites_gasto",
                        "entregas", "reservas", "dependencias_trabajo", "trabajos", "objetivos",
                        "politicas_enrutamiento", "proveedores",
                    ):
                        cursor.execute(f"delete from quantumcore.{tabla} where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.capacidades where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.ceos where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.agentes where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.nodos where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.repositorios where departamento_id=%s", (dep,))
                    cursor.execute("delete from quantumcore.departamentos where id=%s", (dep,))
                conexion.commit()


if __name__ == "__main__":
    probar()
